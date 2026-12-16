# Volatility Model Card

## Intended use
One-hour realized-volatility prediction for five Binance spot USDT pairs.

## Data
- Dataset: `mart_ml@5140919656823466503`
- Snapshot SHA-256: `7784d9e682b16a3c531ce7c80f85e13bf7638cfbe71e1ef4b116eee91a4d9bc5`
- Rows: 3830
- Symbols: BNBUSDT, BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT
- Range: 2026-11-10T02:00:00+00:00 to 2026-12-11T23:00:00+00:00
- Sentiment coverage: 7.18%
- Selection note: E1 won on validation MAE.

## Features
`ret_5m`, `ret_15m`, `ret_60m`, `rv_5m`, `rv_15m`, `rv_60m`, `volume_z_60m`, `trade_count_60m`, `hl_range_1m`, `vwap_dev`, `symbol_BTCUSDT`, `symbol_ETHUSDT`, `symbol_BNBUSDT`, `symbol_SOLUSDT`, `symbol_XRPUSDT`

## Split and label
Chronological 70/15/15 by event date, seed 42, no shuffle. Label is
`label_rv_next_1h`; features end before the label window.

## Metrics
- Validation MAE: 0.0004542622
- Validation RMSE: 0.0008472803
- Validation directional accuracy: 0.5983
- Test MAE: 0.0002400571
- Test RMSE: 0.0003611393
- Test directional accuracy: 0.6633
- Gate MAE improvement: 10.6188%
- Gate passed: True
- Gate comparison: persistence-baseline

## Feature importance

| Feature | Importance | Share |
|---|---:|---:|
| `rv_60m` | 0.0002829622 | 31.6961% |
| `rv_15m` | 0.0001648980 | 18.4711% |
| `hl_range_1m` | 0.0001271762 | 14.2457% |
| `vwap_dev` | 0.0000745754 | 8.3536% |
| `rv_5m` | 0.0000542185 | 6.0733% |
| `trade_count_60m` | 0.0000408272 | 4.5733% |
| `symbol_BTCUSDT` | 0.0000270126 | 3.0258% |
| `ret_60m` | 0.0000221610 | 2.4824% |
| `volume_z_60m` | 0.0000220306 | 2.4678% |
| `ret_5m` | 0.0000217559 | 2.4370% |

<!-- BASELINES:START -->
## Baselines

EWMA uses `alpha=0.06` (`lambda=0.94`) and is shifted one hour so the prediction never sees the label window.

| Split | Baseline | Count | MAE | RMSE | R2 | Spearman |
|---|---|---:|---:|---:|---:|---:|
| validation | persistence | 600 | 0.0005234734 | 0.0009473987 | 0.3054 | 0.7981 |
| validation | ewma | 600 | 0.0006370898 | 0.0010583749 | 0.1331 | 0.5697 |
| test | persistence | 600 | 0.0002685768 | 0.0004224637 | -0.1897 | 0.5068 |
| test | ewma | 600 | 0.0003012893 | 0.0003868897 | 0.0022 | 0.3720 |

<!-- BASELINES:END -->

## Per-symbol test MAE
- BNBUSDT: 0.0002014634
- BTCUSDT: 0.0002541954
- ETHUSDT: 0.0002555422
- SOLUSDT: 0.0002630707
- XRPUSDT: 0.0002260137

## Out-of-scope use
- Do not use this model as financial advice, a trading signal, or a risk-management system.
- Do not apply it to symbols outside the five trained Binance spot USDT pairs.

## Limitations
- The model is pooled across five symbols and is not a general market model.
- Sentiment features are market-wide, not symbol-specific.
- The historical backfill uses 1-minute klines, not raw trade ticks.
- Source lineage for kline-only hours falls back to `binance_ws`.

## Ethical note
This output is a volatility estimate, not financial advice. Do not use it
as an investment recommendation or as the sole basis for trading decisions.
