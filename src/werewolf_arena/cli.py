import argparse
import json
import secrets
import sys
from pathlib import Path
from uuid import uuid4

from .config import client_for, cycle, load
from .engine.game import Game, Incomplete
from .engine.visibility import visible
from .evaluation.audit import audit
from .evaluation.charts import agreement_chart, faction_chart
from .evaluation.cost import estimate
from .evaluation.judge import evaluate
from .evaluation.metrics import leaderboard
from .evaluation.paired import pair_summary
from .evaluation.public import public_summary
from .evaluation.report import report_for, save
from .evaluation.study import study, study_chart
from .players.agent import LLMAgentPlayer
from .players.human import DemoPlayer, HumanPlayer
from .roles.registry import preset


def args_for(argv):
    p = argparse.ArgumentParser(prog="werewolf-arena")
    p.add_argument("--mode", choices=["arena", "mixed"], default="arena")
    p.add_argument("--config", type=Path)
    p.add_argument("--model", action="append", help="Repeat provider:model for a rotating lineup")
    p.add_argument("--judge-model")
    p.add_argument("--players", type=int, choices=range(6, 19))
    size = p.add_mutually_exclusive_group()
    size.add_argument("--games", type=int, default=1)
    size.add_argument("--pairs", type=int, help="Two arena games per deal, swapping strategies")
    p.add_argument(
        "--estimate-cost", type=Path, metavar="RUN_DIR", help="Read existing reports locally"
    )
    p.add_argument("--prices", type=Path, help="Local TOML rates in USD per million tokens")
    p.add_argument("--seed", type=int)
    p.add_argument("--max-days", type=int, default=30)
    p.add_argument("--out", type=Path, default=Path("reports"))
    p.add_argument(
        "--offline", action="store_true", help="Use only deterministic scripts, no network"
    )
    p.add_argument("--chart", type=Path, metavar="RUN_DIR", help="Plot aggregate seat wins locally")
    p.add_argument(
        "--repeatability",
        type=Path,
        metavar="RUN_DIR",
        help="Repeat each judge/order twice per game",
    )
    p.add_argument(
        "--max-judge-attempts",
        type=int,
        help="Required live study request ceiling including retries",
    )
    p.add_argument(
        "--audit-judges", type=Path, metavar="GAME", help="Compare two judges in both seat orders"
    )
    p.add_argument(
        "--judges", nargs=2, metavar=("A", "B"), help="Two provider:model IDs for a live audit"
    )
    p.add_argument("--rejudge", type=Path, help="Evaluate an existing completed report separately")
    p.add_argument("--quiet", action="store_true")
    p.add_argument(
        "--public-summary",
        type=Path,
        metavar="RUN_DIR",
        help="Print aggregate JSON for one existing run without contacting providers",
    )
    args = p.parse_args(argv)
    if (
        sum(
            bool(x)
            for x in (
                args.chart,
                args.audit_judges,
                args.repeatability,
                args.rejudge,
                args.public_summary,
                args.estimate_cost,
                args.pairs is not None,
            )
        )
        > 1
    ):
        p.error("Select one experiment or report operation")
    if args.max_judge_attempts is not None and (not args.repeatability or args.offline):
        p.error("--max-judge-attempts only applies to live --repeatability")
    if args.judges and (not (args.audit_judges or args.repeatability) or args.offline):
        p.error("--judges is only for live audits and repeatability studies")
    if args.audit_judges or args.repeatability:
        if args.mode != "arena" or args.model or args.judge_model or args.games != 1:
            p.error("Use --offline or --judges A B without gameplay options")
        if not args.offline and (
            not args.judges or len({s.removeprefix("openai:") for s in args.judges}) != 2
        ):
            p.error("Choose --offline or specify two distinct --judges A B")
    if bool(args.prices) != bool(args.estimate_cost):
        p.error("Use --estimate-cost RUN_DIR with --prices FILE")
    if args.pairs is not None:
        if args.pairs < 1 or args.mode != "arena":
            p.error("--pairs requires a positive count and arena play")
        args.games = 2 * args.pairs
    if args.public_summary and (args.rejudge or args.config or args.model or args.judge_model):
        p.error("Use --public-summary on its own")
    if min(args.games, args.max_days) < 1 or (args.offline and args.rejudge):
        p.error("Positive games/days required. Rejudging requires a model.")
    return args


def observer(args):
    def show(e):
        if args.mode == "mixed":
            if not visible(e, 1):
                return
        elif args.quiet:
            return
        if e["kind"] == "vote_truth":
            return
        body = {k: v for k, v in e.items() if k not in ("id", "readers", "kind", "day")}
        label = "public" if e["readers"] == "public" else "private"
        print(
            f"Day {e['day']} | {label} | {e['kind']} {json.dumps(body, ensure_ascii=False)}",
            flush=True,
        )

    return show


def judge_spec(args, cfg, models):
    explicit = args.judge_model or cfg.get("judge")
    if explicit:
        return explicit
    used = {m.removeprefix("openai:") for m in models}
    for m in ["gpt-5.4", "gpt-5.4-mini", "gpt-5-mini"]:
        if m not in used:
            return "openai:" + m
    raise ValueError("Specify --judge-model explicitly")


