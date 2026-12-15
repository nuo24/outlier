# Outlier — Codex Handoff Document

**Date:** 2026-12-15
**Repo:** https://github.com/nuo24/outlier
**Owner:** Nathan Okolo (@nuo24)

---

## What This Project Is

Outlier is an open-source marketing engineering platform. The goal is to transform internet intelligence into actionable creative strategies — identifying unusually high-performing social content and explaining *why* it outperformed so the creator can replicate it.

**First real customer:** n8finds (`@n8.finds` on Instagram) — Nathan's affiliate fashion/gadget business.

**Current module:** Outlier Radar — identifies Instagram posts that significantly outperform a creator's historical engagement baseline, using a MAD z-score algorithm.

---

## What's Already Built

```
outlier/
├── backend/
│   ├── schemas.py                  # Dataclasses: Creator, Post, OutlierScore, CreativeFeatures, SourceEvidence
│   ├── database.py                 # Full SQLite layer — all SQL lives here
│   ├── main.py                     # CLI: ingest, radar, show-post, import-video, export
│   ├── intelligence/
│   │   └── outlier_score.py        # MAD z-score scoring algorithm
│   └── integrations/
│       └── apify_client.py         # Apify Instagram scraper integration
├── data/fixtures/
│   └── synthetic_posts.json        # 5 synthetic creators, 37 posts, 5 engineered outliers
├── docs/
│   ├── PRD.md                      # Full product requirements
│   ├── ARCHITECTURE.md             # Data model, scoring design, integration specs
│   ├── RESEARCH.md                 # REA Video, ScrapeGraphAI, Apify, Last30Days notes
│   └── ROADMAP.md                  # 5-phase roadmap
├── tests/
│   └── test_outlier_score.py       # 30 pytest tests — all passing
├── .github/workflows/test.yml      # CI: runs pytest on every push
├── CLAUDE.md                       # Instructions for AI agents
└── AGENTS.md                       # Scope rules and coding standards
```

---

## How to Run It

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install apify-client

# Load synthetic test data
python -m backend.main ingest --fixture

# Load real n8finds data from Apify (requires APIFY_API_TOKEN in .env)
python -m backend.main ingest --apify n8.finds

# Show top outlier posts
python -m backend.main radar --top 10

# Filter by creator
python -m backend.main radar --creator n8finds --top 10

# Show full post detail
python -m backend.main show-post <post_id>

# Run tests
pytest tests/ -v
```

---

## Known Issues To Fix

### 1. Apify returns incomplete engagement data (most important)

Apify's free-tier Instagram scraper only returned engagement data (likes/comments) for 1 out of 12 n8finds posts. The other 11 came back with 0 engagement, which makes the scoring meaningless for most posts.

**Investigation needed:**
- Try `resultsType: "details"` in the Apify run input instead of `"posts"`
- Check what fields are available in the raw Apify response by printing `items[0]` before mapping
- The field names may differ from what `_map_post()` in `apify_client.py` expects

**File:** `backend/integrations/apify_client.py` — `_map_post()` and `fetch_profile()`

### 2. Real and synthetic creators are mixed in the radar

Running `python -m backend.main radar --top 15` shows synthetic creators (creator_alpha, creator_beta etc.) mixed with real n8finds data. They should be separated.

**Fix needed:**
- Add a `--real-only` and `--synthetic-only` flag to the `radar` command
- Or add an `is_synthetic` column to the `outlier_scores` table and filter on it
- The `is_synthetic` flag already exists on `creators` and `posts` tables — just needs to be joined through

**Files:** `backend/database.py` (`get_top_outliers`), `backend/main.py` (`cmd_radar`)

### 3. Instagram username mismatch

The real Instagram handle is `n8.finds` (with a dot). When ingested via Apify, it's stored as username `n8finds` (no dot). The `--creator` filter uses username, so `--creator n8finds` works, but it's worth confirming the stored username matches what Apify returns.

**Check:** `sqlite-utils rows outlier.db creators`

---

## Architecture Decisions Already Made (Do Not Change Without Updating docs/ARCHITECTURE.md)

| Decision | Reason |
|---|---|
| MAD z-score, not standard deviation | Robust to outliers already in the baseline |
| Engagement rate = (likes+comments+shares+saves)/followers | Views excluded for cross-creator comparability |
| SQLite WAL mode | Simple, local, zero-config |
| All SQL in database.py | No SQL in other modules |
| Synthetic flag on every record | Safe mixing of real and test data |
| VIDEO.md import before automated pipeline | Gets creative features usable immediately |

---

## Constraints (Hard Rules)

- Python + SQLite only — no external database
- No AI content generation
- No unauthorized platform scraping
- Never commit API keys — use `.env`
- All synthetic data must have `is_synthetic: true`
- Never claim causal relationships from engagement correlations — correlation language only
- Do not write to `private/` directory

---

## Environment Variables

```
APIFY_API_TOKEN=<token>     # Required for live Instagram data
DATABASE_PATH=outlier.db    # Optional, defaults to outlier.db
LOG_LEVEL=INFO              # Optional
```

---

## Next Implementation Steps (Priority Order)

### Priority 1 — Fix Apify data quality
Debug why 11/12 n8finds posts returned 0 engagement. Print the raw Apify response and map fields correctly. The `likes`, `comments`, `shares`, `saves` fields may have different names in the actual API response.

### Priority 2 — Separate real vs synthetic in radar
Add `--real-only` flag to `python -m backend.main radar`. Join through `creators.is_synthetic` in `get_top_outliers()`.

### Priority 3 — Creative feature annotation CLI
Add a `python -m backend.main annotate-post --post-id <id>` command that prompts for creative feature fields interactively. This enables manual annotation of n8finds top posts before REA Video automation is built.

### Priority 4 — REA Video VIDEO.md import
The `import-video` CLI command is already built. Test it with a real VIDEO.md file from REA Video against the top n8finds post. REA Video repo: https://github.com/JuneYaooo/rea-video (Apache-2.0).

### Priority 5 — Hypothesis generator
Once creative features are annotated on 5+ posts, build `backend/intelligence/hypothesis.py` that compares outlier creative features against median post features and generates structured hypothesis records (not freeform text).

---

## Planned Future Integrations

| Tool | Purpose | Status |
|---|---|---|
| REA Video (Apache-2.0) | Structured video analysis → VIDEO.md → CreativeFeatures | Planned — manual import ready |
| ScrapeGraphAI (MIT) | Caption/landing page enrichment | Deferred — needs LLM |
| Last30Days Skill (MIT) | Trend context for hypothesis generation | Deferred |
| Apify Instagram Scraper | Live engagement data | Active — needs data quality fix |

---

## Testing

```bash
pytest tests/ -v
# 30 tests, all passing
# Covers: engagement rate, MAD, confidence, edge cases, fixture integration
```

CI runs automatically on every push via `.github/workflows/test.yml`.

---

## What Success Looks Like

Outlier Radar is working correctly when:
1. It ingests real n8finds posts with accurate engagement data
2. It correctly ranks posts by outlier score relative to n8finds' own history
3. The top-scored post matches what Nathan knows to be his best-performing content
4. Creative features can be attached to that top post
5. A hypothesis is generated explaining what made it outperform
