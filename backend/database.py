"""
SQLite persistence layer. All SQL lives here — no SQL in other modules.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Optional

from backend.schemas import Creator, CreativeFeatures, OutlierScore, Post, SourceEvidence

DEFAULT_DB_PATH = "outlier.db"


def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = _connect(db_path)
    _create_tables(conn)
    return conn


def _create_tables(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS creators (
            id              TEXT PRIMARY KEY,
            username        TEXT UNIQUE NOT NULL,
            platform        TEXT NOT NULL DEFAULT 'instagram',
            follower_count  INTEGER NOT NULL DEFAULT 0,
            niche           TEXT NOT NULL DEFAULT '',
            is_synthetic    INTEGER NOT NULL DEFAULT 1,
            created_at      TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS posts (
            id                TEXT PRIMARY KEY,
            creator_id        TEXT NOT NULL REFERENCES creators(id),
            platform_post_id  TEXT NOT NULL DEFAULT '',
            platform          TEXT NOT NULL DEFAULT 'instagram',
            media_type        TEXT NOT NULL DEFAULT 'image',
            posted_at         TEXT NOT NULL,
            likes             INTEGER NOT NULL DEFAULT 0,
            comments          INTEGER NOT NULL DEFAULT 0,
            shares            INTEGER NOT NULL DEFAULT 0,
            saves             INTEGER NOT NULL DEFAULT 0,
            views             INTEGER NOT NULL DEFAULT 0,
            reach             INTEGER NOT NULL DEFAULT 0,
            caption           TEXT NOT NULL DEFAULT '',
            hashtags          TEXT NOT NULL DEFAULT '[]',
            url               TEXT NOT NULL DEFAULT '',
            is_synthetic      INTEGER NOT NULL DEFAULT 1
        );

        CREATE INDEX IF NOT EXISTS idx_posts_creator_id ON posts(creator_id);
        CREATE INDEX IF NOT EXISTS idx_posts_posted_at  ON posts(posted_at);

        CREATE TABLE IF NOT EXISTS outlier_scores (
            id               TEXT PRIMARY KEY,
            post_id          TEXT NOT NULL REFERENCES posts(id),
            creator_id       TEXT NOT NULL REFERENCES creators(id),
            score            REAL NOT NULL,
            method           TEXT NOT NULL DEFAULT 'mad_zscore',
            baseline_median  REAL NOT NULL DEFAULT 0.0,
            baseline_mad     REAL NOT NULL DEFAULT 0.0,
            baseline_n       INTEGER NOT NULL DEFAULT 0,
            confidence       TEXT NOT NULL DEFAULT 'low',
            computed_at      TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_scores_creator_id ON outlier_scores(creator_id);
        CREATE INDEX IF NOT EXISTS idx_scores_score      ON outlier_scores(score DESC);

        CREATE TABLE IF NOT EXISTS creative_features (
            id                      TEXT PRIMARY KEY,
            post_id                 TEXT NOT NULL REFERENCES posts(id),
            source                  TEXT NOT NULL DEFAULT 'manual',
            hook_type               TEXT NOT NULL DEFAULT '',
            hook_text               TEXT NOT NULL DEFAULT '',
            hook_duration_seconds   REAL,
            composition             TEXT NOT NULL DEFAULT '',
            avg_shot_duration_sec   REAL,
            cut_count               INTEGER,
            editing_pace            TEXT NOT NULL DEFAULT '',
            audio_type              TEXT NOT NULL DEFAULT '',
            has_trending_audio      INTEGER NOT NULL DEFAULT 0,
            caption_style           TEXT NOT NULL DEFAULT '',
            hashtag_count           INTEGER NOT NULL DEFAULT 0,
            cta_in_caption          INTEGER NOT NULL DEFAULT 0,
            arc                     TEXT NOT NULL DEFAULT '',
            product_placement       TEXT NOT NULL DEFAULT '',
            cta_type                TEXT NOT NULL DEFAULT '',
            cta_position            TEXT NOT NULL DEFAULT '',
            emotional_appeal        TEXT NOT NULL DEFAULT '',
            raw_video_md            TEXT NOT NULL DEFAULT '',
            annotated_at            TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS source_evidence (
            id            TEXT PRIMARY KEY,
            post_id       TEXT NOT NULL REFERENCES posts(id),
            source_type   TEXT NOT NULL DEFAULT 'synthetic',
            raw_data      TEXT NOT NULL DEFAULT '{}',
            collected_at  TEXT NOT NULL,
            confidence    REAL NOT NULL DEFAULT 1.0
        );
    """)
    conn.commit()


# ── Creators ──────────────────────────────────────────────────────────────────

def upsert_creator(conn: sqlite3.Connection, c: Creator) -> None:
    conn.execute("""
        INSERT INTO creators (id, username, platform, follower_count, niche, is_synthetic, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            follower_count = excluded.follower_count,
            niche          = excluded.niche
    """, (c.id, c.username, c.platform, c.follower_count, c.niche, int(c.is_synthetic), c.created_at))
    conn.commit()


def get_creator(conn: sqlite3.Connection, creator_id: str) -> Optional[dict]:
    row = conn.execute("SELECT * FROM creators WHERE id = ?", (creator_id,)).fetchone()
    return dict(row) if row else None


