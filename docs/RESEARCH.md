# Research — Integration Candidates

**Last updated:** 2026-12-15

---

## 1. ScrapeGraphAI

**Repository:** https://github.com/scrapegraphai/scrapegraph-ai
**License:** MIT
**Status:** Installed in .venv

### Summary
AI-powered web scraping library using LLMs and graph-based extraction logic. Users specify desired output via natural language prompts; the library handles DOM traversal, extraction, and structuring automatically. Supports multiple LLM backends (OpenAI, Groq, Azure, Gemini, Ollama).

### Key Dependencies
- Python
- Playwright (browser automation)
- LLM provider (OpenAI, Groq, Ollama, etc.)

### Execution Interface
```python
from scrapegraphai.graphs import SmartScraperGraph

graph = SmartScraperGraph(
    prompt="Extract all post captions and engagement counts",
    source="https://...",
    config={"llm": {"model": "ollama/llama3", ...}}
)
result = graph.run()
```

### Output Format
Structured dict/JSON with nested objects matching the prompt's intent.

### Integration Recommendation
**Future enrichment layer.** Use to extract structured product mentions, caption intent, and link targets from post landing pages. Not required for v0.1 prototype. Deferred because it requires a paid or locally-hosted LLM.

---

## 2. REA Video

**Repository:** https://github.com/JuneYaooo/rea-video
**License:** Apache-2.0
**Status:** Not installed — manual VIDEO.md import only in v0.1

### Summary
"Reverse-engineer any video, shot by shot." REA Video classifies footage origin (live-filmed, AI-generated, code/animation) and produces detailed, timestamped reconstruction guidance. Outputs a `VIDEO.md` file — a structured, machine-readable analysis compliant with the VIDEO.md open format.

### Key Dependencies
- Python 3.10+
- FFmpeg
- UVR MDX-Net (audio separation)
- BandIt v2 (sound effects isolation)
- videomd library
- Optional: Gemini, Doubao, or MiniMax H3 for enhanced classification

### Execution Interface
```bash
# CLI
rea-video /path/to/video.mp4

# Claude Code plugin
claude plugin marketplace add JuneYaooo/rea-video
```

### Output Format
Two outputs per video:
1. **HTML/PDF report** — human-readable shot breakdown
2. **VIDEO.md** — structured layered analysis:
   - Shot-by-shot timestamps
   - Footage origin classification with confidence
   - Layer decomposition (video track, audio track, effects)
   - Remake methodology

### License Note
Apache-2.0. All derived integration files must preserve the license header.

### Integration Recommendation
**Critical for creative intelligence layer.** Primary tool for structured video analysis.

**v0.1 approach:** Import existing VIDEO.md files manually via CLI command. No automated pipeline required yet.

**Future approach:** Automated pipeline — authorized video download → REA Video execution → VIDEO.md parsing → CreativeFeatures ingestion.

**Model requirements:** Tools-only mode is offline and free. Enhanced mode requires a video-capable LLM. Start with tools-only for prototype.

---

## 3. Taste Skill

**Repository:** https://github.com/Leonxlnx/taste-skill
**License:** MIT (2026)

### Summary
Claude Code skill for building professional, art-directed static company websites. Automates business classification, design system selection (color palette, typography), layout, content population, and multi-breakpoint QA.

### Key Dependencies
- Node 22+
- Chrome/Chromium
- ffmpeg (optional, for WebP output)

### Execution Interface
```bash
npx skills add https://github.com/Leonxlnx/taste-skill --skill "design-taste-frontend"
node scripts/start.mjs deal --page software
```

### Integration Recommendation
**Low priority.** Only relevant if Outlier generates a web-based content distribution layer. Not needed for the intelligence pipeline.

---

## 4. Last30Days Skill

**Repository:** https://github.com/mvanhorn/last30days-skill
**License:** MIT

### Summary
Claude Code research skill that queries 15+ social platforms in parallel (Reddit, X, YouTube, TikTok, HN, Polymarket, etc.), deduplicates results, and synthesizes a ranked brief. Optionally uses ScrapeCreators API for extended coverage.

### Key Dependencies
- Python 3.12+
- yt-dlp
- Node.js
- Optional: ScrapeCreators API key

### Execution Interface
```
/last30days [topic]
```

### Integration Recommendation
**Moderate priority.** Use as a trend context layer: before generating creative hypotheses, run `/last30days [niche]` to surface trending topics, sounds, and formats. Feeds into the hypothesis generation context. Not wired in v0.1.

---

## 5. Apify Instagram Profile Scraper

**Platform:** https://apify.com/apify/instagram-profile-scraper
**License:** Proprietary Apify service
**Pricing:** $1.60 / 1,000 profiles (~$0.0026/profile); $5 free credit on signup

### Summary
Serverless cloud actor that extracts public Instagram profile data: username, follower count, bio, verification status, and up to 12 latest posts with engagement metrics (likes, comments). No local installation required.

### Execution Interface
```python
from apify_client import ApifyClient

client = ApifyClient(token=os.getenv("APIFY_API_TOKEN"))
run = client.actor("apify/instagram-profile-scraper").call(
    run_input={"usernames": ["n8finds"]}
)
```

### Output Schema (relevant fields)
```json
{
  "username": "n8finds",
  "followersCount": 12400,
  "postsCount": 341,
  "latestPosts": [
    {
      "id": "...",
      "likesCount": 843,
      "commentsCount": 31,
      "timestamp": "2026-11-15T14:22:00.000Z",
      "caption": "...",
      "url": "..."
    }
  ]
}
```

### Permitted Use
Public profile data only. Subject to Instagram ToS — use for market research and business intelligence. Do not scrape private accounts or personal data.

### Integration Recommendation
**Primary data source** for live creator data. Implement stub in v0.1; activate with real API token for n8finds pilot.

---

## Competitive Landscape Notes

Existing tools (Sprout Social, Iconosquare, Keyhole) report aggregate analytics. None offer:
- Per-post outlier scoring relative to the creator's own history
- Creative feature extraction tied to performance data
- Evidence-backed hypothesis generation
- Open-source, self-hosted operation

This is Outlier's differentiation.
