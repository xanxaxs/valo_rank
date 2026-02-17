from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class RankSnapshot:
    """試合ごとのランク記録（DB保存単位）"""

    name: str
    tag: str
    region: str
    tier_id: int
    tier_name: str
    ranking_in_tier: int  # RR (0-100)
    mmr_change: int
    elo: int
    match_id: Optional[str]
    map_name: Optional[str]
    recorded_at: datetime


@dataclass
class PlayerSummary:
    """現在ランク概要（表示用）"""

    name: str
    tag: str
    region: str
    current_tier_id: int
    current_tier_name: str
    current_rr: int
    elo: int
    peak_tier_name: Optional[str]
    peak_season: Optional[str]
    last_change: int
