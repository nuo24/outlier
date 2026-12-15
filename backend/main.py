"""
Outlier CLI entry point.

Usage:
  python -m backend.main ingest --fixture
  python -m backend.main radar --top 10
  python -m backend.main radar --creator n8finds_test --top 5
  python -m backend.main show-post <post_id>
  python -m backend.main import-video --post-id <id> --video-md path/to/VIDEO.md
  python -m backend.main export --output report.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from backend import database as db
from backend.intelligence.outlier_score import score_creators
from backend.schemas import Creator, CreativeFeatures, Post, SourceEvidence

FIXTURE_PATH = Path(__file__).parent.parent / "data" / "fixtures" / "synthetic_posts.json"
DEFAULT_DB = os.getenv("DATABASE_PATH", "outlier.db")


# ── Ingest ────────────────────────────────────────────────────────────────────

def cmd_ingest(args: argparse.Namespace) -> None:
    conn = db.init_db(DEFAULT_DB)

    if args.fixture:
        _ingest_fixture(conn)
    elif args.apify:
        _ingest_apify(conn, args.apify)
    else:
        print("Error: specify --fixture or --apify <username>", file=sys.stderr)
        sys.exit(1)

    _run_scoring(conn)
    print("Done.")


def _ingest_fixture(conn) -> None:
    data = json.loads(FIXTURE_PATH.read_text())
    assert data["_meta"]["is_synthetic"], "Fixture must be synthetic"

    creator_map: dict[str, Creator] = {}
    for c_raw in data["creators"]:
        creator = Creator(
            id=c_raw["id"],
            username=c_raw["username"],
            platform=c_raw["platform"],
            follower_count=c_raw["follower_count"],
            niche=c_raw["niche"],
            is_synthetic=c_raw["is_synthetic"],
        )
        db.upsert_creator(conn, creator)
        creator_map[creator.id] = creator

    posts_loaded = 0
    for p_raw in data["posts"]:
        post = Post(
            id=p_raw["id"],
            creator_id=p_raw["creator_id"],
            platform_post_id=p_raw["platform_post_id"],
            platform=p_raw["platform"],
            media_type=p_raw["media_type"],
            posted_at=p_raw["posted_at"],
            likes=p_raw["likes"],
            comments=p_raw["comments"],
            shares=p_raw["shares"],
            saves=p_raw["saves"],
            views=p_raw["views"],
            reach=p_raw["reach"],
            caption=p_raw["caption"],
            hashtags=p_raw["hashtags"],
            url=p_raw["url"],
            is_synthetic=p_raw["is_synthetic"],
        )
        db.upsert_post(conn, post)
        ev = SourceEvidence(post_id=post.id, source_type="synthetic")
        db.insert_evidence(conn, ev)
        posts_loaded += 1

    print(f"Loaded {len(creator_map)} creators and {posts_loaded} posts from fixture.")


def _ingest_apify(conn, username: str) -> None:
    from backend.integrations.apify_client import InstagramProfileScraper
    scraper = InstagramProfileScraper()
    creator, posts, evidence = scraper.fetch_profile(username)
    db.upsert_creator(conn, creator)
    for post in posts:
        db.upsert_post(conn, post)
    for ev in evidence:
        db.insert_evidence(conn, ev)
    print(f"Loaded @{username}: {len(posts)} posts from Apify.")


def _run_scoring(conn) -> None:
    creators = db.list_creators(conn)
    posts_by_creator: dict[str, list[Post]] = {}
    follower_counts: dict[str, int] = {}

    for c_row in creators:
        cid = c_row["id"]
        follower_counts[cid] = c_row["follower_count"]
        raw_posts = db.get_posts_for_creator(conn, cid)
        posts_by_creator[cid] = [
            Post(
                id=r["id"],
                creator_id=r["creator_id"],
                platform_post_id=r["platform_post_id"],
                platform=r["platform"],
                media_type=r["media_type"],
                posted_at=r["posted_at"],
                likes=r["likes"],
                comments=r["comments"],
                shares=r["shares"],
                saves=r["saves"],
                views=r["views"],
                reach=r["reach"],
                caption=r["caption"],
                hashtags=json.loads(r["hashtags"]),
                url=r["url"],
                is_synthetic=bool(r["is_synthetic"]),
            )
            for r in raw_posts
        ]

    scores = score_creators(posts_by_creator, follower_counts)
    for s in scores:
        db.upsert_score(conn, s)
    print(f"Scored {len(scores)} posts.")


# ── Radar ─────────────────────────────────────────────────────────────────────

def cmd_radar(args: argparse.Namespace) -> None:
    conn = db.init_db(DEFAULT_DB)
    creator_id: str | None = None

    if args.creator:
        creators = db.list_creators(conn)
        match = next((c for c in creators if c["username"] == args.creator), None)
        if not match:
            print(f"Creator '{args.creator}' not found.", file=sys.stderr)
            sys.exit(1)
        creator_id = match["id"]

    rows = db.get_top_outliers(
        conn,
        limit=args.top,
        creator_id=creator_id,
        min_score=args.min_score,
    )

    if not rows:
        print("No results. Run: python -m backend.main ingest --fixture")
        return

    _print_radar_table(rows)


def _print_radar_table(rows: list[dict]) -> None:
    sep = "─" * 110
    print(f"\n{'OUTLIER RADAR':^110}")
    print(sep)
    print(f"{'#':<4} {'Score':>7} {'Conf':<8} {'Creator':<20} {'Type':<10} {'Date':<12} {'Eng':<8} {'Caption'}")
    print(sep)

    for i, r in enumerate(rows, 1):
        total_eng = r["likes"] + r["comments"] + r["shares"] + r["saves"]
        er = total_eng / max(r["follower_count"], 1) * 100
        date = r["posted_at"][:10]
        caption = (r["caption"] or "")[:55]
        if len(r["caption"] or "") > 55:
            caption += "…"

        conf_badge = {"high": "HIGH ✓", "medium": "MED", "low": "LOW ⚠"}.get(
            r["confidence"], r["confidence"]
        )
        print(
            f"{i:<4} {r['score']:>7.2f}  {conf_badge:<8} {r['username']:<20} "
            f"{r['media_type']:<10} {date:<12} {er:<7.2f}% {caption}"
        )

    print(sep)
    print(f"  Showing {len(rows)} posts. Score = MAD z-score vs creator baseline.")
    print(f"  ⚠ = low confidence (<5 baseline posts). Scores are correlational, not causal.\n")


# ── Show Post ─────────────────────────────────────────────────────────────────

def cmd_show_post(args: argparse.Namespace) -> None:
    conn = db.init_db(DEFAULT_DB)
    post = db.get_post(conn, args.post_id)
    if not post:
        print(f"Post '{args.post_id}' not found.", file=sys.stderr)
        sys.exit(1)

    creator = db.get_creator(conn, post["creator_id"])
    score = db.get_score_for_post(conn, args.post_id)
    cf = db.get_creative_features(conn, args.post_id)

    sep = "─" * 70
    print(f"\n{sep}")
    print(f"  POST DETAIL")
    print(sep)
    print(f"  ID:          {post['id']}")
    print(f"  Creator:     @{creator['username']} ({creator['follower_count']:,} followers)")
    print(f"  Niche:       {creator['niche']}")
    print(f"  Platform:    {post['platform']} / {post['media_type']}")
    print(f"  Posted:      {post['posted_at'][:10]}")
    print(f"  URL:         {post['url']}")
    print(f"\n  ENGAGEMENT")
    print(f"  Likes:       {post['likes']:,}")
    print(f"  Comments:    {post['comments']:,}")
    print(f"  Shares:      {post['shares']:,}")
    print(f"  Saves:       {post['saves']:,}")
    print(f"  Views:       {post['views']:,}")
    total = post["likes"] + post["comments"] + post["shares"] + post["saves"]
    er = total / max(creator["follower_count"], 1) * 100
    print(f"  Eng Rate:    {er:.3f}%")

    if score:
        print(f"\n  OUTLIER SCORE")
        print(f"  Score:       {score['score']:.4f}")
        print(f"  Confidence:  {score['confidence']}")
        print(f"  Baseline:    {score['baseline_median']:.4f}% (n={score['baseline_n']})")
        print(f"  Method:      {score['method']}")

    if cf:
        print(f"\n  CREATIVE FEATURES  (source: {cf['source']})")
        for field in [
            "hook_type", "hook_text", "composition", "editing_pace",
            "audio_type", "caption_style", "arc", "product_placement",
            "cta_type", "emotional_appeal",
        ]:
            val = cf.get(field, "")
            if val:
                print(f"  {field:<22} {val}")
    else:
        print(f"\n  No creative features. Import with: python -m backend.main import-video --post-id {args.post_id} --video-md VIDEO.md")

    print(f"\n  CAPTION")
    print(f"  {post['caption']}")
    print(sep + "\n")


# ── Import Video ──────────────────────────────────────────────────────────────

def cmd_import_video(args: argparse.Namespace) -> None:
    """
    Import a REA Video VIDEO.md file and attach creative features to a post.
    Parses known VIDEO.md fields; unparsed content is stored in raw_video_md.
    """
    conn = db.init_db(DEFAULT_DB)
    post = db.get_post(conn, args.post_id)
    if not post:
        print(f"Post '{args.post_id}' not found.", file=sys.stderr)
        sys.exit(1)

    video_md_path = Path(args.video_md)
    if not video_md_path.exists():
        print(f"File not found: {args.video_md}", file=sys.stderr)
        sys.exit(1)

    raw_md = video_md_path.read_text()
    cf = _parse_video_md(args.post_id, raw_md)
    db.upsert_creative_features(conn, cf)
    print(f"Imported creative features for post {args.post_id} from {args.video_md}")


def _parse_video_md(post_id: str, raw_md: str) -> CreativeFeatures:
    """
    Best-effort parser for VIDEO.md output from REA Video.
    Looks for key: value pairs and known section headers.
    Stores the full raw text for reference.
    """
    lines = raw_md.splitlines()
    kv: dict[str, str] = {}
    for line in lines:
        if ":" in line and not line.startswith("#"):
            key, _, val = line.partition(":")
            kv[key.strip().lower().replace(" ", "_")] = val.strip()

    return CreativeFeatures(
        post_id=post_id,
        source="video_md_import",
        hook_type=kv.get("hook_type", ""),
        hook_text=kv.get("hook_text", kv.get("hook", "")),
        hook_duration_seconds=_safe_float(kv.get("hook_duration_seconds")),
        composition=kv.get("composition", kv.get("visual_composition", "")),
        avg_shot_duration_sec=_safe_float(kv.get("avg_shot_duration_sec", kv.get("avg_shot_duration", ""))),
        cut_count=_safe_int(kv.get("cut_count", kv.get("cuts", ""))),
        editing_pace=kv.get("editing_pace", kv.get("pace", "")),
        audio_type=kv.get("audio_type", kv.get("audio", "")),
        has_trending_audio=kv.get("has_trending_audio", "").lower() in ("true", "yes", "1"),
        caption_style=kv.get("caption_style", ""),
        hashtag_count=_safe_int(kv.get("hashtag_count", "")),
        cta_in_caption=kv.get("cta_in_caption", "").lower() in ("true", "yes", "1"),
        arc=kv.get("arc", kv.get("storytelling_arc", "")),
        product_placement=kv.get("product_placement", ""),
        cta_type=kv.get("cta_type", kv.get("cta", "")),
        cta_position=kv.get("cta_position", ""),
        emotional_appeal=kv.get("emotional_appeal", ""),
        raw_video_md=raw_md,
    )


def _safe_float(s: str | None) -> float | None:
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _safe_int(s: str | None) -> int | None:
    if not s:
        return None
    try:
        return int(s)
    except ValueError:
        return None


# ── Export ────────────────────────────────────────────────────────────────────

def cmd_export(args: argparse.Namespace) -> None:
    conn = db.init_db(DEFAULT_DB)
    rows = db.get_top_outliers(conn, limit=1000)
    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "outliers": [dict(r) for r in rows],
    }
    out_path = Path(args.output)
    out_path.write_text(json.dumps(output, indent=2))
    print(f"Exported {len(rows)} outlier records to {args.output}")


# ── CLI ───────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="outlier",
        description="Outlier — content intelligence engine",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ingest
    ingest = sub.add_parser("ingest", help="Load data into the database")
    ingest.add_argument("--fixture", action="store_true", help="Load synthetic fixture data")
    ingest.add_argument("--apify", metavar="USERNAME", help="Fetch live data from Apify")

    # radar
    radar = sub.add_parser("radar", help="Show top outlier posts")
    radar.add_argument("--top", type=int, default=10, metavar="N")
    radar.add_argument("--creator", metavar="USERNAME")
    radar.add_argument("--min-score", type=float, metavar="SCORE")

    # show-post
    show = sub.add_parser("show-post", help="Show full detail for a post")
    show.add_argument("post_id")

    # import-video
    imp = sub.add_parser("import-video", help="Import a VIDEO.md file for a post")
    imp.add_argument("--post-id", required=True)
    imp.add_argument("--video-md", required=True, metavar="PATH")

    # export
    exp = sub.add_parser("export", help="Export outlier report as JSON")
    exp.add_argument("--output", default="outlier_report.json", metavar="PATH")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    dispatch = {
        "ingest": cmd_ingest,
        "radar": cmd_radar,
        "show-post": cmd_show_post,
        "import-video": cmd_import_video,
        "export": cmd_export,
    }
    dispatch[args.command](args)


if __name__ == "__main__":
    main()
