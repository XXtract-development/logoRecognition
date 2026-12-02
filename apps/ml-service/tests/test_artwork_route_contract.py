"""Type cleanup must not change how FastAPI reads the artwork routes (item 321)."""

from fastapi import FastAPI

from app.api import artwork


def test_injected_request_and_optional_sync_body_are_unchanged():
    app = FastAPI()
    app.include_router(artwork.router)
    paths = app.openapi()["paths"]

    for path in ("/artwork/localize", "/artwork/classify", "/artwork/scan-k4aa"):
        operation = paths[path]["post"]
        assert "parameters" not in operation  # http_request stays injected
        assert operation["requestBody"]["required"] is True

    sync = paths["/artwork/k4aa/reference-embeddings/sync"]["post"]
    assert not sync["requestBody"].get("required", False)
    assert artwork.K4aaSyncRequest().limit == 1000
