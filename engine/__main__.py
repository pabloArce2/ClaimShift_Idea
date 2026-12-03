"""Command line for the ClaimShift reference engine.

    python3 -m engine list                 every demo claim, before and after lesson HHC-01-L01
    python3 -m engine show CLM-005         the Slack message ClaimShift should post
    python3 -m engine show CLM-004 --after-l01
    python3 -m engine replay               the learning-loop regression set, before vs after
    python3 -m engine check                route every claim, run the checker, compare with expected
    python3 -m engine docs                 regenerate Demo_Claims READMEs from claim.json files
"""

from __future__ import annotations

import argparse
import sys

from . import paths
from .catalog import LESSON_STATES, load_fixtures, write_docs
from .checker import independent_check
from .hhc01 import evaluate, load_checks, load_config
from .render import render, summary


def _find(fixtures: list[dict], claim_id: str) -> dict:
    for fixture in fixtures:
        if fixture["claim"]["claim_id"].upper() == claim_id.upper():
            return fixture
    raise SystemExit(f"unknown claim {claim_id}; try: python3 -m engine list")


def _matches(decision: dict, expected: dict) -> bool:
    return (
        decision["route"] == expected["route"]
        and decision["reasons"] == expected["reasons"]
        and decision["payout_eur"] == expected.get("payout_eur")
        and decision["approval"] == expected.get("approval")
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python3 -m engine", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="every demo claim with its route before and after HHC-01-L01")
    show = sub.add_parser("show", help="print the Slack message for one claim")
    show.add_argument("claim_id")
    show.add_argument("--after-l01", action="store_true", help="treat lesson HHC-01-L01 as approved")
    sub.add_parser("replay", help="learning-loop regression set, before vs after HHC-01-L01")
    sub.add_parser("check", help="route all claims, run the independent checker, compare with expected")
    sub.add_parser("docs", help="regenerate the Demo_Claims READMEs")
    args = parser.parse_args(argv)

    cfg, checks = load_config(), load_checks()
    fixtures = load_fixtures()

    if args.command == "list":
        width = max(len(f["demo"]["title"]) for f in fixtures)
        print(f"{'claim':8} {'scenario':{width}}  {'before HHC-01-L01':42} after HHC-01-L01")
        for fixture in fixtures:
            claim = fixture["claim"]
            before = summary(evaluate(claim, LESSON_STATES["before_L01"], cfg, checks))
            after = summary(evaluate(claim, LESSON_STATES["after_L01"], cfg, checks))
            print(f"{claim['claim_id']:8} {fixture['demo']['title']:{width}}  {before:42} {'same' if after == before else after}")
        return 0

    if args.command == "show":
        fixture = _find(fixtures, args.claim_id)
        lessons = LESSON_STATES["after_L01" if args.after_l01 else "before_L01"]
        claim = fixture["claim"]
        print(f"> {fixture['demo']['slack_message']}\n")
        print(render(claim, evaluate(claim, lessons, cfg, checks)))
        return 0

    if args.command == "replay":
        regression = cfg["memory"]["lesson_regression_set"]
        print("Learning-loop regression set (config.json memory.lesson_regression_set)\n")
        print(f"{'claim':8} {'before HHC-01-L01':42} after HHC-01-L01")
        for claim_id in regression:
            claim = _find(fixtures, claim_id)["claim"]
            before = summary(evaluate(claim, LESSON_STATES["before_L01"], cfg, checks))
            after = summary(evaluate(claim, LESSON_STATES["after_L01"], cfg, checks))
            marker = "  <- changed by the lesson" if after != before else ""
            print(f"{claim_id:8} {before:42} {after}{marker}")
        return 0

    if args.command == "check":
        failures = 0
        for fixture in fixtures:
            claim = fixture["claim"]
            for state, lessons in LESSON_STATES.items():
                decision = evaluate(claim, lessons, cfg, checks)
                verdict = independent_check(claim, decision, lessons, cfg, checks, render(claim, decision))
                ok = _matches(decision, fixture["expected"][state]) and verdict["check_status"] == "PASS"
                failures += not ok
                if not ok:
                    print(f"FAIL {claim['claim_id']} {state}: got {summary(decision)}; checker {verdict['failed_checks']}")
        total = len(fixtures) * len(LESSON_STATES)
        print(f"{total - failures}/{total} claim runs match their expected route and pass the independent checker.")
        return 1 if failures else 0

    if args.command == "docs":
        for path in write_docs(fixtures):
            print(f"wrote {path.relative_to(paths.REPO)}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
