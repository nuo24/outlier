"""
Tests for the outlier scoring algorithm.
Covers normal operation and all defined edge cases.
"""
import pytest

from backend.intelligence.outlier_score import (
    _confidence,
    _mad,
    compute_engagement_rate,
    score_all_posts,
    score_creators,
    score_post,
)
from backend.schemas import Post


def _make_post(
    creator_id: str = "test:creator",
    likes: int = 100,
    comments: int = 10,
    shares: int = 5,
    saves: int = 15,
    idx: int = 0,
) -> Post:
    return Post(
        id=f"{creator_id}:post{idx}",
        creator_id=creator_id,
        posted_at=f"2026-11-{idx+1:02d}T10:00:00+00:00",
        likes=likes,
        comments=comments,
        shares=shares,
        saves=saves,
        is_synthetic=True,
    )


# ── compute_engagement_rate ───────────────────────────────────────────────────

class TestEngagementRate:
    def test_normal(self):
        post = _make_post(likes=100, comments=10, shares=5, saves=15)
        rate = compute_engagement_rate(post, follower_count=10000)
        assert rate == pytest.approx(1.3)  # 130/10000 * 100

    def test_zero_followers_uses_floor(self):
        # total = likes(100) + comments(10) + shares(5) + saves(15) = 130
        post = _make_post(likes=100)
        rate = compute_engagement_rate(post, follower_count=0)
        assert rate == pytest.approx(130.0 * 100)

    def test_all_zero_engagement(self):
        post = _make_post(likes=0, comments=0, shares=0, saves=0)
        rate = compute_engagement_rate(post, follower_count=1000)
        assert rate == 0.0

    def test_views_not_included(self):
        p1 = Post(
            id="x:1", creator_id="x", likes=100, comments=0, shares=0, saves=0,
            views=99999, is_synthetic=True,
        )
        p2 = Post(
            id="x:2", creator_id="x", likes=100, comments=0, shares=0, saves=0,
            views=0, is_synthetic=True,
        )
        assert compute_engagement_rate(p1, 1000) == compute_engagement_rate(p2, 1000)


# ── _mad ─────────────────────────────────────────────────────────────────────

class TestMAD:
    def test_basic(self):
        values = [1.0, 2.0, 3.0, 4.0, 5.0]
        med = 3.0
        assert _mad(values, med) == pytest.approx(1.0)

    def test_all_same(self):
        values = [2.0, 2.0, 2.0]
        assert _mad(values, 2.0) == 0.0

    def test_empty(self):
        assert _mad([], 0.0) == 0.0

    def test_single(self):
        assert _mad([5.0], 5.0) == 0.0


# ── _confidence ───────────────────────────────────────────────────────────────

class TestConfidence:
    def test_low(self):
        assert _confidence(0) == "low"
        assert _confidence(4) == "low"

    def test_medium(self):
        assert _confidence(5) == "medium"
        assert _confidence(19) == "medium"

    def test_high(self):
        assert _confidence(20) == "high"
        assert _confidence(100) == "high"


# ── score_post ────────────────────────────────────────────────────────────────

class TestScorePost:
    def _baseline_posts(self, n: int = 10, followers: int = 10000) -> list[Post]:
        return [_make_post(likes=100, comments=10, shares=5, saves=15, idx=i) for i in range(n)]

    def test_average_post_scores_near_zero(self):
        posts = self._baseline_posts(10)
        s = score_post(posts[0], posts, follower_count=10000)
        assert abs(s.score) < 1.0

    def test_outlier_scores_high(self):
        baseline = self._baseline_posts(10)
        outlier = _make_post(likes=2000, comments=200, shares=100, saves=300, idx=99)
        all_posts = baseline + [outlier]
        s = score_post(outlier, all_posts, follower_count=10000)
        assert s.score > 3.0

    def test_underperformer_scores_negative(self):
        baseline = self._baseline_posts(10)
        dud = _make_post(likes=0, comments=0, shares=0, saves=0, idx=99)
        all_posts = baseline + [dud]
        s = score_post(dud, all_posts, follower_count=10000)
        assert s.score < 0

    def test_no_history_returns_zero_score(self):
        post = _make_post()
        s = score_post(post, [], follower_count=10000)
        assert s.score == 0.0
        assert s.confidence == "low"
        assert s.baseline_n == 0

    def test_single_post_zero_mad_uses_floor(self):
        post = _make_post(likes=100, idx=0)
        s = score_post(post, [post], follower_count=10000)
        assert s.score == 0.0
        assert s.confidence == "low"

    def test_all_identical_engagement_zero_mad(self):
        posts = [_make_post(likes=100, comments=10, shares=5, saves=15, idx=i) for i in range(5)]
        s = score_post(posts[0], posts, follower_count=10000)
        assert s.score == 0.0

    def test_zero_followers_handled(self):
        posts = self._baseline_posts(10)
        s = score_post(posts[0], posts, follower_count=0)
        assert isinstance(s.score, float)

    def test_confidence_low_below_5(self):
        posts = [_make_post(idx=i) for i in range(4)]
        s = score_post(posts[0], posts, follower_count=10000)
        assert s.confidence == "low"

    def test_confidence_medium_5_to_19(self):
        posts = [_make_post(idx=i) for i in range(10)]
        s = score_post(posts[0], posts, follower_count=10000)
        assert s.confidence == "medium"

    def test_confidence_high_20_plus(self):
        posts = [_make_post(idx=i) for i in range(25)]
        s = score_post(posts[0], posts, follower_count=10000)
        assert s.confidence == "high"

    def test_missing_fields_default_to_zero(self):
        post = Post(id="x:1", creator_id="x", is_synthetic=True)
        s = score_post(post, [post], follower_count=1000)
        assert s.score == 0.0

    def test_score_stored_fields(self):
        posts = self._baseline_posts(10)
        outlier = _make_post(likes=5000, idx=99)
        s = score_post(outlier, posts + [outlier], follower_count=10000)
        assert s.post_id == outlier.id
        assert s.creator_id == outlier.creator_id
        assert s.baseline_n == 11
        assert s.baseline_median > 0
        assert s.method == "mad_zscore"