def play(args, cfg, seed, index):
    deck = cfg.get("deck", preset(args.players or 6))
    n = len(deck)
    if not isinstance(deck, list) or (args.players and args.players != n):
        raise ValueError("Deck must match seat count")
    models = cycle(
        args.model or cfg.get("models", ["openai:gpt-5.4-mini"]),
        n,
        index // 2 if args.pairs else index,
    )
    names = cfg.get("strategies", ["default"])
    if args.pairs and args.offline:
        names = ["first", "last"]
    strategies = cycle(names, n, index)
    if args.pairs and (len(names) != 2 or names[0] == names[1]):
        raise ValueError("Paired play needs two distinct strategy names")
    prompts = {"default": ""} | cfg.get("prompts", {})
    players = []
    for i, m in enumerate(models):
        if i == 0 and args.mode == "mixed":
            models[i] = "human"
            players.append(HumanPlayer())
        elif args.offline:
            models[i] = "offline"
            players.append(DemoPlayer(reverse=bool(args.pairs) and strategies[i] == "last"))
        else:
            if strategies[i] not in prompts:
                raise ValueError("Unknown strategy")
            players.append(LLMAgentPlayer(client_for(m, cfg), prompts[strategies[i]]))
    spec = judge_spec(args, cfg, models) if not args.offline else None
    judge = client_for(spec, cfg) if spec else None
    game = Game(deck, players, rules=cfg.get("rules"), observer=observer(args), seed=seed)
    error = None
    try:
        game.play(args.max_days)
    except Incomplete as exc:
        error = str(exc)
    report = report_for(game, seed, models, strategies)
    report["mode"] = args.mode
    if args.pairs:
        report["pair"] = {"id": index // 2 + 1, "leg": index % 2 + 1, "assignment": strategies}
    report["judge"]["provider_model"] = spec
    if report["status"] == "complete":
        report["strategies"] = {key: prompts[key] for key in strategies if key in prompts}
    if error and args.mode == "mixed":
        error = "Game interrupted. Check player access and configuration."
    if error:
        report["error"] = error
    return report, judge, spec


def run(args):
    if args.repeatability:
        path = args.out / uuid4().hex / "study.json"
        result = study(args.repeatability, args.judges, load(args.config), args.max_judge_attempts)
        save(path, result)
        print(study_chart(result))
        print(f"Private study: {path}")
        return 0 if result["complete"] else 3
    if args.chart:
        print(faction_chart(public_summary(args.chart)))
        return 0
    if args.audit_judges:
        source = json.loads(args.audit_judges.read_text(encoding="utf-8"))
        result = audit(source, args.judges, load(args.config))
        path = args.out / uuid4().hex / "audit.json"
        save(path, result)
        print(agreement_chart(result))
        print(f"Private audit: {path}")
        return 0 if result["complete"] else 3
    if args.estimate_cost:
        print(json.dumps(estimate(args.estimate_cost, args.prices), indent=2))
        return 0
    if args.public_summary:
        print(json.dumps(public_summary(args.public_summary), indent=2))
        return 0
    cfg = load(args.config)
    folder = args.out / uuid4().hex
    seed = args.seed
    reports = []
    pending = False
    for k in range(1 if args.rejudge else args.games):
        if args.rejudge:
            report = json.loads(args.rejudge.read_text(encoding="utf-8"))
            if report["status"] != "complete":
                raise ValueError("Only completed games can be judged")
            spec = (
                args.judge_model
                or cfg.get("judge")
                or report["judge"].get("provider_model")
                or judge_spec(args, cfg, [r["model"] for r in report["seats"]])
            )
            judge = client_for(spec, cfg)
            report["rejudged"] = True
        else:
            # Revealing an earlier mixed game must not expose the next shuffle.
            if args.pairs and k % 2:
                deal_seed = reports[-1]["seed"]
            else:
                offset = k // 2 if args.pairs else k
                deal_seed = seed + offset if seed is not None else secrets.randbits(128)
            report, judge, spec = play(args, cfg, deal_seed, k)
        path = folder / f"game-{k + 1:04d}.json"
        if report["status"] == "incomplete" and args.mode == "mixed":
            # A stopped game has no legitimate reveal.
            report.update(events=[], seats=[])
        save(path, report)
        if report["status"] == "complete":
            print(f"Winner: {report['winner']} | {path}", flush=True)
            if judge:
                print(f"Evaluating with {spec} ...", flush=True)
            report["judge"] = evaluate(report, judge)
            report["judge"]["provider_model"] = spec
            save(path, report)
        reports.append(report)
        board = leaderboard(reports)
        if args.pairs:
            board["paired"] = pair_summary(reports)
            if k % 2 or report["status"] != "complete":
                print("Paired:", json.dumps(board["paired"]))
        save(folder / "leaderboard.json", board)
        print(f"Judge: {report['judge']['status']} | {folder / 'leaderboard.json'}")
        for row in board["rows"]:
            if row["group"] == "model":
                print(f"{row['model']}  {row['wins']}/{row['seats']} ({row['win_rate']:.1%})")
        if report.get("error"):
            print(f"Incomplete: {report['error']} | {path}", file=sys.stderr)
            return 2
        if report["judge"]["status"] == "pending":
            print(
                f"Judge pending: {report['judge']['error']}. Retry --rejudge {path}",
                file=sys.stderr,
            )
            pending = True
    return 3 if pending else 0


def main(argv=None):
    try:
        return run(args_for(argv))
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, EOFError) as exc:
        print(f"Configuration or I/O error: {exc}", file=sys.stderr)
        return 2
