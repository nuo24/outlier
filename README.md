# Outlier

**Transform internet intelligence into actionable creative strategies.**

Outlier is an open-source marketing engineering platform. It ingests public social data, scores content performance, and investigates the creative patterns behind exceptional engagement — producing evidence-backed hypotheses and measurable experiments.

## Status

Early prototype — Outlier Radar module only.

## Modules

| Module | Status | Description |
|---|---|---|
| **Outlier Radar** | Active | Identifies unusually high-performing Instagram posts relative to a creator's historical engagement |
| Creative Intelligence | Planned | Extracts normalized creative features from high-performing content |
| Hypothesis Engine | Planned | Generates evidence-backed creative hypotheses |
| Experiment Designer | Planned | Recommends measurable A/B experiments |

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Load synthetic fixture data
python -m backend.main ingest --fixture

# Show top outlier posts across all creators
python -m backend.main radar --top 10

# Filter by creator
python -m backend.main radar --creator n8finds --top 5

# Show full post detail
python -m backend.main show-post <post_id>
```

## Project Structure

```
outlier/
├── backend/
│   ├── integrations/     # Apify client, future platform connectors
│   ├── intelligence/     # Outlier scoring, creative feature analysis
│   ├── schemas.py        # Dataclass schemas for all entities
│   ├── database.py       # SQLite storage layer
│   └── main.py           # CLI entry point
├── data/
│   └── fixtures/         # Clearly labeled synthetic test data
├── docs/                 # PRD, architecture, research, roadmap
└── tests/                # pytest suite
```

## Data Policy

- All fixture data is **synthetic** and explicitly labeled `is_synthetic: true`
- No real credentials, API keys, or personal data are committed
- Apify integration requires your own API key (see `.env.example`)
- Do not scrape platforms without reviewing their Terms of Service

## License

MIT
