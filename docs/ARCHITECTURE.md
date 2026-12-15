# Architecture — Outlier

**Version:** 0.1

---

## Overview

Outlier is a Python monolith with a SQLite persistence layer. The design is intentionally simple for the prototype: no microservices, no message queues, no cloud dependencies. Everything runs locally.

```
┌─────────────────────────────────────────────────────┐
│                   CLI (main.py)                      │
└───────────────────────┬─────────────────────────────┘
                        │
         ┌──────────────┼──────────────┐
         ▼              ▼              ▼
  ┌────────────┐ ┌────────────┐ ┌────────────────┐
  │ Integrations│ │Intelligence│ │   Database     │
  │ (Apify,    │ │ (Scoring,  │ │   (SQLite)     │
  │  future)   │ │  Analysis) │ │                │
  └────────────┘ └────────────┘ └────────────────┘
         │              │
         └──────────────┘
                 │
         ┌───────▼────────┐
         │   Schemas      │
         │  (dataclasses) │
         └────────────────┘
```

---

## Data Model

### Creator
```
id              TEXT PRIMARY KEY
username        TEXT UNIQUE
platform        TEXT  (instagram | tiktok | youtube)
follower_count  INTEGER
niche           TEXT
is_synthetic    INTEGER (0|1)
created_at      TEXT (ISO-8601)
```

### Post
```
id              TEXT PRIMARY KEY
creator_id      TEXT FK → Creator
platform_post_id TEXT  (original platform ID)
platform        TEXT
media_type      TEXT  (image | video | reel | carousel)
posted_at       TEXT (ISO-8601)
likes           INTEGER
comments        INTEGER
shares          INTEGER
saves           INTEGER
views           INTEGER
reach           INTEGER
caption         TEXT
hashtags        TEXT  (JSON array)
url             TEXT
is_synthetic    INTEGER (0|1)
```

### OutlierScore
```
id              TEXT PRIMARY KEY
post_id         TEXT FK → Post
creator_id      TEXT FK → Creator
score           REAL   (MAD z-score; higher = more outlier)
method          TEXT   (mad_zscore | ratio)
baseline_median REAL
baseline_mad    REAL
baseline_n      INTEGER
confidence      TEXT   (low | medium | high)
computed_at     TEXT (ISO-8601)
```

### CreativeFeatures
```
id                      TEXT PRIMARY KEY
post_id                 TEXT FK → Post
source                  TEXT  (manual | video_md_import | rea_video_automated)
hook_type               TEXT
hook_text               TEXT
hook_duration_seconds   REAL
composition             TEXT
avg_shot_duration_sec   REAL
cut_count               INTEGER
editing_pace            TEXT
audio_type              TEXT
has_trending_audio      INTEGER (0|1)
caption_style           TEXT
hashtag_count           INTEGER
cta_in_caption          INTEGER (0|1)
arc                     TEXT
product_placement       TEXT
cta_type                TEXT
cta_position            TEXT
emotional_appeal        TEXT
raw_video_md            TEXT  (full VIDEO.md text if imported)
annotated_at            TEXT (ISO-8601)
```

### SourceEvidence
```
id              TEXT PRIMARY KEY
post_id         TEXT FK → Post
source_type     TEXT  (apify | synthetic | manual | video_md)
raw_data        TEXT  (JSON blob)
collected_at    TEXT (ISO-8601)
confidence      REAL  (0.0–1.0)
```

---

## Scoring Algorithm

### Engagement Rate

```
engagement_rate = (likes + comments + shares + saves) / max(follower_count, 1) * 100
```

Views and reach are stored but not included in the primary engagement rate to maintain cross-creator comparability. They are used as secondary signals.

### Outlier Score (MAD Z-Score)

For each creator, using all historical posts as baseline:

```python
median_er  = median(post.engagement_rate for post in creator_posts)
mad        = median(abs(er - median_er) for er in engagement_rates)
score      = (post.engagement_rate - median_er) / max(mad * 1.4826, 0.001)
```

The 1.4826 constant makes MAD consistent with standard deviation for normal distributions. The `max(..., 0.001)` prevents division by zero when all posts have identical engagement.

### Confidence

| Baseline posts | Confidence |
|---|---|
| < 5 | low |
| 5–19 | medium |
| ≥ 20 | high |

### Edge Cases

| Scenario | Handling |
|---|---|
| Zero follower count | Use `max(followers, 1)` |
| All posts identical engagement | MAD = 0 → floor to 0.001 |
| No historical posts | Score = None, confidence = low |
| Missing likes/comments | Treat as 0 |
| Single post creator | Score = 0, confidence = low |

---

## Integration Architecture

### Apify Instagram Profile Scraper

```
ApifyClient.fetch_profile(username) → List[Post]
```

- Requires `APIFY_API_TOKEN` in `.env`
- Returns public profile data only
- Rate: ~$0.0026/profile on pay-per-event
- Output mapped to `Post` schema via `apify_client.py`

### REA Video (Apache-2.0)

REA Video reverse-engineers videos shot-by-shot and outputs a `VIDEO.md` file — a structured, timestamped analysis covering footage type, composition, audio, and remake instructions.

**Integration approach (v0.1):** Manual import only.
```
python -m backend.main import-video --post-id <id> --video-md path/to/VIDEO.md
```

This parses the VIDEO.md and populates a `CreativeFeatures` record with `source = video_md_import`.

**Integration approach (future):** Automated pipeline — download authorized video, run REA Video, parse output, ingest features automatically.

**Model requirements:** REA Video can run offline (tools-only mode) or with an optional video-capable LLM (Gemini, Doubao, MiniMax H3) for enhanced classification.

**License note:** REA Video is Apache-2.0. License header must be preserved in any derived integration file.

### ScrapeGraphAI (MIT)

Future enrichment layer. Use to extract structured caption data, product mentions, and link targets from post landing pages. Not wired in v0.1.

### Last30Days Skill (MIT)

Future trend context layer. Use to surface trending topics, sounds, and formats relevant to a creator's niche. Not wired in v0.1.

---

## CLI Design

```
python -m backend.main <command> [options]

Commands:
  ingest        Load data into the database
    --fixture   Load data/fixtures/synthetic_posts.json
    --apify     Fetch live data from Apify (requires APIFY_API_TOKEN)

  radar         Show top outlier posts
    --top N     Show top N posts (default: 10)
    --creator   Filter by creator username
    --min-score Filter by minimum outlier score

  show-post     Show full detail for a post
    <post_id>

  import-video  Import a VIDEO.md file for a post
    --post-id   Target post ID
    --video-md  Path to VIDEO.md file

  export        Export outlier report as JSON
    --output    Output file path
```

---

## File Naming Conventions

- Schemas: `schemas.py` — one file, all dataclasses
- Database: `database.py` — all SQL, no business logic
- Scoring: `intelligence/outlier_score.py`
- Video analysis: `intelligence/video_analysis.py` (planned)
- Apify integration: `integrations/apify_client.py`
- Tests: `tests/test_<module>.py`
