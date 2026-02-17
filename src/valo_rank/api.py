import os
from datetime import datetime
from typing import Optional

import requests
from dotenv import load_dotenv

from .models import PlayerSummary, RankSnapshot

BASE_URL = "https://api.henrikdev.xyz"
VALID_REGIONS = {"ap", "br", "eu", "kr", "latam", "na"}


class APIError(Exception):
    """Henrik APIがエラーを返した場合に発生。"""

    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(f"API error {status_code}: {message}")


def _validate_region(region: str) -> None:
    if region not in VALID_REGIONS:
        raise ValueError(
            f"Invalid region '{region}'. Must be one of: {', '.join(sorted(VALID_REGIONS))}"
        )


class HenrikAPI:
    def __init__(self, api_key: Optional[str] = None):
        load_dotenv()
        self.api_key = api_key or os.getenv("HENRIK_API_KEY")
        if not self.api_key:
            raise ValueError(
                "APIキーが見つかりません。.envにHENRIK_API_KEYを設定するか、--api-keyを指定してください。"
            )
        self.session = requests.Session()
        self.session.headers["Authorization"] = self.api_key

    def _get(self, path: str) -> dict:
        """GETリクエストを送信し、JSONレスポンスを返す。"""
        url = f"{BASE_URL}{path}"
        resp = self.session.get(url, timeout=15)
        if resp.status_code == 429:
            raise APIError(429, "レートリミットに達しました。少し待ってから再試行してください。")
        if resp.status_code == 404:
            raise APIError(404, "プレイヤーが見つかりません。名前、タグ、リージョンを確認してください。")
        if resp.status_code != 200:
            raise APIError(resp.status_code, resp.text[:200])
        data = resp.json()
        if data.get("status") != 200:
            raise APIError(
                data.get("status", 0), str(data.get("errors", "Unknown"))
            )
        return data["data"]

    def get_current_mmr(self, region: str, name: str, tag: str) -> PlayerSummary:
        """現在のランク情報を取得。"""
        _validate_region(region)
        data = self._get(f"/valorant/v2/mmr/{region}/{name}/{tag}")
        current = data.get("current_data", {})
        highest = data.get("highest_rank", {})
        return PlayerSummary(
            name=data.get("name", name),
            tag=data.get("tag", tag),
            region=region,
            current_tier_id=current.get("currenttier", 0),
            current_tier_name=current.get("currenttier_patched", "Unranked"),
            current_rr=current.get("ranking_in_tier", 0),
            elo=current.get("elo", 0),
            peak_tier_name=highest.get("patched_tier"),
            peak_season=highest.get("season"),
            last_change=current.get("mmr_change_to_last_game", 0),
        )

    def get_mmr_history(
        self, region: str, name: str, tag: str
    ) -> list[RankSnapshot]:
        """最近の試合のMMR履歴を取得。"""
        _validate_region(region)
        entries = self._get(f"/valorant/v1/mmr-history/{region}/{name}/{tag}")
        snapshots = []
        for entry in entries:
            snapshots.append(
                RankSnapshot(
                    name=name,
                    tag=tag,
                    region=region,
                    tier_id=entry.get("currenttier", 0),
                    tier_name=entry.get("currenttier_patched", "Unranked"),
                    ranking_in_tier=entry.get("ranking_in_tier", 0),
                    mmr_change=entry.get("mmr_change_to_last_game", 0),
                    elo=entry.get("elo", 0),
                    match_id=entry.get("match_id"),
                    map_name=entry.get("map", {}).get("name") if isinstance(entry.get("map"), dict) else entry.get("map"),
                    recorded_at=datetime.fromtimestamp(entry["date_raw"]),
                )
            )
        return snapshots
