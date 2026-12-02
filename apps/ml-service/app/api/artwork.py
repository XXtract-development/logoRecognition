"""
Artwork processing API — Epic 8 (Stories 8.2, 8.3, 8.4).

Endpoints:
  POST /ml/artwork/rasterize  (Story 8.2)
    Body: { "storage_path": str, "dpi": int }
    Response: { "storage_path", "dpi", "pages": [{"source_file", "page", "image_path", "dpi"}], "error"? }

  POST /ml/artwork/localize  (Story 8.3 + 8.3R multi-scale)
    Body: { "storage_path": str?, "image_b64": str?, "templates": [{"t3777_code", "image_b64"}],
            "tile_size"?, "overlap"?, "min_score"?, "scale_min_px"?, "scale_max_px"?, "scale_step"? }
    Response: { "detections": [{"t3777_code", "bbox", "score"}], "truncated": bool }

  POST /ml/artwork/classify  (Story 8.4)
    Body: { "storage_path": str?, "image_b64": str?, "crops": [{"x","y","width","height"}]?,
            "confidence_threshold": float? }
    Response: { "results": [{"bbox"?, "t3777_code", "confidence", "method", "uncertain"?}] }
    Each localised region (8.3) is classified to a T3777 keurmerk via the
    embedding/classifier routes; consumed by the cross-check flow (8.5).
"""

import asyncio
import base64
import functools
import hashlib
import os
import re
import tempfile
import time
from contextvars import ContextVar
from typing import Any, Dict, List, Literal, Optional, Set, Tuple, cast

import numpy as np
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, StrictStr, model_validator

from app.core.logging import logger
from app.services.artwork import DEFAULT_DPI, rasterize_pdf
from app.services.reference_category import ABSENT, resolve_reference_category
from app.services.storage import storage_service

router = APIRouter()


# Opt-in strict callers retain admission until their actual processing task ends.
_STRICT_TASKS: Set[asyncio.Task] = set()
_STRICT_CONTROL: ContextVar[Optional["StrictRuntimeControl"]] = ContextVar(
    "strict_artwork_runtime", default=None
)


class StrictRuntimeControl:
    def __init__(self, http_request, budget_ms):
        self.http_request = http_request
        self.deadline = time.monotonic() + budget_ms / 1000
        self.storage_client = None
        self.blocking_tasks = set()

    def remaining(self):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise HTTPException(status_code=504, detail="Recognition deadline exceeded")
        return remaining

    async def checkpoint(self):
        self.remaining()
        if self.http_request is not None and await self.http_request.is_disconnected():
            raise HTTPException(
                status_code=499, detail="Recognition client disconnected"
            )


def strict_runtime_endpoint(function):
    @functools.wraps(function)
    async def wrapper(*args, **kwargs):
        payload = kwargs.get("request") or args[0]
        if (
            getattr(payload, "proposal_strategy", None) == "visual"
            and not payload.strict_runtime
        ):
            raise HTTPException(
                status_code=422, detail="Visual proposals require strict runtime"
            )
        if not payload.strict_runtime:
            return await function(*args, **kwargs)
        if getattr(payload, "persist_crops", False):
            raise HTTPException(
                status_code=422, detail="Strict crop persistence is unsupported"
            )
        if len(_STRICT_TASKS) >= 2:
            raise HTTPException(status_code=503, detail="Recognition capacity busy")
        control = StrictRuntimeControl(
            kwargs.get("http_request"), payload.remaining_budget_ms or 165000
        )

        async def run():
            token = _STRICT_CONTROL.set(control)
            try:
                await control.checkpoint()
                return await function(*args, **kwargs)
            finally:
                # A thread cannot be force-cancelled safely. Admission stays held
                # until every admitted operation has actually finished.
                if control.blocking_tasks:
                    await asyncio.gather(
                        *control.blocking_tasks, return_exceptions=True
                    )
                if control.storage_client is not None:
                    control.storage_client._http.clear()
                _STRICT_CONTROL.reset(token)

        task = asyncio.create_task(run())
        _STRICT_TASKS.add(task)

        def completed(done):
            _STRICT_TASKS.discard(done)
            if not done.cancelled():
                done.exception()  # Observe failures even after HTTP caller cancellation.

        task.add_done_callback(completed)
        try:
            return await asyncio.wait_for(asyncio.shield(task), control.remaining())
        except asyncio.TimeoutError as exc:
            raise HTTPException(
                status_code=504, detail="Recognition deadline exceeded"
            ) from exc

    return wrapper


async def _strict_checkpoint():
    control = _STRICT_CONTROL.get()
    if control is not None:
        await control.checkpoint()


def _localization_match_budget():
    from app.services.localization import LOCALIZE_TIME_BUDGET_S

    control = _STRICT_CONTROL.get()
    if control is None:
        return LOCALIZE_TIME_BUDGET_S
    remaining = control.remaining()
    # Leave classification time within the caller's shared deadline. Strict
    # callers can complete a real label instead of inheriting the UI's 30s cap.
    return remaining - min(20.0, remaining * 0.2)


async def strict_blocking(function, *args, **kwargs):
    """Run blocking work off-loop while retaining strict admission until finish."""
    control = _STRICT_CONTROL.get()
    if control is None:
        return function(*args, **kwargs)
    await control.checkpoint()
    task = asyncio.create_task(asyncio.to_thread(function, *args, **kwargs))
    control.blocking_tasks.add(task)
    try:
        return await asyncio.wait_for(asyncio.shield(task), control.remaining())
    finally:
        if task.done():
            control.blocking_tasks.discard(task)


