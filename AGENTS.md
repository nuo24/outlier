# AGENTS.md — Outlier

Guidance for AI coding agents working in this repository.

## Scope of Work

Agents may:
- Read, create, and edit files under `backend/`, `tests/`, `data/fixtures/`, `docs/`
- Run `pytest tests/` to verify correctness
- Run `python -m backend.main` commands to test the CLI
- Install packages listed in `requirements.txt`

Agents must NOT:
- Write to `private/` — this directory is gitignored and may contain sensitive data
- Commit or push any `.env` file or file containing API keys
- Write synthetic data without the `is_synthetic: true` flag
- Modify `.git/` directly
- Make real API calls to Apify or any paid service without explicit user instruction
- Claim causal relationships from engagement correlations — correlation only

## Coding Standards

- Python 3.10+ syntax; use dataclasses, not Pydantic (keep deps minimal)
- Type hints on all function signatures
- Docstrings only when the function's purpose is non-obvious
- Tests in `tests/` using pytest; no mocking of the SQLite layer — use an in-memory DB
- Keep SQL in `database.py`; keep scoring logic in `intelligence/outlier_score.py`

## Synthetic Data Rules

All fixture records must include `"is_synthetic": true` and use clearly fictional usernames
(e.g., `creator_alpha`, `n8finds_test`). Never mix synthetic and real records in the same
database without a clear flag.

## Integration Touch Points

| System | File | Status | Notes |
|---|---|---|---|
| Apify Instagram Scraper | `backend/integrations/apify_client.py` | Stub | Requires APIFY_API_TOKEN |
| REA Video | `backend/intelligence/video_analysis.py` | Planned | Import VIDEO.md first |
| ScrapeGraphAI | Not wired | Planned | LLM enrichment layer |
| Last30Days Skill | Not wired | Planned | Trend context layer |

## Outlier Score Schema

Do not change the scoring schema without updating `docs/ARCHITECTURE.md` and
all affected tests. The score is a float; confidence is `low | medium | high`.
