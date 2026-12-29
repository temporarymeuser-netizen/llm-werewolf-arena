"""Plain text charts for terminals, CI and screen readers."""

from .judge import DIMENSIONS
from .public import SIDES


def bar(value):
    if value is None:
        return "[                    ]    n/a"
    width = round(value * 20)
    return f"[{'#' * width:<20}] {value:6.1%}"


def faction_chart(summary):
    lines = [
        "SEAT WINS  /  final faction (humans excluded)",
        f"Games: {summary['completed_games']} complete, {summary['draws']} draws, {summary['incomplete_games']} incomplete",
    ]
    for side in SIDES:
        row = summary["by_final_side"].get(side)
        if row:
            lines.append(f"{side:<12} {bar(row['win_rate'])}  {row['wins']}/{row['seats']} seats")
    return "\n".join(lines)


def agreement_chart(result):
    mode = "SYNTHETIC CONTROL" if result["synthetic"] else "LIVE JUDGES"
    lines = [mode + "  /  exact score agreement", "1 = original order, 2 = reversed order"]
    if not result["complete"]:
        lines.append("Incomplete audit. Pending runs have no scores.")
    for pair, rows in result["comparisons"].items():
        lines.append(f"\n{pair:<14} {'Agreement':<30}   n   delta   |diff|  missing L/R")
        for name in DIMENSIONS:
            r = rows[name]
            delta = f"{r['mean_delta']:+.2f}" if r["n"] else "n/a"
            gap = f"{r['mean_absolute_delta']:.2f}" if r["n"] else "n/a"
            lines.append(
                f"{name:<14} {bar(r['exact_agreement'])} {r['n']:3} {delta:>7} {gap:>8}  {r['missing_left']}/{r['missing_right']}"
            )
    return "\n".join(lines)
