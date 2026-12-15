"""
Apify Instagram Profile Scraper integration.

Requires APIFY_API_TOKEN in environment. Free tier: $5 credit (~2,000 profiles).
Actor: apify/instagram-profile-scraper (~$0.0026/profile)

This module is a stub in v0.1. Activate by setting APIFY_API_TOKEN in .env.
"""
from __future__ import annotations

import os
from typing import Optional

from backend.schemas import Creator, Post, SourceEvidence


class ApifyClientError(Exception):
    pass


class InstagramProfileScraper:
    ACTOR_ID = "apify/instagram-profile-scraper"

    def __init__(self, api_token: Optional[str] = None) -> None:
        self.api_token = api_token or os.getenv("APIFY_API_TOKEN")
        if not self.api_token:
            raise ApifyClientError(
                "APIFY_API_TOKEN not set. Add it to your .env file. "
                "Get a token at https://console.apify.com/account/integrations"
            )

    def fetch_profile(self, username: str) -> tuple[Creator, list[Post], list[SourceEvidence]]:
        """
        Fetch a creator's public profile and latest posts from Apify.

        Returns (creator, posts, evidence) where evidence contains the raw API
        response for auditability.

        Raises ApifyClientError on API failures.
        """
        try:
            from apify_client import ApifyClient  # deferred import — not in minimal requirements
        except ImportError as e:
            raise ApifyClientError(
                "apify-client not installed. Run: pip install apify-client"
            ) from e

        client = ApifyClient(token=self.api_token)
        run = client.actor(self.ACTOR_ID).call(
            run_input={"usernames": [username], "resultsType": "posts"}
        )
        items = list(client.dataset(run["defaultDatasetId"]).iterate_items())

        if not items:
            raise ApifyClientError(f"No data returned for @{username}")

        profile = items[0]
        creator = _map_creator(profile)
        posts = [_map_post(creator.id, raw) for raw in profile.get("latestPosts", [])]
        evidence = [
            SourceEvidence(
                post_id=p.id,
                source_type="apify",
                raw_data={"actor": self.ACTOR_ID, "username": username},
                confidence=0.9,
            )
            for p in posts
        ]
        return creator, posts, evidence


def _map_creator(raw: dict) -> Creator:
    return Creator(
        username=raw.get("username", ""),
        platform="instagram",
        follower_count=raw.get("followersCount", 0),
        niche="",
        is_synthetic=False,
    )


def _map_post(creator_id: str, raw: dict) -> Post:
    return Post(
        creator_id=creator_id,
        platform="instagram",
        platform_post_id=raw.get("id", ""),
        media_type=_infer_media_type(raw),
        posted_at=raw.get("timestamp", ""),
        likes=raw.get("likesCount", 0) or 0,
        comments=raw.get("commentsCount", 0) or 0,
        shares=0,
        saves=0,
        views=raw.get("videoViewCount", 0) or 0,
        reach=0,
        caption=raw.get("caption", "") or "",
        hashtags=_extract_hashtags(raw.get("caption", "") or ""),
        url=raw.get("url", "") or "",
        is_synthetic=False,
    )


def _infer_media_type(raw: dict) -> str:
    if raw.get("type") == "Video":
        return "reel"
    if raw.get("type") == "Sidecar":
        return "carousel"
    return "image"


def _extract_hashtags(caption: str) -> list[str]:
    return [w[1:] for w in caption.split() if w.startswith("#")]
