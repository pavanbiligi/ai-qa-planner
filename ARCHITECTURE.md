# Architecture — `ai-qa-planner`

## Design Principles
- **Zero Assumptions:** Ambiguities pause at Gate 1 (`01_questions.json`) before scenarios exist.
- **Scenario-First:** Gate 2 (`02_scenarios_approved.json`) locks scope before detailed test expansion.
- **Framework-Owned Memory:** Confirmed rules live in `memory/product_knowledge.json` with IDs, scope, status, and duplicate detection—never assumed silently.
- **Editable QA Skills:** Domain-agnostic testing checklists live in `skills/*.md` and load dynamically.
- **Single Shared Engine:** Both `app.py` (Streamlit UI) and `pipeline/step*.py` (CLI) call the same core logic in `pipeline/engine.py`.

## Module Map
- `pipeline/config.py` — Paths, model list, valid categories, CSV schema, safe feature-name validation.
- `pipeline/prompts.py` — Central prompt templates for Gates 1, 2, and Step 3.
- `pipeline/schemas.py` — Pydantic v2 validation for every LLM JSON response.
- `pipeline/storage.py` — Atomic temp-file writes and timestamped `history/` backups.
- `pipeline/memory.py` — Rule IDs (`RULE-XXX`), scope/status filtering, and duplicate prevention.
- `pipeline/llm_cache.py` — Deterministic client (`temperature=0`), instant fallback on `429`/`500`/`503`, SHA-256 cache.
- `pipeline/engine.py` — Shared step runners, CSV export, and Markdown spec updater.
- `pipeline/step4_eval.py` — 100-point automated evaluator (coverage, IDs, traceability, categories, ratio).
- `tests/` — Pytest suite + `.github/workflows/ci.yml` running on every push.