def _training_image_bytes(path, strict_runtime=False, bucket=None):
    if not strict_runtime:
        return storage_service.get_training_image(path)
    control = _STRICT_CONTROL.get()
    if control is None:
        raise RuntimeError("Strict runtime context required")
    remaining = control.remaining()
    if control.storage_client is None:
        import urllib3
        from minio import Minio

        from app.core.config import settings

        endpoint = settings.MINIO_ENDPOINT
        if ":" not in endpoint:
            endpoint = f"{endpoint}:{os.environ.get('MINIO_PORT', '9000')}"
        control.storage_client = Minio(
            endpoint,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_USE_SSL,
            http_client=urllib3.PoolManager(
                timeout=urllib3.Timeout(
                    connect=min(3, remaining), read=min(5, remaining)
                ),
                retries=False,
            ),
        )
    response = control.storage_client.get_object(
        bucket or storage_service.TRAINING_BUCKET, path
    )
    try:
        parts = []
        size = 0
        while True:
            control.remaining()
            # read1 performs one bounded network read, so slow chunk streams
            # cannot postpone the total deadline until an entire image arrives.
            chunk = response.read1(64 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > 16 * 1024 * 1024:
                raise RuntimeError("Reference image exceeds strict size limit")
            parts.append(chunk)
        control.remaining()
        return b"".join(parts)
    finally:
        response.close()
        response.release_conn()


async def _classification_runtime_ready():
    from app.ml.model_manager import model_manager
    from app.services.database import db_service

    if (
        not model_manager.is_loaded
        or model_manager.embedding_model is None
        or model_manager.embedding_model.__class__.__name__ == "MockEmbeddingModel"
    ):
        raise RuntimeError("Embedding model is not ready")
    control = cast(StrictRuntimeControl, _STRICT_CONTROL.get())

    async def query_ready():
        async with db_service.get_connection() as conn:
            return await conn.fetchval(
                """SELECT EXISTS (
            SELECT 1 FROM reference_embeddings re JOIN reference_logos rl
            ON re.reference_logo_id = rl.id WHERE rl.active = true AND re.embedding IS NOT NULL
        )""",
                timeout=control.remaining(),
            )

    ready = await asyncio.wait_for(query_ready(), control.remaining())
    if not ready:
        raise RuntimeError("Active reference embedding index is empty")


# ---------------------------------------------------------------------------
# Story 8-3O — ML-side reference-template loading with a TTL cache (decision 2)
# ---------------------------------------------------------------------------
#
# When a localize request omits ``templates`` the service loads the active
# reference library itself (db_service.get_active_reference_logos +
# storage_service), caching the decoded BGRA template list in-process for
# TEMPLATE_CACHE_TTL_S seconds. The cache is invalidated explicitly via
# POST /ml/artwork/reload-templates (called best-effort by the Node side after
# reference-library mutations) or implicitly when the TTL expires.
#
# Thread-safety: uvicorn workers are separate PROCESSES and asyncio within one
# worker is single-threaded; the cache is a plain module-global tuple read/
# written without a lock. A race at most recomputes the list twice — never
# corrupts it. Documented choice (no asyncio.Lock needed for correctness).

TEMPLATE_CACHE_TTL_S: float = float(os.environ.get("TEMPLATE_CACHE_TTL_S", "900"))

# Story 12.7 / option B — margin added around a proposed bbox when PERSISTING the
# crop, so a tight/clipped region proposal (e.g. a 64px tile on a larger logo)
# still yields a readable saved crop. Classification stays on the TIGHT crop
# (detection behaviour unchanged); only the stored PNG gets context. 0 disables.
ARTWORK_CROP_MARGIN: float = float(os.environ.get("ARTWORK_CROP_MARGIN", "0.25"))

# (loaded_at_monotonic, templates) — templates is a list of {t3777_code, image}.
_TEMPLATE_CACHE: Tuple[float, Optional[List[Dict[str, Any]]]] = (0.0, None)
_TEMPLATE_CACHE_STRICT = False


def reset_template_cache() -> None:
    """Drop the cached reference templates (next localize reloads them)."""
    global _TEMPLATE_CACHE
    _TEMPLATE_CACHE = (0.0, None)


async def _load_reference_templates(strict_runtime=False) -> List[Dict[str, Any]]:
    """Load active reference variants as decoded BGRA templates from storage.

    Mirrors synthesis._load_references_by_class: each active reference variant's
    PNG is fetched from the training bucket and decoded with alpha preserved.
    Variants that cannot be fetched/decoded are skipped (open-input gate). An
    empty library yields an empty list — the caller logs a warning and returns
    no detections (AC2, same pattern as 8.7).
    """
    from app.services.database import db_service

    control = _STRICT_CONTROL.get()
    refs = (
        await asyncio.wait_for(
            db_service.get_active_reference_logos(),
            cast(StrictRuntimeControl, control).remaining(),
        )
        if strict_runtime
        else await db_service.get_active_reference_logos()
    )
    templates: List[Dict[str, Any]] = []
    for ref in refs:
        code = ref["t3777_code"]
        path = ref["storage_path"]
        await _strict_checkpoint()
        try:
            data = await strict_blocking(_training_image_bytes, path, strict_runtime)
            img = await strict_blocking(_decode_image_bytes, data, with_alpha=True)
        except Exception as exc:  # pragma: no cover - IO failure path
            if strict_runtime:
                raise RuntimeError("Required reference template unavailable") from exc
            logger.warning(
                "Skipping reference template (fetch/decode failed)",
                extra={"t3777_code": code, "storage_path": path, "error": str(exc)},
            )
            continue
        if img is None or getattr(img, "size", 0) == 0:
            if strict_runtime:
                raise RuntimeError("Required reference image is invalid")
            continue
        templates.append({"t3777_code": code, "image": img})
    return templates


def filter_templates_by_codes(
    templates: List[Dict[str, Any]], codes: Optional[List[str]]
) -> List[Dict[str, Any]]:
    """Restrict a template list to a subset of T3777 codes (Story 12.8, AC4b).

    Pure + dependency-free so it is unit-testable without the storage/DB layer.
    A falsy/empty ``codes`` filter is a no-op (whole library kept) — the existing
    behaviour. Matching is case-insensitive against the template's ``t3777_code``.
    A filter that matches nothing yields an empty list (the caller's open-input
    gate then returns no detections, never an error).
    """
    if not codes:
        return templates
    from app.symbol_contract import normalize_code

    wanted = {normalize_code(c) for c in codes if c and c.strip()}
    if not wanted:
        return templates
    return [t for t in templates if normalize_code(t["t3777_code"]) in wanted]


async def _get_reference_templates_cached(strict_runtime=False) -> List[Dict[str, Any]]:
    """Return the cached reference templates, reloading if the TTL expired."""
    global _TEMPLATE_CACHE, _TEMPLATE_CACHE_STRICT
    loaded_at, cached = _TEMPLATE_CACHE
    now = time.monotonic()
    if (
        cached is not None
        and (now - loaded_at) < TEMPLATE_CACHE_TTL_S
        and (not strict_runtime or _TEMPLATE_CACHE_STRICT)
    ):
        return cached
    templates = await _load_reference_templates(strict_runtime)
    _TEMPLATE_CACHE = (now, templates)
    _TEMPLATE_CACHE_STRICT = strict_runtime
    logger.info(
        "Reference templates loaded into cache",
        extra={"count": len(templates), "ttl_s": TEMPLATE_CACHE_TTL_S},
    )
    return templates


@router.post("/artwork/reload-templates")
async def reload_templates() -> Dict[str, Any]:
    """Invalidate the in-process reference-template cache (Story 8-3O).

    Auth: NONE — this is an internal-service endpoint (same posture as the other
    /ml/* endpoints, which run behind the API gateway on a private network and
    carry no per-endpoint auth). The Node side calls it best-effort after
    reference-library mutations so the next localize reflects the change without
    waiting for the TTL.
    """
    reset_template_cache()
    logger.info("Reference-template cache invalidated via reload-templates")
    return {"status": "reloaded"}


@router.post("/artwork/rebuild-reference-embeddings")
async def rebuild_reference_embeddings_endpoint() -> Dict[str, Any]:
    """Rebuild the reference keurmerk embedding index (Story 12.1).

    Auth: NONE — internal-service endpoint (same posture as reload-templates).
    Exposes ``similarity_service.rebuild_reference_embeddings()``, which until now
    ran ONLY at ML-service startup (main.py lifespan). The Node side calls this
    after bulk-seeding the reference library so newly seeded codes become
    *classifiable* without an ML-service restart — ``reload-templates`` alone only
    makes them *localisable* (template cache), not classifiable (pgvector
    reference embeddings). Idempotent: the rebuild clears stale embeddings first.
    """
    from app.services.similarity import similarity_service

    summary = await similarity_service.rebuild_reference_embeddings()
    logger.info("Reference embeddings rebuilt via endpoint", extra={"summary": summary})
    return {"status": "rebuilt", **summary}


class RegisterReferenceRequest(BaseModel):
    crop_path: str = Field(
        ..., description="Object key of the confirmed crop in the training bucket"
    )
    t3777_code: StrictStr = Field(
        ..., description="Confirmed canonical code for the crop"
    )
    field_type: StrictStr
    gs1_field: StrictStr

    @model_validator(mode="before")
    @classmethod
    def validate_category(cls, values: Any) -> Any:
        if not isinstance(values, dict):
            return values
        from app.services.reference_category import assert_positive_reference_code

        assert_positive_reference_code(values.get("t3777_code"))
        if any(
            part in str(values.get("crop_path", "")).lower()
            for part in ("holdout", "validation", "ghs-pilot")
        ):
            raise ValueError("Sealed/pilot data cannot enter live references")
        code, field, gs1 = resolve_reference_category(
            values.get("t3777_code"),
            values.get("field_type", ABSENT),
            values.get("gs1_field", ABSENT),
        )
        return {**values, "t3777_code": code, "field_type": field, "gs1_field": gs1}


@router.post("/artwork/register-reference")
async def register_reference_endpoint(
    request: RegisterReferenceRequest,
) -> Dict[str, Any]:
    """Add a human-confirmed review crop to the reference library as a live
    reference embedding (Story 12.3 — review→reference loop).

    Auth: NONE — internal-service endpoint (same posture as rebuild-reference-
    embeddings). The Node accept handler calls this best-effort after a review
    item is accepted/relabeled, so every confirmed crop strengthens recognition
    immediately. Idempotent and near-duplicate-guarded in the service.
    """
    from app.services.similarity import similarity_service

    try:
        result = await similarity_service.register_crop_as_reference(
            crop_path=request.crop_path,
            t3777_code=request.t3777_code,
            field_type=request.field_type,
            gs1_field=request.gs1_field,
        )
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"status": "ok", **result}


