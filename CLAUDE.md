# CLAUDE.md — Outlier

## Project Overview

Outlier is an open-source marketing engineering platform. The first module, **Outlier Radar**, identifies unusually high-performing social posts relative to a creator's historical engagement baseline, then extracts creative features to generate evidence-backed hypotheses.

## Repository Layout

```
backend/schemas.py          — all dataclass definitions
backend/database.py         — SQLite layer, all SQL lives here
backend/intelligence/       — scoring and analysis algorithms
backend/integrations/       — external API clients (Apify etc.)
backend/main.py             — CLI entry point (argparse)
data/fixtures/              — synthetic test data only
docs/                       — PRD, architecture, research, roadmap
tests/                      — pytest; run with: pytest tests/
private/                    — gitignored; never read or write here
```

## Running the Project

```bash
source .venv/bin/activate
python -m backend.main ingest --fixture   # load synthetic data
python -m backend.main radar --top 10    # show outliers
pytest tests/ -v                          # run tests
```

## Key Constraints

- Python + SQLite only (no external DB)
- No AI content generation in prototype
- No unauthorized platform scraping
- No real API keys committed — use .env
- All synthetic data must have `is_synthetic: true`
- Do not write to `private/` or `data/real/`

## Scoring Algorithm

Outlier score is computed per creator using the **MAD z-score** method:

```
score = (post_engagement_rate - creator_median) / max(creator_MAD, 0.001)
```

Confidence levels:
- `low` — fewer than 5 baseline posts
- `medium` — 5–19 baseline posts
- `high` — 20+ baseline posts

## Integration Notes

- **Apify**: `backend/integrations/apify_client.py` — requires `APIFY_API_TOKEN` in `.env`
- **REA Video**: import existing VIDEO.md analysis via `python -m backend.main import-video`
- **ScrapeGraphAI**: future enrichment layer, not wired yet

## Data Policy

Never commit: API keys, real creator data, real post data, personal information.
Fixture data lives only in `data/fixtures/` and is clearly labeled synthetic.
