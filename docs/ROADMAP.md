# Roadmap — Outlier

---

## Phase 0 — Prototype (Current)

**Goal:** One working module, fully testable, zero external dependencies.

- [x] Repository structure, CLAUDE.md, AGENTS.md, docs
- [x] Schemas and SQLite storage layer
- [x] Synthetic fixture dataset (5+ creators, 10+ posts each)
- [x] MAD z-score outlier scoring algorithm
- [x] Edge case handling (zero baseline, insufficient history, missing data)
- [x] CLI: ingest, radar, show-post
- [x] pytest suite passing
- [ ] VIDEO.md import command (`import-video`)
- [ ] JSON export command (`export`)

---

## Phase 1 — Live Data (n8finds Pilot)

**Goal:** Run Outlier Radar against real n8finds Instagram data.

- [ ] Activate Apify integration with real API token
- [ ] Ingest n8finds profile and historical posts
- [ ] Validate outlier scores against manually-known high performers
- [ ] Calibrate scoring thresholds based on real distribution
- [ ] Document findings in `private/n8finds/`

**Milestone:** Successfully identifies top 3 n8finds posts from real data.

---

## Phase 2 — Creative Intelligence

**Goal:** Understand *why* outliers perform.

- [ ] Manual creative feature annotation workflow (CLI)
- [ ] REA Video integration: automated VIDEO.md generation for authorized videos
- [ ] Creative feature comparison: outliers vs. median vs. underperformers
- [ ] Hypothesis generator: structured records with evidence citations
- [ ] Hypothesis schema: `hypothesis_text`, `feature_dimension`, `evidence_post_ids`, `engagement_delta`, `confidence`

**Milestone:** Generates 3+ evidence-backed hypotheses from n8finds data.

---

## Phase 3 — Experiment Designer

**Goal:** Turn hypotheses into actionable tests.

- [ ] Experiment schema: hypothesis → measurable test → outcome tracking
- [ ] CLI: `python -m backend.main suggest-experiment --hypothesis <id>`
- [ ] Outcome recording: `python -m backend.main record-outcome --experiment <id>`
- [ ] Simple evidence base update: re-score hypotheses as outcomes come in

**Milestone:** n8finds runs one experiment and reports outcome back to Outlier.

---

## Phase 4 — Multi-Creator and Multi-Platform

**Goal:** Scale beyond n8finds and Instagram.

- [ ] Multi-platform schema (TikTok, YouTube Shorts)
- [ ] ScrapeGraphAI integration for caption and landing page enrichment
- [ ] Last30Days Skill integration for trend context
- [ ] Competitor benchmarking: outlier score relative to niche, not just creator history
- [ ] Simple web UI (read-only dashboard)

---

## Phase 5 — Open Source Launch

**Goal:** Public release as a credible open-source tool.

- [ ] Clean public API (Python library + CLI)
- [ ] Contributor documentation
- [ ] Example notebooks
- [ ] GitHub Actions CI
- [ ] 1.0 release tag

---

## Deferred Indefinitely

- AI content generation (out of scope)
- Real-time streaming ingestion
- Paid SaaS tier
- Unauthorized platform scraping