# ---------------------------------------------------------------------------
# Story 8.2 — PDF rasterization endpoint
# ---------------------------------------------------------------------------


class ArtworkStorageError(Exception):
    """Raised when the source artwork cannot be fetched from storage.

    Mapped to HTTP 422 by the endpoint — same specific-exception → HTTPException
    contract as training.py (HoldoutSetTooSmallError). Distinct from a *corrupt*
    PDF, which is handled softly (200 + empty pages) per AC2.
    """


class RasterizeRequest(BaseModel):
    storage_path: str = Field(
        ...,
        description="Object key in the training bucket, e.g. artwork/{gtin}/{file}.pdf",
    )
    dpi: int = Field(
        DEFAULT_DPI,
        ge=36,
        le=1200,
        description="Rasterization DPI (default from ARTWORK_RASTER_DPI)",
    )


class RasterizedPage(BaseModel):
    source_file: str
    page: int
    image_path: str
    dpi: int


class RasterizeResponse(BaseModel):
    storage_path: str
    dpi: int
    pages: List[RasterizedPage]
    error: Optional[str] = None


@router.post("/artwork/rasterize", response_model=RasterizeResponse)
async def rasterize_artwork(request: RasterizeRequest) -> RasterizeResponse:
    """
    Rasterize each page of a cached PDF artwork to a high-resolution PNG (FR45).

    Flow:
      1. Download the source PDF from the training bucket (storage_path).
      2. Rasterize each page to PNG at the requested DPI (memory-streamed).
      3. Upload each page PNG next to the source: {dir}/{base}.page-{n}.png.
      4. Return the page list with MinIO object keys as image_path.

    Soft-fail contract (AC2): a corrupt or password-protected PDF yields an empty
    page list (200, with an `error` reason) — it is NOT a pipeline error and does
    NOT raise. Only a genuine storage/fetch failure raises 422.
    """
    storage_path = request.storage_path
    dpi = request.dpi

    # 1. Fetch source PDF from storage. A fetch failure is an input error → 422,
    #    mirroring training.py's HoldoutSetTooSmallError → HTTPException(422) contract.
    try:
        pdf_bytes = storage_service.get_training_image(storage_path)
    except ArtworkStorageError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.warning(
            "Could not fetch artwork PDF from storage",
            extra={"storage_path": storage_path, "error": str(exc)},
        )
        raise HTTPException(
            status_code=422,
            detail=f"Kon artwork niet ophalen uit storage: {storage_path}",
        ) from exc

    # 2. Rasterize in an isolated temp dir so PNGs are written locally first.
    object_dir = os.path.dirname(storage_path)
    base_name = os.path.splitext(os.path.basename(storage_path))[0]

    with tempfile.TemporaryDirectory(prefix="artwork-raster-") as tmp_dir:
        local_pdf = os.path.join(tmp_dir, os.path.basename(storage_path))
        with open(local_pdf, "wb") as fh:
            fh.write(pdf_bytes)
        del pdf_bytes

        # rasterize_pdf never raises (soft-fail). Returns [] for corrupt/empty,
        # or per-page dicts that may carry an "error" key for a failed page.
        raw_pages = rasterize_pdf(local_pdf, dpi=dpi)

        if not raw_pages:
            logger.warning(
                "PDF rasterization produced no pages (corrupt/empty/protected)",
                extra={"storage_path": storage_path},
            )
            return RasterizeResponse(
                storage_path=storage_path,
                dpi=dpi,
                pages=[],
                error="PDF kon niet gerasterized worden (corrupt, leeg of beveiligd)",
            )

        uploaded_pages: List[RasterizedPage] = []
        page_errors: List[str] = []

        for entry in raw_pages:
            # A per-page failure inside rasterize_pdf is reported but does not abort.
            if "error" in entry:
                page_errors.append(f"pagina {entry.get('page')}: {entry['error']}")
                continue

            local_png = entry["image_path"]
            object_key = (
                f"{object_dir}/{base_name}.page-{entry['page']}.png"
                if object_dir
                else f"{base_name}.page-{entry['page']}.png"
            )

            try:
                with open(local_png, "rb") as png_fh:
                    png_bytes = png_fh.read()
                storage_service.put_training_image(
                    object_key, png_bytes, content_type="image/png"
                )
                del png_bytes
            except Exception as exc:
                logger.warning(
                    "Failed to upload rasterized page",
                    extra={
                        "storage_path": storage_path,
                        "page": entry["page"],
                        "error": str(exc),
                    },
                )
                page_errors.append(f"pagina {entry['page']}: upload mislukt ({exc})")
                continue

            uploaded_pages.append(
                RasterizedPage(
                    source_file=os.path.basename(storage_path),
                    page=entry["page"],
                    image_path=object_key,  # durable MinIO key, not the temp path
                    dpi=entry["dpi"],
                )
            )

    error_reason: Optional[str] = "; ".join(page_errors) if page_errors else None
    logger.info(
        "Artwork rasterization complete",
        extra={
            "storage_path": storage_path,
            "pages": len(uploaded_pages),
            "page_errors": len(page_errors),
        },
    )
    return RasterizeResponse(
        storage_path=storage_path, dpi=dpi, pages=uploaded_pages, error=error_reason
    )


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------


