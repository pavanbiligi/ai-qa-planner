# Changelog

## [2.0.0] - 2026-12-31
### Added
- Centralized config & safe feature-name validation (`pipeline/config.py`).
- Dedicated prompt templates (`pipeline/prompts.py`) and Pydantic schemas (`pipeline/schemas.py`).
- Atomic file writes with automatic `history/` backups (`pipeline/storage.py`).
- Structured memory management with rule IDs, scope, status, source feature, and duplicate detection (`pipeline/memory.py`).
- Instant free-tier model fallback on `429`/`500`/`503` in `pipeline/llm_cache.py`.
- 5 new QA skills: Accessibility, Performance, Observability, Data Integrity, Compatibility.
- Expanded `step4_eval.py` (IDs, orphan refs, invalid categories, traceability, scenario-to-TC ratio).
- Shared `pipeline/engine.py`, `ARCHITECTURE.md`, `CHANGELOG.md`, `pytest` unit tests, and GitHub Actions CI.

## [1.0.0] - 2026-12-31
### Added
- Initial 4-step pipeline, Streamlit UI (`app.py`), persistent memory, living `spec.md`, deterministic cache, and GitHub repo setup.