# ── score_all_posts ───────────────────────────────────────────────────────────

class TestScoreAllPosts:
    def test_returns_one_score_per_post(self):
        posts = [_make_post(idx=i) for i in range(8)]
        scores = score_all_posts(posts, follower_count=10000)
        assert len(scores) == 8

    def test_outlier_has_highest_score(self):
        baseline = [_make_post(likes=100, idx=i) for i in range(8)]
        outlier = _make_post(likes=5000, idx=99)
        scores = score_all_posts(baseline + [outlier], follower_count=10000)
        best = max(scores, key=lambda s: s.score)
        assert best.post_id == outlier.id


# ── score_creators ────────────────────────────────────────────────────────────

class TestScoreCreators:
    def test_scores_multiple_creators(self):
        posts_a = [_make_post(creator_id="instagram:alpha", idx=i) for i in range(5)]
        posts_b = [_make_post(creator_id="instagram:beta", idx=i) for i in range(5)]
        scores = score_creators(
            {"instagram:alpha": posts_a, "instagram:beta": posts_b},
            {"instagram:alpha": 10000, "instagram:beta": 5000},
        )
        assert len(scores) == 10

    def test_sorted_descending(self):
        posts_a = [_make_post(creator_id="instagram:alpha", likes=100, idx=i) for i in range(5)]
        posts_b = [_make_post(creator_id="instagram:beta", likes=100, idx=i) for i in range(5)]
        # inject outlier for alpha
        posts_a.append(_make_post(creator_id="instagram:alpha", likes=9000, idx=99))
        scores = score_creators(
            {"instagram:alpha": posts_a, "instagram:beta": posts_b},
            {"instagram:alpha": 10000, "instagram:beta": 5000},
        )
        for i in range(len(scores) - 1):
            assert scores[i].score >= scores[i + 1].score

    def test_empty_creator_list(self):
        scores = score_creators({}, {})
        assert scores == []

    def test_creator_with_no_posts(self):
        scores = score_creators({"instagram:nobody": []}, {"instagram:nobody": 1000})
        assert scores == []


# ── Fixture-level integration smoke test ─────────────────────────────────────

class TestFixtureIntegration:
    def test_synthetic_fixture_outliers_score_above_3(self):
        """
        The engineered outlier posts in the fixture should produce high scores.
        Uses the fixture data directly (no DB) to verify algorithm correctness.
        """
        import json
        from pathlib import Path

        fixture = json.loads(
            (Path(__file__).parent.parent / "data" / "fixtures" / "synthetic_posts.json").read_text()
        )
        assert fixture["_meta"]["is_synthetic"]

        creator_map = {c["id"]: c for c in fixture["creators"]}
        posts_by_creator: dict[str, list[Post]] = {}

        for p_raw in fixture["posts"]:
            cid = p_raw["creator_id"]
            post = Post(
                id=p_raw["id"],
                creator_id=cid,
                platform_post_id=p_raw["platform_post_id"],
                posted_at=p_raw["posted_at"],
                likes=p_raw["likes"],
                comments=p_raw["comments"],
                shares=p_raw["shares"],
                saves=p_raw["saves"],
                views=p_raw["views"],
                reach=p_raw["reach"],
                caption=p_raw["caption"],
                is_synthetic=True,
            )
            posts_by_creator.setdefault(cid, []).append(post)

        follower_counts = {c["id"]: c["follower_count"] for c in fixture["creators"]}
        scores = score_creators(posts_by_creator, follower_counts)

        # The engineered outlier posts should have score > 3.0
        engineered_outlier_ids = {
            p["id"] for p in fixture["posts"] if "_note" in p and "OUTLIER" in p["_note"]
        }
        outlier_scores = {s.post_id: s.score for s in scores if s.post_id in engineered_outlier_ids}

        for pid, score in outlier_scores.items():
            assert score > 3.0, f"Expected outlier {pid} to score > 3.0, got {score:.2f}"

        # All scored posts should have valid confidence values
        for s in scores:
            assert s.confidence in ("low", "medium", "high")
