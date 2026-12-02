- source_plan: `_bmad-output/plan-321-mypy-deel2.md`
  summary: Keurmerk-gate: een model-JSON met scalaire `coef` geeft een IndexError in plaats van fail-open.
  evidence: `apps/ml-service/app/services/keurmerk_gate.py` gebruikt `coef.shape[0]` buiten de try van `_load_gate`; bestond al voor deze wijziging.
- source_plan: `_bmad-output/plan-321-mypy-deel2.md`
  summary: mypy slaat ongeannoteerde functies in ml-service over.
  evidence: mypy meldt `annotation-unchecked` bij o.a. database.py, model_manager.py; geen `--check-untyped-defs` in CI.
