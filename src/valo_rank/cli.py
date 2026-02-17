from pathlib import Path

import click

from .api import APIError, HenrikAPI
from .db import Database
from .display import (
    console,
    show_elo_chart,
    show_history_table,
    show_player_list,
    show_profile,
    show_track_result,
)


def parse_riot_id(riot_id: str) -> tuple[str, str]:
    """'Name#Tag' を (name, tag) にパース。"""
    if "#" not in riot_id:
        raise click.BadParameter(
            f"無効なRiot ID '{riot_id}'。形式: Name#Tag"
        )
    name, tag = riot_id.rsplit("#", 1)
    if not name or not tag:
        raise click.BadParameter(
            f"無効なRiot ID '{riot_id}'。名前とタグの両方が必要です。"
        )
    return name.strip(), tag.strip()


@click.group()
@click.option(
    "--api-key", envvar="HENRIK_API_KEY", help="Henrik APIキー (または HENRIK_API_KEY 環境変数)"
)
@click.option("--db-path", type=click.Path(), default=None, help="カスタムDBパス")
@click.pass_context
def cli(ctx, api_key, db_path):
    """Valorant Rank Tracker - コンペティティブのランク推移を追跡"""
    ctx.ensure_object(dict)
    ctx.obj["api_key"] = api_key
    ctx.obj["db_path"] = Path(db_path) if db_path else None


@cli.command()
@click.argument("riot_id")
@click.option("--region", "-r", default="ap", help="リージョン: ap, br, eu, kr, latam, na")
@click.pass_context
def track(ctx, riot_id, region):
    """プレイヤーのランクデータを取得しDBに保存。

    RIOT_ID は Name#Tag 形式 (例: Player#1234)
    """
    name, tag = parse_riot_id(riot_id)
    try:
        api = HenrikAPI(ctx.obj["api_key"])
        db = Database(ctx.obj["db_path"])

        snapshots = api.get_mmr_history(region, name, tag)
        new_count = 0
        dup_count = 0
        for snapshot in snapshots:
            if db.upsert_snapshot(snapshot):
                new_count += 1
            else:
                dup_count += 1

        show_track_result(new_count, dup_count, name, tag)

        summary = api.get_current_mmr(region, name, tag)
        show_profile(summary)

        db.close()
    except (APIError, ValueError) as e:
        console.print(f"[red]Error:[/red] {e}")
        raise SystemExit(1)


@cli.command()
@click.argument("riot_id")
@click.option("--region", "-r", default="ap", help="リージョン: ap, br, eu, kr, latam, na")
@click.option("--limit", "-n", default=50, help="表示するレコード数")
@click.option("--chart", is_flag=True, help="ELO推移チャートを表示")
@click.pass_context
def history(ctx, riot_id, region, limit, chart):
    """ローカルDBからランク推移履歴を表示。

    RIOT_ID は Name#Tag 形式 (例: Player#1234)
    """
    name, tag = parse_riot_id(riot_id)
    try:
        db = Database(ctx.obj["db_path"])
        snapshots = db.get_history(name, tag, region, limit)

        if chart:
            show_elo_chart(snapshots)
        else:
            show_history_table(snapshots)

        db.close()
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise SystemExit(1)


@cli.command()
@click.argument("riot_id")
@click.option("--region", "-r", default="ap", help="リージョン: ap, br, eu, kr, latam, na")
@click.pass_context
def profile(ctx, riot_id, region):
    """プレイヤーの現在のランク情報をAPIから取得して表示。

    RIOT_ID は Name#Tag 形式 (例: Player#1234)
    """
    name, tag = parse_riot_id(riot_id)
    try:
        api = HenrikAPI(ctx.obj["api_key"])
        summary = api.get_current_mmr(region, name, tag)
        show_profile(summary)
    except (APIError, ValueError) as e:
        console.print(f"[red]Error:[/red] {e}")
        raise SystemExit(1)


@cli.command(name="list")
@click.pass_context
def list_players(ctx):
    """追跡中の全プレイヤーと最新ランクを一覧表示。"""
    try:
        db = Database(ctx.obj["db_path"])
        players = db.list_players()
        show_player_list(players)
        db.close()
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise SystemExit(1)