class TemplateInput(BaseModel):
    t3777_code: str
    image_b64: str  # base64-encoded PNG/JPEG (alpha channel preserved)


class LocalizeRequest(BaseModel):
    """Story 8.3R (AC3): source via MinIO object key or inline b64; the
    filesystem ``image_path`` is removed; tunables override env defaults.

    Story 8-3O (decision 2): ``templates`` is OPTIONAL. When omitted the ML
    service loads the active reference library itself (TTL-cached). Callers that
    supply templates (meet-scripts, tests) keep the exact same behaviour.
    """

    proposal_strategy: Literal["templates", "visual"] = "templates"
    strict_runtime: bool = False
    remaining_budget_ms: Optional[int] = Field(None, ge=1, le=165000)
    storage_path: Optional[str] = Field(
        None,
        description="Object key in the training bucket, e.g. artwork/{gtin}/{file}.page-1.png",
    )
    image_b64: Optional[str] = None
    templates: Optional[List[TemplateInput]] = None
    # Story 12.8 (AC4b): restrict the ML-side reference library to a subset of
    # T3777 codes (the GTIN's declared, alias-mapped codes). Only applies when
    # ``templates`` is omitted (library loaded ML-side). An empty/None filter
    # keeps the existing behaviour (whole active library). Codes are matched
    # case-insensitively against the reference class code. A filter that matches
    # nothing yields no detections (open-input gate) — never an error.
    codes: Optional[List[str]] = None
    # Tunables (optional; env defaults apply — see localization module)
    tile_size: Optional[int] = Field(None, ge=64, le=4096)
    overlap: Optional[float] = Field(None, ge=0.0, lt=1.0)
    min_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    scale_min_px: Optional[int] = Field(None, ge=8, le=4096)
    scale_max_px: Optional[int] = Field(None, ge=8, le=4096)
    scale_step: Optional[float] = Field(None, gt=1.0, le=4.0)
    # 8-3P precision tunables (optional; env defaults apply — see localization module)
    collapse_top_k: Optional[int] = Field(None, ge=1, le=50)
    peaks_per_variant: Optional[int] = Field(None, ge=1, le=50)


class LocalizeResponse(BaseModel):
    detections: List[Dict[str, Any]]
    truncated: bool = False  # True when the time budget cut matching short
    # Visual route only: {"raw": proposals from the visual model after merging
    # duplicates, "refined": spatially
    # refined boxes, "ghs": GHS detections, "calls"/"tokens_in"/"tokens_out": provider
    # calls and summed usage (null when a call reported none), "skipped": invalid
    # boxes skipped, "dropped": boxes cut by the 64-box cap before and after refinement, "unrefined": proposals
    # left unrefined to keep the time reserve}. The template route leaves it null.
    proposals: Optional[Dict[str, Optional[int]]] = None


_REDACT_PATTERNS = (
    (re.compile(r"Bearer\s+\S+"), "Bearer [redacted]"),
    (re.compile(r"data:image/[\w+.-]+;base64,\S+"), "data:image/[redacted]"),
    (re.compile(r"sk-or-[\w-]+"), "[redacted-key]"),  # bare OpenRouter key
)


def _redact(text: str) -> str:
    """Strip bearer tokens and inline base64 images from a message, then cap it at 200 chars."""
    for pattern, replacement in _REDACT_PATTERNS:
        text = pattern.sub(replacement, text)
    return text[:200]


def _visual_error_class(exc: BaseException) -> str:
    """Map an exception leaving the visual localization route to one stable error class."""
    import httpx

    if isinstance(exc, (asyncio.TimeoutError, httpx.TimeoutException)):
        return "time_budget"
    if isinstance(exc, httpx.HTTPStatusError):
        return f"provider_status_{exc.response.status_code}"
    if isinstance(exc, httpx.HTTPError):
        return "provider_transport"
    message = str(exc)
    for needle, cls in (
        ("reference library is empty", "template_library_empty"),
        ("not ready", "runtime_not_ready"),
        ("exceeds size limit", "proposal_response_size"),
        ("Proposal image exceeds bounds", "proposal_image_bounds"),
        ("refinement", "refinement_error"),
    ):
        if needle in message:
            return cls
    if isinstance(exc, (ValueError, KeyError, TypeError)):
        return "proposal_parse_error"
    return f"unexpected_{type(exc).__name__}"


def _log_visual_failure(exc: BaseException, cls: str) -> None:
    logger.error(
        "Visual localization failed",
        extra={
            "error_class": cls,
            "error_type": type(exc).__name__,
            "error": _redact(str(exc)),
        },
    )


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def _decode_image_bytes(img_bytes: bytes, with_alpha: bool = False) -> np.ndarray:
    """Decode raw image bytes to an OpenCV-compatible numpy array.

    with_alpha=True preserves a BGRA channel layout (IMREAD_UNCHANGED) so the
    localization ladder can alpha-neutralise transparent references (8.3R,
    design decision 4).
    """
    import cv2

    img_arr = np.frombuffer(img_bytes, dtype=np.uint8)
    img = cv2.imdecode(
        img_arr, cv2.IMREAD_UNCHANGED if with_alpha else cv2.IMREAD_COLOR
    )
    if img is None:
        raise ValueError("Could not decode image bytes")
    if with_alpha and img.ndim == 2:  # grayscale source — normalise to BGR
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    return img


def _decode_image(b64: str, with_alpha: bool = False) -> np.ndarray:
    """Decode a base64-encoded image to an OpenCV-compatible numpy array."""
    return _decode_image_bytes(base64.b64decode(b64), with_alpha=with_alpha)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post("/artwork/localize", response_model=LocalizeResponse)
