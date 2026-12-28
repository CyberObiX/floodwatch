"""Command-line interface for FloodWatch.

Usage:
    python cli.py --example
    python cli.py --community "Ada Riverside"
    python cli.py --community FLD-01
    python cli.py --community all
    python cli.py --alerts
    python cli.py --interactive
    python cli.py --example --json

Run without arguments to be prompted interactively.

All community, river, rainfall and river-level data is fictional
DEMO data. This tool does not use any live weather or river-gauge
data and cannot predict a real flood. It must never be relied on
for real flood safety decisions.
"""

from __future__ import annotations

import argparse
import json
import sys

from checker import (
    DEMO_COMMUNITIES,
    Alert,
    Report,
    alert_log,
    list_communities,
    lookup_community,
    predict,
    rank_communities,
)


def _print_report(report: Report) -> None:
    community = report.community
    margin = community.danger_level_m - community.river_level_m
    print(f"\n{community.name} ({community.code}) — DEMO data")
    print(f"Flood risk: {report.score}/100 — {report.level}")
    print("=" * 52)
    print(f"River (DEMO): {community.river}")
    print(f"  Rainfall in the last 7 days: {community.rainfall_7d_mm:.0f} mm")
    print(f"  River level: {community.river_level_m:.1f} m")
    print(f"  Danger level: {community.danger_level_m:.1f} m")
    print(f"  Margin to danger level: {margin:.1f} m")
    print(f"  River trend: {community.trend}")
    for finding in report.findings:
        print(f"[{finding.points:>2} pts] {finding.factor}")
        print(f"         {finding.detail}")
    print("\nWhat to do now:")
    for tip in report.advice:
        print(f"  - {tip}")


def _print_ranked(reports: list[Report]) -> None:
    print("\nFlood risk by community — ranked highest risk first (DEMO data)")
    print("=" * 52)
    for i, report in enumerate(reports, start=1):
        community = report.community
        print(f"{i}. {community.name} ({community.code}) — "
              f"{report.score}/100 {report.level}")
    print("\nThis ranking comes from fictional DEMO data. It cannot "
          "predict a real flood.")


def _print_alerts(alerts: list[Alert]) -> None:
    print("\nAlert log — communities at WARNING or EVACUATE (DEMO data)")
    print("=" * 52)
    if not alerts:
        print("No community is at WARNING or EVACUATE in the DEMO data.")
        return
    for alert in alerts:
        print(f"[{alert.level}] {alert.community} ({alert.code}) — "
              f"{alert.score}/100")
        print(f"         {alert.message}")
    print("\nThese are DEMO alerts from fictional data, not real warnings.")


def _report_json(report: Report) -> dict:
    community = report.community
    return {
        "community": community.name,
        "code": community.code,
        "river": community.river,
        "score": report.score,
        "level": report.level,
        "community_data": {
            "rainfall_7d_mm": community.rainfall_7d_mm,
            "river_level_m": community.river_level_m,
            "danger_level_m": community.danger_level_m,
            "margin_to_danger_m": round(
                community.danger_level_m - community.river_level_m, 1),
            "trend": community.trend,
            "demo": True,
        },
        "findings": [
            {"factor": f.factor, "points": f.points, "detail": f.detail}
            for f in report.findings
        ],
        "advice": report.advice,
    }


def _unknown_community(value: str) -> None:
    print(f"\nUnknown community: '{value}'")
    print("Known DEMO communities:")
    for community in DEMO_COMMUNITIES:
        print(f"  {community.name} ({community.code})")
    print("Or use 'all' to see every community ranked.")


def _interactive() -> int:
    print("FloodWatch — flood early warnings by community (DEMO data).\n")
    print("Communities:")
    for name in list_communities():
        print(f"  {name}")
    value = input(
        "\nCommunity name or code (or 'all' for every community): "
    ).strip()
    return _handle_community(value)


def _handle_community(value: str) -> int:
    if not value:
        print("\nNo community entered.")
        _unknown_community(value)
        return 1
    if value.strip().lower() == "all":
        _print_ranked(rank_communities())
        return 0
    report = predict(value)
    if report is None:
        _unknown_community(value)
        return 1
    _print_report(report)
    return 0


def _example() -> None:
    """Show the ranked list, the alert log and one single-community detail."""
    _print_ranked(rank_communities())
    _print_alerts(alert_log())
    print("\n--- Single-community detail (highest-risk community) ---")
    top = rank_communities()[0]
    _print_report(top)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Predict flood risk by community from DEMO rainfall "
                    "and river-level data. This tool uses fictional demo "
                    "data only and cannot predict a real flood."
    )
    parser.add_argument("--community",
                        help="Community name or code, e.g. "
                             "'Ada Riverside', 'FLD-01', or 'all'")
    parser.add_argument("--example", action="store_true",
                        help="Show the full ranked list, the alert log and "
                             "one single-community detail")
    parser.add_argument("--alerts", action="store_true",
                        help="Show the alert log (WARNING and EVACUATE "
                             "communities)")
    parser.add_argument("--interactive", action="store_true",
                        help="Enter the community interactively")
    parser.add_argument("--json", action="store_true",
                        help="Print the report as JSON")
    args = parser.parse_args(argv)

    if args.alerts:
        if args.json:
            print(json.dumps(
                [{"community": a.community, "code": a.code,
                  "level": a.level, "score": a.score,
                  "message": a.message} for a in alert_log()],
                indent=2))
            return 0
        _print_alerts(alert_log())
        return 0

    if args.json and args.community and args.community.strip().lower() == "all":
        print(json.dumps(
            [_report_json(r) for r in rank_communities()], indent=2))
        return 0

    if args.example:
        _example()
        return 0

    if args.community:
        if args.json:
            report = predict(args.community)
            if report is None:
                _unknown_community(args.community)
                return 1
            print(json.dumps(_report_json(report), indent=2))
            return 0
        return _handle_community(args.community)

    if args.json:
        # --json with no community: JSON for the ranked list.
        print(json.dumps(
            [_report_json(r) for r in rank_communities()], indent=2))
        return 0

    if args.interactive or len(sys.argv) == 1:
        return _interactive()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
