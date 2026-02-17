import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from .models import RankSnapshot

DEFAULT_DB_PATH = Path.home() / ".local" / "share" / "valo_rank" / "rank_history.db"


class Database:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS rank_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                tag TEXT NOT NULL,
                region TEXT NOT NULL,
                tier_id INTEGER NOT NULL,
                tier_name TEXT NOT NULL,
                ranking_in_tier INTEGER NOT NULL,
                mmr_change INTEGER NOT NULL,
                elo INTEGER NOT NULL,
                match_id TEXT,
                map_name TEXT,
                recorded_at TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(name, tag, region, match_id)
            )
        """)
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_player_time
            ON rank_snapshots (name, tag, region, recorded_at)
        """)
        self.conn.commit()

    def upsert_snapshot(self, snapshot: RankSnapshot) -> bool:
        """スナップショットを挿入。新規ならTrue、重複ならFalse。"""
        try:
            self.conn.execute(
                """
                INSERT INTO rank_snapshots
                    (name, tag, region, tier_id, tier_name, ranking_in_tier,
                     mmr_change, elo, match_id, map_name, recorded_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    snapshot.name.lower(),
                    snapshot.tag.lower(),
                    snapshot.region,
                    snapshot.tier_id,
                    snapshot.tier_name,
                    snapshot.ranking_in_tier,
                    snapshot.mmr_change,
                    snapshot.elo,
                    snapshot.match_id,
                    snapshot.map_name,
                    snapshot.recorded_at.isoformat(),
                ),
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_history(
        self, name: str, tag: str, region: str, limit: int = 50
    ) -> list[RankSnapshot]:
        """プレイヤーのランク履歴を取得（新しい順）。"""
        rows = self.conn.execute(
            """
            SELECT * FROM rank_snapshots
            WHERE name = ? AND tag = ? AND region = ?
            ORDER BY recorded_at DESC
            LIMIT ?
        """,
            (name.lower(), tag.lower(), region, limit),
        ).fetchall()
        return [_row_to_snapshot(row) for row in rows]

    def list_players(self) -> list[dict]:
        """追跡中の全プレイヤーと最新ランクを取得。"""
        rows = self.conn.execute("""
            SELECT name, tag, region, tier_name, ranking_in_tier, elo,
                   MAX(recorded_at) as last_seen,
                   COUNT(*) as total_records
            FROM rank_snapshots
            GROUP BY name, tag, region
            ORDER BY last_seen DESC
        """).fetchall()
        return [dict(row) for row in rows]

    def close(self):
        self.conn.close()


def _row_to_snapshot(row: sqlite3.Row) -> RankSnapshot:
    return RankSnapshot(
        name=row["name"],
        tag=row["tag"],
        region=row["region"],
        tier_id=row["tier_id"],
        tier_name=row["tier_name"],
        ranking_in_tier=row["ranking_in_tier"],
        mmr_change=row["mmr_change"],
        elo=row["elo"],
        match_id=row["match_id"],
        map_name=row["map_name"],
        recorded_at=datetime.fromisoformat(row["recorded_at"]),
    )