@strict_runtime_endpoint
async def localize_artwork(
    request: LocalizeRequest, http_request: Request = None  # type: ignore[assignment]
) -> LocalizeResponse:
    """
    Localize certification marks on an artwork image (Story 8.3 + 8.3R).

    Accepts the artwork as a MinIO object key in the training bucket
    (``storage_path``, same semantics as classify) or as a base64-encoded
    image. Builds the multi-scale template ladder once per request, matches
    per tile, collapses to the best scale per (t3777_code, tile) BEFORE NMS
    (design decision 5), and enforces a per-request time budget. Returns a
    deduplicated list of detections with absolute bbox coordinates.
    """
    import time

    import cv2

    from app.services.localization import (
        LOCALIZE_COLLAPSE_TOP_K,
        LOCALIZE_MIN_SCORE,
        LOCALIZE_OVERLAP,
        LOCALIZE_TILE_SIZE,
        match_templates,
        merge_detections,
        prepare_scaled_templates,
        tile_image,
    )

    # Load source image (storage_path takes precedence over inline b64) — AC3
    if request.storage_path:
        try:
            img_bytes = await strict_blocking(
                _training_image_bytes, request.storage_path, request.strict_runtime
            )
        except Exception as exc:
            if request.strict_runtime:
                raise HTTPException(
                    status_code=503, detail="Source storage unavailable"
                ) from exc
            logger.warning(
                "Could not fetch localize source from storage",
                extra={"storage_path": request.storage_path, "error": str(exc)},
            )
            raise HTTPException(
                status_code=422,
                detail=f"Kon bronbeeld niet ophalen uit storage: {request.storage_path}",
            )
        img_arr = np.frombuffer(img_bytes, dtype=np.uint8)
        img = await strict_blocking(cv2.imdecode, img_arr, cv2.IMREAD_COLOR)
        if img is None:
            raise HTTPException(
                status_code=422,
                detail=f"Bronbeeld is geen leesbare afbeelding: {request.storage_path}",
            )
    elif request.image_b64:
        try:
            img = await strict_blocking(_decode_image, request.image_b64)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid image_b64: {exc}")
    else:
        raise HTTPException(
            status_code=422, detail="Either storage_path or image_b64 is required"
        )

    # Effective tunables: request overrides env defaults
    eff_tile_size = (
        request.tile_size if request.tile_size is not None else LOCALIZE_TILE_SIZE
    )
    eff_overlap = request.overlap if request.overlap is not None else LOCALIZE_OVERLAP
    eff_min_score = (
        request.min_score if request.min_score is not None else LOCALIZE_MIN_SCORE
    )

    from app.services.ghs_reference import detect_ghs

    ghs_detections = await strict_blocking(
        detect_ghs,
        img,
        request.codes,
        **({"strict_runtime": True} if request.strict_runtime else {}),
    )

    if request.proposal_strategy == "visual":
        if not request.strict_runtime:
            raise HTTPException(
                status_code=422, detail="Visual proposals require strict runtime"
            )
        try:
            await _classification_runtime_ready()
            from app.services.artwork_proposals import (
                MAX_REGIONS,
                reserve_seconds,
                visual_proposals,
            )

            control = cast(StrictRuntimeControl, _STRICT_CONTROL.get())
            # One reserve for the rest of the scan (classification): the visual
            # phase stops at remaining - reserve; refinement runs while
            # remaining >= reserve.
            reserve = reserve_seconds(control.remaining())
            proposed, stats = await visual_proposals(
                img, request.codes, control.remaining, reserve
            )
            raw = len(proposed)
            proposed = proposed[:MAX_REGIONS]
            dropped = raw - len(proposed)
            refined: List[Dict[str, Any]] = []
            unrefined = 0
            if proposed:
                from app.services.artwork_template_refinement import refine_proposals

                templates = await _get_reference_templates_cached(strict_runtime=True)
                if not templates:
                    raise RuntimeError("Active spatial reference library is empty")
                for index, proposal in enumerate(proposed):
                    await _strict_checkpoint()
                    # Below the reserve the rest stays unrefined.
                    if control.remaining() < reserve:
                        unrefined = len(proposed) - index
                        break
                    spatial_boxes = await strict_blocking(
                        refine_proposals, img, proposal["bbox"], templates
                    )
                    refined.extend({"bbox": box} for box in spatial_boxes)
            boxes: Dict[Tuple[Any, ...], Any] = {}
            for detection in ghs_detections + proposed + refined:
                box = detection["bbox"]
                key = tuple(box[k] for k in ("x", "y", "width", "height"))
                boxes.setdefault(key, detection)
            union = list(boxes.values())
            dropped += max(0, len(union) - MAX_REGIONS)
            await _strict_checkpoint()
            return LocalizeResponse(
                detections=union[:MAX_REGIONS],
                truncated=False,
                proposals={
                    "raw": raw,
                    "refined": len(refined),
                    "ghs": len(ghs_detections),
                    "calls": stats["calls"],
                    "tokens_in": stats["tokens_in"],
                    "tokens_out": stats["tokens_out"],
                    "skipped": stats["skipped"],
                    "dropped": dropped,
                    "unrefined": unrefined,
                },
            )
        except HTTPException as exc:
            _log_visual_failure(exc, f"http_{exc.status_code}")
            raise
        except Exception as exc:
            cls = _visual_error_class(exc)
            _log_visual_failure(exc, cls)
            raise HTTPException(
                status_code=503, detail=f"Visual localization unavailable ({cls})"
            ) from exc

    # Templates: caller-supplied (decode b64) OR loaded ML-side from the active
    # reference library with a TTL cache when omitted (Story 8-3O, decision 2).
    templates = []
    if request.templates is not None:
        for tmpl in request.templates:
            try:
                tmpl_img = await strict_blocking(
                    _decode_image, tmpl.image_b64, with_alpha=True
                )
            except Exception as exc:
                logger.warning(
                    "Skipping template with invalid image",
                    extra={"t3777_code": tmpl.t3777_code, "error": str(exc)},
                )
                continue
            templates.append({"t3777_code": tmpl.t3777_code, "image": tmpl_img})
    else:
        try:
            templates = await _get_reference_templates_cached(request.strict_runtime)
        except Exception as exc:
            if request.strict_runtime:
                raise HTTPException(
                    status_code=503, detail="Reference localization backend unavailable"
                ) from exc
            raise
        # Story 12.8 (AC4b): a codes-filter restricts the ML-side library to the
        # declared (alias-mapped) subset so the localize ladder only builds
        # variants for the codes the GTIN actually declares — the candidate
        # shrink (~43 → 2–6) that carries the kruischeck latency budget. Only
        # meaningful for the library path (caller-supplied templates are already
        # the intended subset). Applied to the CACHED full set (never mutates the
        # cache) via a pure, unit-tested helper.
        templates = filter_templates_by_codes(templates, request.codes)

    if not templates:
        if request.strict_runtime:
            raise HTTPException(
                status_code=503, detail="Active reference template library is empty"
            )
        # Open-input gate (AC2): an empty library / all-invalid templates — or a
        # codes-filter that matches nothing — yields an empty detection list plus
        # a warning, never an error.
        logger.warning(
            "Localize has no usable templates (empty reference library or codes-filter matched nothing) — returning no detections"
        )
        return LocalizeResponse(detections=ghs_detections)

    # Build the scale ladder ONCE per request (design decisions 1+2)
    variants = await strict_blocking(
        prepare_scaled_templates,
        templates,
        scale_min_px=request.scale_min_px,
        scale_max_px=request.scale_max_px,
        scale_step=request.scale_step,
        tile_size=eff_tile_size,
    )

    await _strict_checkpoint()
    if request.strict_runtime and not variants:
        raise HTTPException(
            status_code=503, detail="Reference localization ladder is empty"
        )

    # Effective collapse top-k: request overrides env default (8-3P).
    eff_collapse_top_k = (
        request.collapse_top_k
        if request.collapse_top_k is not None
        else LOCALIZE_COLLAPSE_TOP_K
    )

    # Tile + match with time budget; collapse to the top-k LOCATION-DISTINCT
    # peaks per (code, tile) before NMS (8-3P, P2). match_templates already
    # extracts up to LOCALIZE_PEAKS_PER_VARIANT peaks per variant; here we merge
    # the peaks of all scale variants of the same code in the same tile, keeping
    # the k best-scoring ones whose centres are farther apart than the
    # suppression radius (the variant max-dim) — two real instances in one tile
    # survive, near-duplicate scale echoes collapse to the highest scorer.
    tiles = await strict_blocking(
        tile_image, img, tile_size=eff_tile_size, overlap=eff_overlap
    )
    matching_budget = _localization_match_budget()
    deadline = time.monotonic() + matching_budget
    truncated = False
    per_tile_peaks: Dict[Any, List[Dict[str, Any]]] = {}

    def _center(bbox: Dict[str, int]) -> tuple:
        return (bbox["x"] + bbox["width"] / 2.0, bbox["y"] + bbox["height"] / 2.0)

    for tile_idx, tile in enumerate(tiles):
        await _strict_checkpoint()
        if time.monotonic() > deadline:
            truncated = True
            logger.warning(
                "Localize time budget exceeded — truncating",
                extra={
                    "processed_tiles": tile_idx,
                    "total_tiles": len(tiles),
                    "budget_s": matching_budget,
                },
            )
            break
        # match_templates returns score-descending; process in that order so the
        # location-distinct top-k keeps the highest scorers.
        matches = await strict_blocking(
            match_templates, tile["image"], variants, min_score=eff_min_score
        )
        for match in matches:
            key = (match["t3777_code"], tile_idx)
            abs_match = dict(match)
            abs_match["bbox"] = {
                "x": match["bbox"]["x"] + tile["x_offset"],
                "y": match["bbox"]["y"] + tile["y_offset"],
                "width": match["bbox"]["width"],
                "height": match["bbox"]["height"],
            }
            kept = per_tile_peaks.setdefault(key, [])
            cx, cy = _center(abs_match["bbox"])
            # Suppression radius for THIS match = its own variant max-dim.
            radius = max(abs_match["bbox"]["width"], abs_match["bbox"]["height"])
            duplicate = False
            for existing in kept:
                ex, ey = _center(existing["bbox"])
                er = max(existing["bbox"]["width"], existing["bbox"]["height"])
                if (cx - ex) ** 2 + (cy - ey) ** 2 <= max(radius, er) ** 2:
                    # Same location as an already-kept (higher-scoring) peak —
                    # a scale echo of the same instance; collapse it away.
                    duplicate = True
                    break
            if duplicate:
                continue
            if len(kept) < eff_collapse_top_k:
                kept.append(abs_match)

    raw_detections = [d for peaks in per_tile_peaks.values() for d in peaks]

    # Merge overlapping detections across tile boundaries
    merged = await strict_blocking(merge_detections, raw_detections)

    logger.info(
        "Artwork localization complete",
        extra={
            "tiles": len(tiles),
            "variants": len(variants),
            "collapsed_detections": len(raw_detections),
            "merged": len(merged),
            "truncated": truncated,
        },
    )
    await _strict_checkpoint()
    return LocalizeResponse(
        detections=await strict_blocking(merge_detections, merged + ghs_detections),
        truncated=truncated,
    )


