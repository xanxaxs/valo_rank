from rich.console import Console
from rich.table import Table
from rich.text import Text

from .models import PlayerSummary, RankSnapshot

console = Console()

TIER_COLORS = {
    "Iron": "white",
    "Bronze": "orange3",
    "Silver": "grey78",
    "Gold": "gold1",
    "Platinum": "cyan",
    "Diamond": "medium_purple1",
    "Ascendant": "green",
    "Immortal": "red",
    "Radiant": "yellow",
}


def _tier_color(tier_name: str) -> str:
    for prefix, color in TIER_COLORS.items():
        if tier_name.startswith(prefix):
            return color
    return "white"


def _rr_change_text(change: int) -> Text:
    if change > 0:
        return Text(f"+{change}", style="green")
    elif change < 0:
        return Text(str(change), style="red")
    return Text("0", style="dim")


def show_profile(summary: PlayerSummary):
    """現在のランクプロフィールを表示。"""
    console.print()
    console.print(
        f"  [bold]{summary.name}[/bold]#{summary.tag}  ({summary.region.upper()})"
    )
    console.print()

    color = _tier_color(summary.current_tier_name)
    console.print(
        f"  Rank:    [{color} bold]{summary.current_tier_name}[/{color} bold]"
    )
    rr_change = _rr_change_text(summary.last_change)
    console.print("  RR:      ", end="")
    console.print(f"{summary.current_rr}/100  (", end="")
    console.print(rr_change, end="")
    console.print(" last game)")
    console.print(f"  ELO:     {summary.elo}")

    if summary.peak_tier_name:
        peak_color = _tier_color(summary.peak_tier_name)
        console.print(
            f"  Peak:    [{peak_color}]{summary.peak_tier_name}[/{peak_color}]  ({summary.peak_season})"
        )
    console.print()


def show_history_table(snapshots: list[RankSnapshot]):
    """ランク履歴をテーブルで表示。"""
    if not snapshots:
        console.print("[dim]ランク履歴がありません。[/dim]")
        return

    table = Table(title="Rank History", show_lines=False)
    table.add_column("Date", style="dim", width=16)
    table.add_column("Rank", width=14)
    table.add_column("RR", justify="right", width=6)
    table.add_column("Change", justify="right", width=8)
    table.add_column("ELO", justify="right", width=6)
    table.add_column("Map", width=10)

    for s in snapshots:
        color = _tier_color(s.tier_name)
        table.add_row(
            s.recorded_at.strftime("%Y-%m-%d %H:%M"),
            Text(s.tier_name, style=color),
            str(s.ranking_in_tier),
            _rr_change_text(s.mmr_change),
            str(s.elo),
            s.map_name or "-",
        )
    console.print(table)


def show_elo_chart(snapshots: list[RankSnapshot], width: int = 60):
    """ASCIIチャートでELO推移を表示。"""
    if len(snapshots) < 2:
        console.print("[dim]チャートには2つ以上のデータポイントが必要です。[/dim]")
        return

    # 古い順に並べる（左→右）
    points = list(reversed(snapshots))
    elos = [s.elo for s in points]
    min_elo = min(elos)
    max_elo = max(elos)
    elo_range = max_elo - min_elo or 1

    height = 15
    chart_width = min(width, len(points))

    if len(points) > chart_width:
        step = len(points) / chart_width
        sampled = [points[int(i * step)] for i in range(chart_width)]
    else:
        sampled = points

    console.print(
        f"\n  ELO Progression ({sampled[0].recorded_at.strftime('%m/%d')} - {sampled[-1].recorded_at.strftime('%m/%d')})"
    )
    console.print(f"  Range: {min_elo} - {max_elo}\n")

    for row in range(height, -1, -1):
        threshold = min_elo + (elo_range * row / height)
        label = f"{int(threshold):>5} |" if row % 3 == 0 else "      |"
        line = label
        for s in sampled:
            if s.elo >= threshold:
                line += "#"
            else:
                line += " "
        console.print(f"  {line}")

    console.print(f"  {'':>6}+{'─' * len(sampled)}")


def show_player_list(players: list[dict]):
    """追跡中プレイヤー一覧を表示。"""
    if not players:
        console.print("[dim]追跡中のプレイヤーがいません。'track' で追加してください。[/dim]")
        return

    table = Table(title="Tracked Players")
    table.add_column("Player", width=25)
    table.add_column("Region", width=8)
    table.add_column("Current Rank", width=14)
    table.add_column("RR", justify="right", width=6)
    table.add_column("Records", justify="right", width=8)
    table.add_column("Last Seen", width=16)

    for p in players:
        color = _tier_color(p["tier_name"])
        table.add_row(
            f"{p['name']}#{p['tag']}",
            p["region"].upper(),
            Text(p["tier_name"], style=color),
            str(p["ranking_in_tier"]),
            str(p["total_records"]),
            p["last_seen"][:16],
        )
    console.print(table)


def show_track_result(new_count: int, duplicate_count: int, name: str, tag: str):
    """track操作の結果を表示。"""
    if new_count > 0:
        console.print(
            f"[green]{new_count}件の新しいレコードを保存しました[/green] ({name}#{tag})"
        )
    if duplicate_count > 0:
        console.print(
            f"[dim]{duplicate_count}件の既存レコードをスキップしました[/dim]"
        )
    if new_count == 0 and duplicate_count == 0:
        console.print(
            f"[yellow]{name}#{tag} のマッチデータがありません。[/yellow]"
        )
