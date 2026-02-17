from unittest.mock import MagicMock, patch

import pytest

from valo_rank.api import APIError, HenrikAPI, _validate_region


def test_validate_region_valid():
    _validate_region("ap")
    _validate_region("na")
    _validate_region("eu")


def test_validate_region_invalid():
    with pytest.raises(ValueError, match="Invalid region"):
        _validate_region("invalid")


@patch.dict("os.environ", {"HENRIK_API_KEY": "test-key"})
def test_get_current_mmr():
    api = HenrikAPI("test-key")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": 200,
        "data": {
            "name": "Player",
            "tag": "1234",
            "current_data": {
                "currenttier": 12,
                "currenttier_patched": "Gold 1",
                "ranking_in_tier": 50,
                "elo": 950,
                "mmr_change_to_last_game": 15,
            },
            "highest_rank": {
                "patched_tier": "Platinum 1",
                "season": "e8a3",
            },
        },
    }

    with patch.object(api.session, "get", return_value=mock_response):
        summary = api.get_current_mmr("ap", "Player", "1234")

    assert summary.name == "Player"
    assert summary.tag == "1234"
    assert summary.current_tier_name == "Gold 1"
    assert summary.current_rr == 50
    assert summary.elo == 950
    assert summary.peak_tier_name == "Platinum 1"


@patch.dict("os.environ", {"HENRIK_API_KEY": "test-key"})
def test_get_mmr_history():
    api = HenrikAPI("test-key")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": 200,
        "data": [
            {
                "currenttier": 12,
                "currenttier_patched": "Gold 1",
                "ranking_in_tier": 50,
                "mmr_change_to_last_game": 15,
                "elo": 950,
                "match_id": "match-001",
                "map": {"name": "Ascent"},
                "date_raw": 1739800000,
            },
            {
                "currenttier": 12,
                "currenttier_patched": "Gold 1",
                "ranking_in_tier": 35,
                "mmr_change_to_last_game": -10,
                "elo": 935,
                "match_id": "match-002",
                "map": {"name": "Bind"},
                "date_raw": 1739796000,
            },
        ],
    }

    with patch.object(api.session, "get", return_value=mock_response):
        snapshots = api.get_mmr_history("ap", "Player", "1234")

    assert len(snapshots) == 2
    assert snapshots[0].match_id == "match-001"
    assert snapshots[0].map_name == "Ascent"
    assert snapshots[1].mmr_change == -10


@patch.dict("os.environ", {"HENRIK_API_KEY": "test-key"})
def test_api_error_404():
    api = HenrikAPI("test-key")

    mock_response = MagicMock()
    mock_response.status_code = 404

    with patch.object(api.session, "get", return_value=mock_response):
        with pytest.raises(APIError) as exc_info:
            api.get_current_mmr("ap", "NoPlayer", "0000")
    assert exc_info.value.status_code == 404


@patch.dict("os.environ", {"HENRIK_API_KEY": "test-key"})
def test_api_error_429():
    api = HenrikAPI("test-key")

    mock_response = MagicMock()
    mock_response.status_code = 429

    with patch.object(api.session, "get", return_value=mock_response):
        with pytest.raises(APIError) as exc_info:
            api.get_current_mmr("ap", "Player", "1234")
    assert exc_info.value.status_code == 429


def test_missing_api_key():
    with patch.dict("os.environ", {}, clear=True):
        with pytest.raises(ValueError, match="APIキー"):
            HenrikAPI(None)