# ---------------------------------------------------------------------------
# Story 8.4 — Crop classification endpoint
# ---------------------------------------------------------------------------


class CropBBox(BaseModel):
    x: int = Field(..., ge=0)
    y: int = Field(..., ge=0)
    width: int = Field(..., gt=0)
    height: int = Field(..., gt=0)


class ClassifyRequest(BaseModel):
    """Classify localised regions to T3777 keurmerk codes (Story 8.4).

    Supply the source artwork via ``storage_path`` (MinIO object key) or
    ``image_b64``; provide the regions to classify via ``crops`` (bboxes into
    that image). When no crops are given, the whole image is classified as a
    single region. ``confidence_threshold`` overrides the per-method default.
    """

    strict_runtime: bool = False
    remaining_budget_ms: Optional[int] = Field(None, ge=1, le=165000)
    storage_path: Optional[str] = None
    image_b64: Optional[str] = None
    crops: Optional[List[CropBBox]] = None
    confidence_threshold: Optional[float] = Field(None, ge=0.0, le=1.0)
    # Story 8-3O (decision 3) — crop persistence extension. Default off so
    # existing callers (Story 8.5 crosscheck, tests) are byte-for-byte unchanged.
    gtin: Optional[str] = None
    persist_crops: bool = False


class ClassifyResult(BaseModel):
    bbox: Optional[Dict[str, int]] = None
    t3777_code: str
    confidence: float
    method: str
    uncertain: bool = False
    # Optional provenance for the GHS pilot; existing result fields remain unchanged.
    evidence: Optional[Dict[str, Any]] = None
    reference_version: Optional[str] = None
    requires_review: Optional[bool] = None
    # Set only when persist_crops=True: MinIO object key of the saved crop PNG.
    crop_path: Optional[str] = None


def _crop_object_key(gtin: str, source: str, bbox: Optional[Dict[str, int]]) -> str:
    """Idempotent crop key: artwork-crops/{gtin}/{sha1(source+bbox)[:12]}.png.

    The same (source image, bbox) always maps to the same key, so re-running
    classify for an artwork overwrites rather than duplicates (decision 3).
    """
    box = bbox or {}
    digest_src = (
        f"{source}|{box.get('x')}|{box.get('y')}|{box.get('width')}|{box.get('height')}"
    )
    digest = hashlib.sha1(digest_src.encode("utf-8")).hexdigest()[:12]
    return f"artwork-crops/{gtin}/{digest}.png"


