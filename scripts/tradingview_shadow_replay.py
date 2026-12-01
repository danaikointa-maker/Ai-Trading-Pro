#!/usr/bin/env python3
"""Run the TradingView shadow outcome helper on caller-supplied local files.

Example::

    python scripts/tradingview_shadow_replay.py --symbol XAUUSD --timeframe M5 \
        --evidence lens.jsonl --decisions no7.jsonl --bars closed_bars.csv \
        --symbol-spec broker_symbol_spec.json --costs costs.json

Evidence and decisions are JSONL objects. Bars are a CSV with UTC close epoch
seconds in ``t`` and prices in ``o``/``c``. The symbol spec and cost files are
JSON objects. This command reads only those files, writes the report to stdout
or a new output file, and never calls an API, database, broker, or execution path.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from packages.shared_schemas.models import SymbolSpec  # noqa: E402
from services.strategy_engine.tradingview_shadow import (  # noqa: E402
    ShadowCostAssumptions,
    ShadowNo7Decision,
    replay_tradingview_shadow,
)


def _read_json_object(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read {label} JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


def _read_jsonl(path: Path, label: str) -> list[dict[str, Any]]:
    rows = []
    try:
        with path.open(encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"invalid {label} JSON at line {line_number}: {exc}"
                    ) from exc
                if not isinstance(row, dict):
                    raise ValueError(
                        f"{label} line {line_number} must be a JSON object"
                    )
                rows.append(row)
    except OSError as exc:
        raise ValueError(f"cannot read {label} file: {exc}") from exc
    return rows


def _parse_horizons(value: str) -> tuple[int, ...]:
    try:
        parsed = tuple(int(item.strip()) for item in value.split(","))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "horizons must be comma-separated positive integers"
        ) from exc
    if (
        not parsed
        or any(item <= 0 for item in parsed)
        or len(set(parsed)) != len(parsed)
    ):
        raise argparse.ArgumentTypeError("horizons must be unique positive integers")
    return parsed


def _arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--symbol", required=True, help="canonical No7 symbol, e.g. XAUUSD"
    )
    parser.add_argument(
        "--timeframe", required=True, help="canonical bar timeframe, e.g. M5"
    )
    parser.add_argument(
        "--evidence", required=True, type=Path, help="normalized evidence JSONL"
    )
    parser.add_argument(
        "--decisions", required=True, type=Path, help="No7 decisions JSONL"
    )
    parser.add_argument(
        "--bars", required=True, type=Path, help="closed-bar CSV with t,o,c columns"
    )
    parser.add_argument(
        "--symbol-spec",
        required=True,
        type=Path,
        help=(
            "SymbolSpec JSON marked source=broker; provenance is operator-supplied, "
            "not authenticated by this offline command"
        ),
    )
    parser.add_argument(
        "--costs",
        required=True,
        type=Path,
        help="JSON object with spread_points, slippage_points_per_side, reference_lot",
    )
    parser.add_argument(
        "--horizons",
        type=_parse_horizons,
        default=(1, 3, 6, 12),
        help="unique future bar counts, comma separated (default: 1,3,6,12)",
    )
    parser.add_argument(
        "--output", type=Path, help="write to a new file; omit to print JSON to stdout"
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _arguments(argv)
    try:
        evidence = _read_jsonl(args.evidence, "evidence")
        decisions = [
            ShadowNo7Decision(**row) for row in _read_jsonl(args.decisions, "decision")
        ]
        bars = pd.read_csv(args.bars)
        spec = SymbolSpec.model_validate(
            _read_json_object(args.symbol_spec, "symbol spec")
        )
        costs = ShadowCostAssumptions(
            **_read_json_object(args.costs, "cost assumptions")
        )
        if spec.source != "broker":
            raise ValueError("symbol spec must be explicitly marked as broker-sourced")
        report = replay_tradingview_shadow(
            symbol=args.symbol,
            timeframe=args.timeframe,
            evidence=evidence,
            no7_decisions=decisions,
            closed_bars=bars,
            spec=spec,
            costs=costs,
            horizons_bars=args.horizons,
        )
        report["input_counts"] = {
            "evidence_rows": len(evidence),
            "no7_decision_rows": len(decisions),
            "closed_bar_rows": len(bars),
        }
        report["offline_only"] = True
        serialized = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
        if args.output is None:
            print(serialized)
        else:
            with args.output.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(serialized + "\n")
            print(f"offline report written: {args.output}")
        return 0
    except (
        OSError,
        ValueError,
        TypeError,
        ValidationError,
        pd.errors.ParserError,
    ) as exc:
        print(f"shadow replay refused: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
