# TradingView shadow replay (offline)

`scripts/tradingview_shadow_replay.py` runs the existing U16 replay helper on files supplied by the operator. It is a research report only: it does not make API or database requests, connect to a broker, place orders, affect No7 decisions, or simulate MT5 execution.

## Input files

All inputs are local files. Do not include passwords, bridge tokens, API credentials, account login details, or other secrets.

| Argument | Format | Required content |
|---|---|---|
| `--evidence` | JSONL | One normalized `ExternalAnalysisEvidence` object per line; preserve source symbol, mapped symbol, canonical timeframe, closed-bar UTC timestamp, received UTC timestamp, payload hash, scores, `quality`, and `executable: false`. |
| `--decisions` | JSONL | One object per No7 decision: `symbol`, `timeframe`, `bar_close_utc`, `available_at_utc`, `action`, and optional `score`. Use when the decision was actually available; do not backfill it to bar close. |
| `--bars` | CSV | Closed bars only, with `t` as the UTC close time in Unix seconds and `o`/`c` as numeric prices. The helper matches exact close timestamps and never uses the signal bar for an entry. |
| `--symbol-spec` | JSON | A complete `SymbolSpec` matching the canonical symbol, with `source: "broker"` and valid account-currency conversion. The command checks the model and source label; it cannot authenticate where the file came from. |
| `--costs` | JSON | `spread_points`, `slippage_points_per_side`, and `reference_lot`; commission is read from the SymbolSpec. Costs are static assumptions. |

The accepted evidence quality is `accepted_shadow`; unverified and rejected evidence is counted and excluded. Duplicate evidence or No7 decisions for the same symbol/timeframe/bar are treated as ambiguous and excluded. Timestamps must use UTC epoch seconds.

## Run

From the repository root:

```powershell
python scripts/tradingview_shadow_replay.py `
  --symbol XAUUSD --timeframe M5 `
  --evidence lens.jsonl --decisions no7.jsonl `
  --bars closed_bars.csv --symbol-spec broker_symbol_spec.json `
  --costs costs.json --horizons 1,3,6,12
```

By default the JSON report is printed to stdout. `--output report.json` writes a new file and fails if that path already exists. `--horizons` accepts unique positive bar counts.

## Reading the report

The report identifies itself as `offline_only`, sets `decision_influence` and `execution_simulated` to false, and separates TradingView and No7 scores/outcomes. Outcome values are price movement after fixed spread/slippage/commission assumptions. The calculation does not model variable historical costs, swap, intrabar ticks, stops/targets, margin, fills, or account execution. It is not a backtest or profitability claim.

Synthetic CLI/replay regressions pass locally. U16 remains partial until a real, timestamped Lens/No7 closed-bar corpus and historical cost series are supplied and reviewed. See the [U16–U18 audit](audits/U16-U18-followup-2026-11-23.th.md) and [Unified Task Register](UNIFIED-TASK-REGISTER-V4.md).