class ClassifyResponse(BaseModel):
    results: List[ClassifyResult]


def _is_blank_crop(crop: Any) -> bool:
    """Reference-admission rule applied to a BGR uint8 crop; fail-open on any error."""
    import app.services.reference_content as reference_content
    from app.services import classification

    if not (
        isinstance(crop, np.ndarray)
        and crop.ndim == 3
        and crop.shape[2] == 3
        and crop.dtype == np.uint8
    ):
        return False
    try:
        return not reference_content.has_visible_content(classification._to_pil(crop))
    except Exception as exc:
        logger.warning(
            "Blank-crop check failed; classifying anyway",
            extra={"error": str(exc)[:200]},
        )
        return False


@router.post("/artwork/classify", response_model=ClassifyResponse)
@strict_runtime_endpoint
async def classify_artwork(
    request: ClassifyRequest, http_request: Request = None  # type: ignore[assignment]
) -> ClassifyResponse:
    """
    Classify each localised region of an artwork to a T3777 keurmerk (FR47).

    Called by the cross-check flow (8.5) after localization (8.3). Per crop it
    returns the classify_crop result (t3777_code + confidence + method +
    uncertain). 'uncertain' is a marking for 8.5 routing, not a filter — every
    region flows through with its result.
    """
    import cv2

    from app.services.classification import CLASSIFY_UNKNOWN_CODE, classify_crop

    # Load the source image (storage_path takes precedence over inline b64).
    if request.storage_path:
        try:
            img_bytes = await strict_blocking(
                _training_image_bytes, request.storage_path, request.strict_runtime
            )
        except Exception as exc:
            if request.strict_runtime:
                raise HTTPException(
                    status_code=503, detail="Source storage unavailable"
                ) from exc
            raise HTTPException(
                status_code=422,
                detail=f"Kon artwork niet ophalen uit storage: {request.storage_path}",
            ) from exc
        img_arr = np.frombuffer(img_bytes, dtype=np.uint8)
        img = await strict_blocking(cv2.imdecode, img_arr, cv2.IMREAD_COLOR)
        if img is None:
            raise HTTPException(status_code=422, detail="Kon artwork niet decoderen")
    elif request.image_b64:
        try:
            img = await strict_blocking(_decode_image, request.image_b64)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid image_b64: {exc}")
    else:
        raise HTTPException(
            status_code=422, detail="Either storage_path or image_b64 is required"
        )

    h, w = img.shape[:2]

    # Build the list of (bbox, crop) to classify. No crops → whole image.
    regions: List[Dict[str, Any]] = []
    if request.crops:
        for box in request.crops:
            x0 = max(0, min(box.x, w))
            y0 = max(0, min(box.y, h))
            x1 = max(0, min(box.x + box.width, w))
            y1 = max(0, min(box.y + box.height, h))
            if x1 <= x0 or y1 <= y0:
                logger.warning(
                    "Skipping out-of-bounds crop", extra={"bbox": box.model_dump()}
                )
                continue
            regions.append({"bbox": box.model_dump(), "crop": img[y0:y1, x0:x1]})
    else:
        regions.append({"bbox": None, "crop": img})

    # Crop-persistence source label (decision 3): the storage key when available,
    # else a stable inline-source marker so the idempotent key is deterministic.
    persist = request.persist_crops and bool(request.gtin)
    source_label = request.storage_path or "inline"

    if request.strict_runtime:
        try:
            await _strict_checkpoint()
            await _classification_runtime_ready()
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                status_code=503, detail="Classification runtime is not ready"
            ) from exc
    results: List[ClassifyResult] = []
    blank_crops = 0
    for region in regions:
        await _strict_checkpoint()
        # A crop without visible content (same rule as reference admission) is never
        # embedded: an empty surface would otherwise match an empty reference at 1.0.
        # Fail-open: a failing check logs once and the crop takes the existing chain.
        # The PIL composite runs off-loop (a whole-image region can be 80 MP).
        try:
            if request.strict_runtime:
                blank = await strict_blocking(_is_blank_crop, region["crop"])
            else:
                blank = await asyncio.to_thread(_is_blank_crop, region["crop"])
        except HTTPException:
            raise
        except Exception as exc:
            logger.warning(
                "Blank-crop check failed; classifying anyway",
                extra={"error": str(exc)[:200]},
            )
            blank = False
        if blank:
            blank_crops += 1
            outcome: Dict[str, Any] = {
                "t3777_code": CLASSIFY_UNKNOWN_CODE,
                "confidence": 0.0,
                "method": "embedding",
                "uncertain": True,
                "evidence": {"reason": "blank_crop"},
            }
        else:
            try:
                if request.strict_runtime:
                    outcome = await asyncio.wait_for(
                        classify_crop(
                            region["crop"],
                            confidence_threshold=request.confidence_threshold,
                            strict_runtime=True,
                        ),
                        timeout=cast(
                            StrictRuntimeControl, _STRICT_CONTROL.get()
                        ).remaining(),
                    )
                else:
                    outcome = await classify_crop(
                        region["crop"],
                        confidence_threshold=request.confidence_threshold,
                    )
            except Exception as exc:
                if request.strict_runtime:
                    raise HTTPException(
                        status_code=503,
                        detail="Required classification backend unavailable",
                    ) from exc
                raise
        await _strict_checkpoint()

        crop_path: Optional[str] = None
        if persist and not blank:  # an empty surface is nothing to review
            # Write the crop PNG to MinIO under an idempotent key. A persistence
            # failure must not fail the whole classify call — it is logged and
            # the result simply carries crop_path=None.
            try:
                import cv2 as _cv2

                # Persist a MARGIN-padded crop (readable in review) while keeping
                # the tight crop for classification. The bbox metadata + crop key
                # stay the tight box, so the context overlay and idempotent key
                # are unchanged. Padding is clamped to the image bounds.
                crop_to_save = region["crop"]
                bb = region["bbox"]
                if bb is not None and ARTWORK_CROP_MARGIN > 0:
                    mx = int(round(bb["width"] * ARTWORK_CROP_MARGIN))
                    my = int(round(bb["height"] * ARTWORK_CROP_MARGIN))
                    px0 = max(0, bb["x"] - mx)
                    py0 = max(0, bb["y"] - my)
                    px1 = min(w, bb["x"] + bb["width"] + mx)
                    py1 = min(h, bb["y"] + bb["height"] + my)
                    if px1 > px0 and py1 > py0:
                        crop_to_save = img[py0:py1, px0:px1]

                ok, buf = _cv2.imencode(".png", crop_to_save)
                if ok:
                    key = _crop_object_key(
                        cast(str, request.gtin), source_label, region["bbox"]
                    )
                    storage_service.put_training_image(
                        key, buf.tobytes(), content_type="image/png"
                    )
                    crop_path = key
                else:
                    logger.warning(
                        "Crop PNG encoding failed; crop_path stays null",
                        extra={"bbox": region["bbox"]},
                    )
            except Exception as exc:
                logger.warning(
                    "Crop persistence failed; crop_path stays null",
                    extra={"bbox": region["bbox"], "error": str(exc)},
                )

        results.append(
            ClassifyResult(
                bbox=region["bbox"],
                t3777_code=outcome.get("t3777_code", "UNKNOWN"),
                confidence=float(outcome.get("confidence", 0.0)),
                method=outcome.get("method", "embedding"),
                uncertain=bool(outcome.get("uncertain", False)),
                crop_path=crop_path,
                evidence=outcome.get("evidence"),
                reference_version=outcome.get("reference_version"),
                requires_review=outcome.get("requires_review"),
            )
        )

    logger.info(
        "Artwork classification complete",
        extra={
            "regions": len(results),
            "persisted_crops": persist,
            "blank_crops": blank_crops,
        },
    )
    return ClassifyResponse(results=results)


