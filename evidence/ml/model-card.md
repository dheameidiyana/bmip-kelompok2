# Volatility Model Card

## Intended use
One-hour realized-volatility prediction for five Binance spot USDT pairs.

## Data
- Dataset: `mart_ml@7253050521211492746`
- Snapshot SHA-256: `27aa21e8134242fdd0b9b9d2f82f254ef2435c85b910189e1b7590c6fa66051f`
- Rows: 3830
- Symbols: BNBUSDT, BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT
- Range: 2026-11-10T02:00:00+00:00 to 2026-12-11T23:00:00+00:00
- Sentiment coverage: 59.79%
- Selection note: E2 won on validation MAE with usable sentiment coverage.

## Features
`ret_5m`, `ret_15m`, `ret_60m`, `rv_5m`, `rv_15m`, `rv_60m`, `volume_z_60m`, `trade_count_60m`, `hl_range_1m`, `vwap_dev`, `symbol_BTCUSDT`, `symbol_ETHUSDT`, `symbol_BNBUSDT`, `symbol_SOLUSDT`, `symbol_XRPUSDT`, `sent_mean_1h`, `sent_pos_share`, `sent_neg_share`, `post_count_1h`, `engagement_1h`, `topic_sent_mean_1h`, `topic_sent_pos_share`, `topic_sent_neg_share`, `topic_post_count_1h`, `topic_engagement_1h`, `ctx_regulation_1h`, `ctx_etf_1h`, `ctx_macro_1h`, `ctx_security_1h`, `ctx_technical_1h`, `ctx_adoption_1h`, `ctx_bull_share_1h`, `ctx_bear_share_1h`

## Split and label
Chronological 70/15/15 by event date, seed 42, no shuffle. Label is
`label_rv_next_1h`; features end before the label window.

## Metrics
- Validation MAE: 0.0004519240
- Validation RMSE: 0.0008429086
- Validation directional accuracy: 0.6033
- Test MAE: 0.0002471314
- Test RMSE: 0.0003661005
- Test directional accuracy: 0.6617
- Gate MAE improvement: 7.9848%
- Gate passed: True
- Gate comparison: persistence-baseline

## Feature importance

| Feature | Importance | Share |
|---|---:|---:|
| `rv_60m` | 0.0003187255 | 30.2992% |
| `rv_15m` | 0.0001412852 | 13.4311% |
| `hl_range_1m` | 0.0001192926 | 11.3404% |
| `sent_neg_share` | 0.0000594581 | 5.6523% |
| `vwap_dev` | 0.0000563900 | 5.3606% |
| `rv_5m` | 0.0000539605 | 5.1297% |
| `engagement_1h` | 0.0000414913 | 3.9443% |
| `ret_60m` | 0.0000404003 | 3.8406% |
| `trade_count_60m` | 0.0000352026 | 3.3465% |
| `post_count_1h` | 0.0000290006 | 2.7569% |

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
- BNBUSDT: 0.0002044768
- BTCUSDT: 0.0002597546
- ETHUSDT: 0.0002636014
- SOLUSDT: 0.0002726307
- XRPUSDT: 0.0002351935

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
