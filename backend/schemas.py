"""
Dataclass schemas for all Outlier entities.
All fields are optional-friendly to handle real-world missing data gracefully.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Creator:
    username: str
    platform: str = "instagram"
    follower_count: int = 0
    niche: str = ""
    is_synthetic: bool = True
    id: Optional[str] = None
    created_at: str = field(default_factory=_now)

    def __post_init__(self) -> None:
        if self.id is None:
            self.id = f"{self.platform}:{self.username}"


@dataclass
class Post:
    creator_id: str
    platform: str = "instagram"
    media_type: str = "image"
    posted_at: str = field(default_factory=_now)
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
    views: int = 0
    reach: int = 0
    caption: str = ""
    hashtags: list[str] = field(default_factory=list)
    url: str = ""
    platform_post_id: str = ""
    is_synthetic: bool = True
    id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.id is None:
            ts = self.posted_at.replace(":", "").replace("-", "").replace("T", "").replace("+", "")[:14]
            self.id = f"{self.creator_id}:{ts}:{self.platform_post_id or 'x'}"

    def engagement_rate(self, follower_count: int) -> float:
        """Primary engagement rate: (likes+comments+shares+saves) / followers * 100."""
        total = self.likes + self.comments + self.shares + self.saves
        return total / max(follower_count, 1) * 100

    def hashtags_json(self) -> str:
        return json.dumps(self.hashtags)


@dataclass
class OutlierScore:
    post_id: str
    creator_id: str
    score: float
    method: str = "mad_zscore"
    baseline_median: float = 0.0
    baseline_mad: float = 0.0
    baseline_n: int = 0
    confidence: str = "low"
    computed_at: str = field(default_factory=_now)
    id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.id is None:
            self.id = f"score:{self.post_id}"


@dataclass
class CreativeFeatures:
    post_id: str
    source: str = "manual"           # manual | video_md_import | rea_video_automated
    hook_type: str = ""              # question | statement | shock | curiosity | none
    hook_text: str = ""
    hook_duration_seconds: Optional[float] = None
    composition: str = ""            # centered | rule-of-thirds | flat-lay | closeup | other
    avg_shot_duration_sec: Optional[float] = None
    cut_count: Optional[int] = None
    editing_pace: str = ""           # slow | medium | fast
    audio_type: str = ""             # music | voiceover | ambient | none
    has_trending_audio: bool = False
    caption_style: str = ""          # story | list | question | emoji-led | minimal
    hashtag_count: int = 0
    cta_in_caption: bool = False
    arc: str = ""                    # problem-solution | before-after | how-to | vlog | review
    product_placement: str = ""      # none | organic | explicit
    cta_type: str = ""               # swipe-up | link-in-bio | comment | follow | none
    cta_position: str = ""           # early | mid | end
    emotional_appeal: str = ""       # aspirational | humorous | educational | relatable | urgent
    raw_video_md: str = ""
    annotated_at: str = field(default_factory=_now)
    id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.id is None:
            self.id = f"cf:{self.post_id}"


@dataclass
class SourceEvidence:
    post_id: str
    source_type: str = "synthetic"   # apify | synthetic | manual | video_md
    raw_data: dict = field(default_factory=dict)
    collected_at: str = field(default_factory=_now)
    confidence: float = 1.0
    id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.id is None:
            ts = self.collected_at.replace(":", "").replace("-", "")[:15]
            self.id = f"ev:{self.post_id}:{ts}"

    def raw_data_json(self) -> str:
        return json.dumps(self.raw_data)