# ---------------------------------------------------------------------------
# Story 8.7 — Synthetic training-data generation endpoint
# ---------------------------------------------------------------------------


class SynthesizeRequest(BaseModel):
    """Generate synthetic composites for one keurmerk class (Story 8.7).

    ``t3777_code`` selects the class; ``count`` is the number of composites to
    generate; ``seed`` makes the batch reproducible (same seed → same PNGs and
    crop descriptors). Each composite PNG is written to MinIO under
    ``synthetic/{t3777Code}/{seed}.png``.
    """

    t3777_code: str = Field(
        ..., min_length=1, description="Keurmerk class to synthesize for"
    )
    count: int = Field(
        ..., ge=1, le=500, description="Number of composites to generate"
    )
    seed: Optional[int] = Field(None, ge=0, description="Base seed for reproducibility")


class SynthesizedSample(BaseModel):
    t3777_code: str
    crop_path: str
    source_file: str
    bbox: Dict[str, int]
    method: str
    confidence: float
    seed: int


class SynthesizeResponse(BaseModel):
    """Crop descriptors for the generated composites.

    The caller (apps/api) registers these through the 8.6 path
    (POST /artwork/:gtin/register-training-data) with method='synthetic'. This
    service never writes training_data — image work + MinIO persistence here,
    persistence of records in apps/api (single registration path).
    """

    t3777_code: str
    generated: int
    samples: List[SynthesizedSample]


@router.post("/artwork/synthesize", response_model=SynthesizeResponse)
async def synthesize_artwork(request: SynthesizeRequest) -> SynthesizeResponse:
    """
    Generate ``count`` synthetic composites for ``t3777_code`` (FR50).

    Loads the active reference variants and real cached artwork backgrounds,
    composes deterministic samples (scale/rotation/HSV/blur via RandomState),
    writes each PNG to MinIO and returns crop descriptors for 8.6 registration.

    Returns an empty ``samples`` list (generated=0) when no usable references or
    backgrounds exist (open-input gate) — never a 5xx for that expected case.
    """
    from app.services.synthesis import synthesize_for_class

    try:
        samples = await synthesize_for_class(
            request.t3777_code, request.count, seed=request.seed
        )
    except Exception as exc:
        logger.error(
            "Synthetic generation failed",
            extra={"t3777_code": request.t3777_code, "error": str(exc)},
        )
        raise HTTPException(
            status_code=500, detail="Synthetische generatie mislukt"
        ) from exc

    logger.info(
        "Synthetic generation complete",
        extra={"t3777_code": request.t3777_code, "generated": len(samples)},
    )
    return SynthesizeResponse(
        t3777_code=request.t3777_code,
        generated=len(samples),
        samples=[
            SynthesizedSample(
                t3777_code=s["t3777_code"],
                crop_path=s["crop_path"],
                source_file=s["source_file"],
                bbox=s["bbox"],
                method=s["method"],
                confidence=s["confidence"],
                seed=s["seed"],
            )
            for s in samples
        ],
    )


# ---------------------------------------------------------------------------
# K4-aa scan route (spec-logo-scan-k4aa): one call finds, names and gates marks.
# ---------------------------------------------------------------------------


class K4aaScanRequest(BaseModel):
    image_b64: str
    strict_runtime: Literal[True]
    remaining_budget_ms: Optional[int] = Field(None, ge=1, le=165000)


@router.post("/artwork/scan-k4aa")
@strict_runtime_endpoint
async def scan_k4aa(
    request: K4aaScanRequest, http_request: Request = None  # type: ignore[assignment]
) -> Dict[str, Any]:
    """Gemini 3.8 Flash (zero-retention providers only) + SigLIP 2 top-3 gate.

    Auth: NONE — internal-service endpoint like localize/classify. A provider or
    reference failure answers 503 ``K4-aa recognition unavailable (<class>)``.
    """
    from app.services import k4aa

    try:
        data = base64.b64decode(request.image_b64, validate=True)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid image") from None

    def unavailable(klasse):
        return HTTPException(
            status_code=503, detail=f"K4-aa recognition unavailable ({klasse})"
        )

    try:
        return await k4aa.scan(
            data, cast(StrictRuntimeControl, _STRICT_CONTROL.get()).remaining
        )
    except k4aa.K4aaError as exc:
        if exc.klasse == "image_invalid":
            raise HTTPException(status_code=422, detail="Invalid image") from None
        raise unavailable(exc.klasse) from None
    except HTTPException as exc:
        if exc.status_code == 504:
            raise unavailable("budget_exhausted") from None
        raise  # 499: the caller disconnected
    except asyncio.TimeoutError:
        raise unavailable("budget_exhausted") from None
    except Exception as exc:
        # Class name only: an exception text could carry provider content.
        logger.error(f"K4-aa scan failed unexpectedly ({type(exc).__name__})")
        raise unavailable("internal_error") from None


class K4aaSyncRequest(BaseModel):
    limit: int = Field(default=1000, ge=1, le=1000)


@router.post("/artwork/k4aa/reference-embeddings/sync")
async def sync_k4aa_reference_embeddings(
    request: K4aaSyncRequest = None,  # type: ignore[assignment]
) -> Dict[str, Any]:
    """Add missing or moved SigLIP 2 reference embeddings; never deletes.

    Auth: NONE — internal-service endpoint (same posture as
    rebuild-reference-embeddings). 409 while another sync holds the lock.
    """
    from app.services import k4aa

    try:
        return await k4aa.sync_reference_embeddings(
            limit=(request or K4aaSyncRequest()).limit
        )
    except k4aa.K4aaError as exc:
        status = 409 if exc.klasse == "sync_busy" else 503
        raise HTTPException(
            status_code=status,
            detail=f"K4-aa reference sync unavailable ({exc.klasse})",
        ) from None
