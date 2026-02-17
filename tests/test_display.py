from datetime import datetime
from io import StringIO

from rich.console import Console

from valo_rank.display import show_history_table, show_player_list, show_profile, show_track_result
from valo_rank.models import PlayerSummary, RankSnapshot


def _capture_output(func, *args, **kwargs) -> str:
    """Richの出力をキャプチャ。"""
    import valo_rank.display as display_module

    buf = StringIO()
    original_console = display_module.console
    display_module.console = Console(file=buf, no_color=True, width=120)
    try:
        func(*args, **kwargs)
    finally:
        display_module.console = original_console
    return buf.getvalue()


def test_show_profile():
    summary = PlayerSummary(
        name="TestPlayer",
        tag="1234",
        region="ap",
        current_tier_id=12,
        current_tier_name="Gold 1",
        current_rr=50,
        elo=950,
        peak_tier_name="Platinum 1",
        peak_season="e8a3",
        last_change=15,
    )
    output = _capture_output(show_profile, summary)
    assert "TestPlayer" in output
    assert "Gold 1" in output
    assert "50/100" in output


def test_show_history_table():
    snapshots = [
        RankSnapshot(
            name="player",
            tag="1234",
            region="ap",
            tier_id=12,
            tier_name="Gold 1",
            ranking_in_tier=50,
            mmr_change=15,
            elo=950,
            match_id="m1",
            map_name="Ascent",
            recorded_at=datetime(2026, 2, 17, 12, 0),
        ),
    ]
    output = _capture_output(show_history_table, snapshots)
    assert "Gold 1" in output
    assert "Ascent" in output


def test_show_history_table_empty():
    output = _capture_output(show_history_table, [])
    assert "ランク履歴がありません" in output


def test_show_player_list():
    players = [
        {
            "name": "player1",
            "tag": "abc",
            "region": "ap",
            "tier_name": "Gold 1",
            "ranking_in_tier": 50,
            "elo": 950,
            "last_seen": "2026-02-17T12:00:00",
            "total_records": 5,
        },
    ]
    output = _capture_output(show_player_list, players)
    assert "player1#abc" in output
    assert "Gold 1" in output


def test_show_player_list_empty():
    output = _capture_output(show_player_list, [])
    assert "追跡中のプレイヤーがいません" in output


def test_show_track_result_new():
    output = _capture_output(show_track_result, 5, 2, "Player", "1234")
    assert "5件の新しいレコード" in output
    assert "2件の既存レコード" in output


def test_show_track_result_no_data():
    output = _capture_output(show_track_result, 0, 0, "Player", "1234")
    assert "マッチデータがありません" in output
