"""
Outlier scoring algorithm.

Scores each post against its creator's historical engagement baseline using the
MAD (Median Absolute Deviation) z-score method. MAD is chosen over standard
deviation because it is robust to outliers in the baseline itself — a few
viral posts won't inflate the spread and suppress everything else.

Score interpretation:
  score > 3.0  → strong outlier
  score > 1.5  → moderate outlier
  score < 0    → underperformer
"""
from __future__ import annotations

from statistics import median
from typing import Optional

from backend.schemas import OutlierScore, Post

# Consistency constant: makes MAD comparable to std dev for normal distributions
_MAD_CONSISTENCY = 1.4826

# Minimum MAD floor to prevent division by zero
_MAD_FLOOR = 0.001

# Confidence thresholds
_MEDIUM_THRESHOLD = 5
_HIGH_THRESHOLD = 20


def compute_engagement_rate(post: Post, follower_count: int) -> float:
    """(likes + comments + shares + saves) / max(followers, 1) * 100"""
    total = post.likes + post.comments + post.shares + post.saves
    return total / max(follower_count, 1) * 100


def _confidence(n: int) -> str:
    if n >= _HIGH_THRESHOLD:
        return "high"
    if n >= _MEDIUM_THRESHOLD:
        return "medium"
    return "low"


def _mad(values: list[float], med: float) -> float:
    if not values:
        return 0.0
    return median(abs(v - med) for v in values)


def score_post(
    post: Post,
    all_creator_posts: list[Post],
    follower_count: int,
) -> OutlierScore:
    """
    Compute the outlier score for a single post relative to that creator's history.

    `all_creator_posts` should include the post being scored; it is used as the
    full baseline. Posts with no engagement data (all zeros) are still included —
    they represent real low-performing data points.
    """
    rates = [compute_engagement_rate(p, follower_count) for p in all_creator_posts]
    n = len(rates)
    post_rate = compute_engagement_rate(post, follower_count)

    if n == 0:
        return OutlierScore(
            post_id=post.id,
            creator_id=post.creator_id,
            score=0.0,
            baseline_median=0.0,
            baseline_mad=0.0,
            baseline_n=0,
            confidence="low",
        )

    med = median(rates)
    mad = _mad(rates, med)
    effective_mad = max(mad * _MAD_CONSISTENCY, _MAD_FLOOR)
    score = (post_rate - med) / effective_mad

    return OutlierScore(
        post_id=post.id,
        creator_id=post.creator_id,
        score=round(score, 4),
        baseline_median=round(med, 6),
        baseline_mad=round(mad, 6),
        baseline_n=n,
        confidence=_confidence(n),
    )


def score_all_posts(
    posts: list[Post],
    follower_count: int,
) -> list[OutlierScore]:
    """Score every post for a creator using the full post list as baseline."""
    return [score_post(p, posts, follower_count) for p in posts]


def score_creators(
    posts_by_creator: dict[str, list[Post]],
    follower_counts: dict[str, int],
) -> list[OutlierScore]:
    """
    Score all posts across multiple creators.

    Args:
        posts_by_creator: mapping of creator_id → list of their posts
        follower_counts:  mapping of creator_id → follower count

    Returns flat list of OutlierScore sorted by score descending.
    """
    all_scores: list[OutlierScore] = []
    for creator_id, posts in posts_by_creator.items():
        followers = follower_counts.get(creator_id, 0)
        all_scores.extend(score_all_posts(posts, followers))
    all_scores.sort(key=lambda s: s.score, reverse=True)
    return all_scores
