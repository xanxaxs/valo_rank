from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from valo_rank.db import Database
from valo_rank.models import RankSnapshot


def _make_snapshot(**overrides) -> RankSnapshot:
    defaults = dict(
        name="testplayer",
        tag="1234",
        region="ap",
        tier_id=12,
        tier_name="Gold 1",
        ranking_in_tier=50,
        mmr_change=15,
        elo=950,
        match_id="match-001",
        map_name="Ascent",
        recorded_at=datetime(2026, 2, 17, 12, 0, 0),
    )
    defaults.update(overrides)
    return RankSnapshot(**defaults)


def test_upsert_and_get_history():
    with TemporaryDirectory() as tmpdir:
        db = Database(Path(tmpdir) / "test.db")

        snap1 = _make_snapshot(match_id="match-001", recorded_at=datetime(2026, 2, 17, 10, 0))
        snap2 = _make_snapshot(match_id="match-002", recorded_at=datetime(2026, 2, 17, 11, 0), elo=970, ranking_in_tier=70, mmr_change=20)

        assert db.upsert_snapshot(snap1) is True
        assert db.upsert_snapshot(snap2) is True

        history = db.get_history("testplayer", "1234", "ap")
        assert len(history) == 2
        # 新しい順
        assert history[0].match_id == "match-002"
        assert history[1].match_id == "match-001"

        db.close()


def test_upsert_duplicate():
    with TemporaryDirectory() as tmpdir:
        db = Database(Path(tmpdir) / "test.db")

        snap = _make_snapshot()
        assert db.upsert_snapshot(snap) is True
        assert db.upsert_snapshot(snap) is False  # 重複

        history = db.get_history("testplayer", "1234", "ap")
        assert len(history) == 1

        db.close()


def test_list_players():
    with TemporaryDirectory() as tmpdir:
        db = Database(Path(tmpdir) / "test.db")

        snap1 = _make_snapshot(name="player1", tag="aaa", match_id="m1")
        snap2 = _make_snapshot(name="player2", tag="bbb", match_id="m2", tier_name="Diamond 1", elo=1500)

        db.upsert_snapshot(snap1)
        db.upsert_snapshot(snap2)

        players = db.list_players()
        assert len(players) == 2
        names = {p["name"] for p in players}
        assert names == {"player1", "player2"}

        db.close()


def test_case_insensitive_lookup():
    with TemporaryDirectory() as tmpdir:
        db = Database(Path(tmpdir) / "test.db")

        snap = _make_snapshot(name="TestPlayer", tag="TAG1")
        db.upsert_snapshot(snap)

        # 小文字でクエリ
        history = db.get_history("testplayer", "tag1", "ap")
        assert len(history) == 1

        db.close()


def test_history_limit():
    with TemporaryDirectory() as tmpdir:
        db = Database(Path(tmpdir) / "test.db")

        for i in range(10):
            snap = _make_snapshot(
                match_id=f"match-{i:03d}",
                recorded_at=datetime(2026, 2, 17, i, 0),
            )
            db.upsert_snapshot(snap)

        history = db.get_history("testplayer", "1234", "ap", limit=5)
        assert len(history) == 5

        db.close()
