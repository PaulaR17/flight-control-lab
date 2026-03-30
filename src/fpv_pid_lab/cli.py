from __future__ import annotations

import argparse
from pathlib import Path

from .pipeline import run_analysis
from .reporting import render_human_summary, write_json_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Analyze Betaflight Blackbox CSV logs and output segment metrics."
    )
    parser.add_argument("input", type=Path, help="Path to Blackbox CSV export")
    parser.add_argument(
        "--json-out",
        type=Path,
        default=Path("analysis_report.json"),
        help="Path to write machine-readable JSON report",
    )
    parser.add_argument(
        "--summary-out",
        type=Path,
        default=Path("analysis_summary.txt"),
        help="Path to write human-readable summary",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = run_analysis(args.input)

    write_json_report(result, args.json_out)
    summary = render_human_summary(result)
    args.summary_out.parent.mkdir(parents=True, exist_ok=True)
    args.summary_out.write_text(summary, encoding="utf-8")

    print(summary)
    print(f"JSON report written to: {args.json_out}")
    print(f"Summary written to: {args.summary_out}")


if __name__ == "__main__":
    main()
