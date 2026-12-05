- source_plan: `_bmad-output/plan-321-mypy-deel2.md`
  summary: Keurmerk-gate: een model-JSON met scalaire `coef` geeft een IndexError in plaats van fail-open.
  evidence: `apps/ml-service/app/services/keurmerk_gate.py` gebruikt `coef.shape[0]` buiten de try van `_load_gate`; bestond al voor deze wijziging.
- source_plan: `_bmad-output/plan-321-mypy-deel2.md`
  summary: mypy slaat ongeannoteerde functies in ml-service over.
  evidence: mypy meldt `annotation-unchecked` bij o.a. database.py, model_manager.py; geen `--check-untyped-defs` in CI.
- source_plan: `_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks-plan.md`
  summary: De voornaam van een medewerker staat nog in lopende tekst en in twee bestandsnamen; interne hostnamen buiten media- en acc/stage-vormen staan nog in oudere onderzoeksdocumenten.
  evidence: Buiten de verhaalgrens (persoonlijke paden, modelherkomst, mediahost); vervangen is een besluit van de opdrachtgever, de bewaking kent geen woordenlijst.
- source_plan: `_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks-plan.md`
  summary: De bewaking ziet geen merknaam in andere velden van de modelherkomst dan de naam van de brongroep.
  evidence: Alleen vormen worden getoetst; een openbare repo kan geen lijst echte namen dragen.
