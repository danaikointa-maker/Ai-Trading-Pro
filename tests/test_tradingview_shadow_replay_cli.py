from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "tradingview_shadow_replay.py"


def _inputs(tmp_path: Path) -> dict[str, Path]:
    evidence = {
        "source_schema": "ai-agent-lens/v1",
        "event": "LONG_SETUP",
        "source_symbol": "OANDA:XAUUSD",
        "mapped_symbol": "XAUUSD",
        "timeframe": "5",
        "bar_close_utc": 600,
        "received_at_utc": 620,
        "payload_sha256": "a" * 64,
        "regime": "TREND_UP",
        "candle": {
            "open": 100,
            "high": 101,
            "low": 99,
            "close": 100.5,
            "direction": "bull",
            "body_pct": 25,
            "upper_wick_pct": 25,
            "lower_wick_pct": 25,
            "close_position_pct": 75,
            "closed_above_prev_high": False,
            "closed_below_prev_low": False,
            "pattern": "test",
        },
        "long_score": 80,
        "short_score": 20,
        "score_threshold": 70,
        "features": {},
        "quality": "accepted_shadow",
        "executable": False,
    }
    decision = {
        "symbol": "XAUUSD",
        "timeframe": "M5",
        "bar_close_utc": 600,
        "available_at_utc": 650,
        "action": "SELL",
        "score": 60,
    }
    spec = {
        "symbol": "XAUUSD",
        "digits": 2,
        "point": 0.01,
        "tick_size": 0.01,
        "contract_size": 100,
        "min_lot": 0.01,
        "max_lot": 50,
        "lot_step": 0.01,
        "commission_per_lot_round_turn": 7,
        "profit_currency": "USD",
        "account_currency": "USD",
        "source": "broker",
        "rate_source": "identity",
        "quote_to_account_rate": 1,
    }
    costs = {"spread_points": 10, "slippage_points_per_side": 2, "reference_lot": 1}
    paths = {
        "evidence": tmp_path / "evidence.jsonl",
        "decisions": tmp_path / "decisions.jsonl",
        "bars": tmp_path / "bars.csv",
        "spec": tmp_path / "spec.json",
        "costs": tmp_path / "costs.json",
    }
    paths["evidence"].write_text(json.dumps(evidence) + "\n", encoding="utf-8")
    paths["decisions"].write_text(json.dumps(decision) + "\n", encoding="utf-8")
    pd.DataFrame(
        {
            "t": [300, 600, 900, 1200],
            "o": [100, 101, 102, 103],
            "c": [101, 102, 103, 104],
        }
    ).to_csv(paths["bars"], index=False)
    paths["spec"].write_text(json.dumps(spec), encoding="utf-8")
    paths["costs"].write_text(json.dumps(costs), encoding="utf-8")
    return paths


def _run(paths: dict[str, Path], *extra: str) -> subprocess.CompletedProcess[str]:
    command = [
        sys.executable,
        str(SCRIPT),
        "--symbol",
        "XAUUSD",
        "--timeframe",
        "M5",
        "--evidence",
        str(paths["evidence"]),
        "--decisions",
        str(paths["decisions"]),
        "--bars",
        str(paths["bars"]),
        "--symbol-spec",
        str(paths["spec"]),
        "--costs",
        str(paths["costs"]),
        *extra,
    ]
    return subprocess.run(
        command, cwd=ROOT, capture_output=True, text=True, check=False
    )


def test_cli_runs_offline_shadow_study_and_reports_no_execution(tmp_path):
    result = _run(_inputs(tmp_path), "--horizons", "1")

    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["offline_only"] is True
    assert report["decision_influence"] is False
    assert report["execution_simulated"] is False
    assert report["input_counts"] == {
        "evidence_rows": 1,
        "no7_decision_rows": 1,
        "closed_bar_rows": 4,
    }
    assert report["comparison"]["exact_unique_matches"] == 1
    assert report["horizons"]["1"]["tradingview"]["samples"] == 1


def test_cli_refuses_non_broker_spec_and_never_creates_report(tmp_path):
    paths = _inputs(tmp_path)
    spec = json.loads(paths["spec"].read_text(encoding="utf-8"))
    spec["source"] = "declared"
    paths["spec"].write_text(json.dumps(spec), encoding="utf-8")
    output = tmp_path / "report.json"

    result = _run(paths, "--output", str(output))

    assert result.returncode == 2
    assert "broker-sourced" in result.stderr
    assert not output.exists()


def test_cli_does_not_overwrite_an_existing_output(tmp_path):
    paths = _inputs(tmp_path)
    output = tmp_path / "report.json"
    output.write_text("keep\n", encoding="utf-8")

    result = _run(paths, "--horizons", "1", "--output", str(output))

    assert result.returncode == 2
    assert "File exists" in result.stderr
    assert output.read_text(encoding="utf-8") == "keep\n"


def test_cli_rejects_malformed_jsonl_with_line_number(tmp_path):
    paths = _inputs(tmp_path)
    paths["evidence"].write_text("{}\nnot-json\n", encoding="utf-8")

    result = _run(paths)

    assert result.returncode == 2
    assert "evidence JSON at line 2" in result.stderr