def list_creators(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT * FROM creators ORDER BY username").fetchall()
    return [dict(r) for r in rows]


# ── Posts ─────────────────────────────────────────────────────────────────────

def upsert_post(conn: sqlite3.Connection, p: Post) -> None:
    conn.execute("""
        INSERT INTO posts (id, creator_id, platform_post_id, platform, media_type,
                           posted_at, likes, comments, shares, saves, views, reach,
                           caption, hashtags, url, is_synthetic)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            likes    = excluded.likes,
            comments = excluded.comments,
            shares   = excluded.shares,
            saves    = excluded.saves,
            views    = excluded.views,
            reach    = excluded.reach
    """, (
        p.id, p.creator_id, p.platform_post_id, p.platform, p.media_type,
        p.posted_at, p.likes, p.comments, p.shares, p.saves, p.views, p.reach,
        p.caption, p.hashtags_json(), p.url, int(p.is_synthetic),
    ))
    conn.commit()


def get_post(conn: sqlite3.Connection, post_id: str) -> Optional[dict]:
    row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    return dict(row) if row else None


def get_posts_for_creator(conn: sqlite3.Connection, creator_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM posts WHERE creator_id = ? ORDER BY posted_at",
        (creator_id,),
    ).fetchall()
    return [dict(r) for r in rows]


# ── Outlier Scores ────────────────────────────────────────────────────────────

def upsert_score(conn: sqlite3.Connection, s: OutlierScore) -> None:
    conn.execute("""
        INSERT INTO outlier_scores (id, post_id, creator_id, score, method,
                                    baseline_median, baseline_mad, baseline_n,
                                    confidence, computed_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            score           = excluded.score,
            baseline_median = excluded.baseline_median,
            baseline_mad    = excluded.baseline_mad,
            baseline_n      = excluded.baseline_n,
            confidence      = excluded.confidence,
            computed_at     = excluded.computed_at
    """, (
        s.id, s.post_id, s.creator_id, s.score, s.method,
        s.baseline_median, s.baseline_mad, s.baseline_n,
        s.confidence, s.computed_at,
    ))
    conn.commit()


def get_top_outliers(
    conn: sqlite3.Connection,
    limit: int = 10,
    creator_id: Optional[str] = None,
    min_score: Optional[float] = None,
) -> list[dict]:
    q = """
        SELECT
            os.score, os.confidence, os.baseline_median, os.baseline_n,
            p.id AS post_id, p.creator_id, p.media_type, p.posted_at,
            p.likes, p.comments, p.shares, p.saves, p.caption, p.url,
            c.username, c.follower_count, c.niche
        FROM outlier_scores os
        JOIN posts    p ON p.id = os.post_id
        JOIN creators c ON c.id = os.creator_id
        WHERE 1=1
    """
    params: list = []
    if creator_id:
        q += " AND os.creator_id = ?"
        params.append(creator_id)
    if min_score is not None:
        q += " AND os.score >= ?"
        params.append(min_score)
    q += " ORDER BY os.score DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(q, params).fetchall()
    return [dict(r) for r in rows]


def get_score_for_post(conn: sqlite3.Connection, post_id: str) -> Optional[dict]:
    row = conn.execute(
        "SELECT * FROM outlier_scores WHERE post_id = ?", (post_id,)
    ).fetchone()
    return dict(row) if row else None


# ── Creative Features ─────────────────────────────────────────────────────────

def upsert_creative_features(conn: sqlite3.Connection, cf: CreativeFeatures) -> None:
    conn.execute("""
        INSERT INTO creative_features (
            id, post_id, source, hook_type, hook_text, hook_duration_seconds,
            composition, avg_shot_duration_sec, cut_count, editing_pace,
            audio_type, has_trending_audio, caption_style, hashtag_count,
            cta_in_caption, arc, product_placement, cta_type, cta_position,
            emotional_appeal, raw_video_md, annotated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            source              = excluded.source,
            hook_type           = excluded.hook_type,
            hook_text           = excluded.hook_text,
            raw_video_md        = excluded.raw_video_md,
            annotated_at        = excluded.annotated_at
    """, (
        cf.id, cf.post_id, cf.source, cf.hook_type, cf.hook_text,
        cf.hook_duration_seconds, cf.composition, cf.avg_shot_duration_sec,
        cf.cut_count, cf.editing_pace, cf.audio_type, int(cf.has_trending_audio),
        cf.caption_style, cf.hashtag_count, int(cf.cta_in_caption), cf.arc,
        cf.product_placement, cf.cta_type, cf.cta_position, cf.emotional_appeal,
        cf.raw_video_md, cf.annotated_at,
    ))
    conn.commit()


def get_creative_features(conn: sqlite3.Connection, post_id: str) -> Optional[dict]:
    row = conn.execute(
        "SELECT * FROM creative_features WHERE post_id = ?", (post_id,)
    ).fetchone()
    return dict(row) if row else None


# ── Source Evidence ───────────────────────────────────────────────────────────

def insert_evidence(conn: sqlite3.Connection, ev: SourceEvidence) -> None:
    conn.execute("""
        INSERT OR IGNORE INTO source_evidence (id, post_id, source_type, raw_data, collected_at, confidence)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (ev.id, ev.post_id, ev.source_type, ev.raw_data_json(), ev.collected_at, ev.confidence))
    conn.commit()
