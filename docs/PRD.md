# Product Requirements Document — Outlier

**Version:** 0.1 (Radar prototype)
**Status:** Active development

---

## Problem

Content creators and marketers generate hundreds of posts per year. The vast majority perform at baseline; a small number dramatically outperform. Without tooling, identifying these outliers and understanding *why* they succeeded is a manual, slow, and anecdote-driven process.

Existing analytics tools report what happened. Outlier investigates *why* it happened and recommends what to try next.

---

## Product Vision

Outlier transforms internet intelligence into actionable creative strategies, original content, marketing experiments, and GTM opportunities — beginning with a single, verifiable signal: unusually high engagement relative to a creator's own history.

---

## First Customer

**n8finds** — an existing affiliate fashion business. n8finds will serve as the first real-data test case once the prototype is validated on synthetic data.

---

## Module 1: Outlier Radar

### Objective

Identify Instagram posts that perform significantly above a creator's historical engagement median, with scored confidence and creative feature annotations.

### Functional Requirements

| ID | Requirement |
|---|---|
| R-01 | Ingest creator profiles and historical posts from Apify or synthetic fixtures |
| R-02 | Compute per-creator engagement baseline (median engagement rate) |
| R-03 | Score each post against its creator's baseline using MAD z-score |
| R-04 | Flag low-confidence scores when fewer than 5 baseline posts exist |
| R-05 | Store all data in SQLite with clear synthetic/real separation |
| R-06 | CLI: display top-N outlier posts across all creators or per creator |
| R-07 | CLI: display full post detail including score, confidence, and evidence |
| R-08 | Import VIDEO.md analysis output and attach creative features to a post |
| R-09 | Export outlier report as JSON |

### Non-Goals (v0.1)

- No frontend
- No AI content generation
- No automated video processing pipeline (VIDEO.md import only)
- No real-time data streaming
- No multi-platform support beyond Instagram

---

## Module 2: Creative Intelligence (Planned)

### Objective

Compare high-performing posts against ordinary and underperforming posts. Extract normalized creative features. Surface patterns associated with exceptional performance.

### Creative Feature Schema

Each post may carry a `CreativeFeatures` record covering:

| Dimension | Fields |
|---|---|
| Hook | `hook_type` (question/statement/shock/curiosity), `hook_text`, `hook_duration_seconds` |
| Visual | `composition` (centered/rule-of-thirds/flat-lay/closeup), `dominant_colors`, `aspect_ratio` |
| Pacing | `avg_shot_duration_seconds`, `cut_count`, `editing_pace` (slow/medium/fast) |
| Audio | `audio_type` (music/voiceover/ambient/none), `music_genre`, `has_trending_audio` |
| Caption | `caption_style` (story/list/question/emoji-led/minimal), `hashtag_count`, `cta_in_caption` |
| Storytelling | `arc` (problem-solution/before-after/how-to/vlog/review), `pov` (first/third) |
| Product | `product_placement` (none/organic/explicit), `product_screen_time_pct` |
| CTA | `cta_type` (swipe-up/link-in-bio/comment/follow/none), `cta_position` (early/mid/end) |
| Emotion | `emotional_appeal` (aspirational/humorous/educational/relatable/urgent) |

**Source:** `manual` annotation, `video_md_import`, or future `rea_video_automated`.

### Intelligence Layer Requirements

| ID | Requirement |
|---|---|
| C-01 | Compare creative features of outlier posts vs. median and underperforming posts |
| C-02 | Generate creative hypotheses as structured records (not freeform text) |
| C-03 | Each hypothesis must cite specific evidence (post IDs, engagement deltas) |
| C-04 | Hypotheses must use correlational language only — never causal claims |
| C-05 | Recommend measurable experiments for each hypothesis |
| C-06 | Track experiment outcomes when results are reported back |

---

## Module 3: Experiment Designer (Planned)

Recommend A/B test structures based on validated hypotheses. Track experiment outcomes. Update the evidence base as results come in.

---

## Constraints

- Python + SQLite (no external DB in prototype)
- No paid API subscriptions required for initial prototype
- No unauthorized platform scraping
- All synthetic data explicitly flagged
- Upstream license notices preserved

---

## Success Metrics (Prototype)

1. Correctly identifies top outlier posts from synthetic fixture (score > 2.0 z-score)
2. All pytest tests pass
3. CLI renders top-10 report without errors
4. VIDEO.md import populates creative features on a post record
5. Zero API keys or real data in git history
