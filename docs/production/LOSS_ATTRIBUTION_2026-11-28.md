# Loss attribution, closed XAUUSD live trades (256 trades, journal)

Source: `live_trade_journal` (status CLOSED). Buckets under 8 trades are not judged.
Code: `app/application/services/loss_attribution.py`.

| Dimension | Bucket | Trades | Win % | Net USD | Avg R |
|---|---|---|---|---|---|
| Hold time | < 2 min | 111 | 36.0 | -98.08 | -0.36 |
| Hold time | 2-10 min | 106 | 43.4 | -51.50 | -0.12 |
| Hold time | > 10 min | 39 | 48.7 | +13.52 | +0.11 |
| Session (UTC) | Asia 00-07 | 76 | 50.0 | -13.20 | -0.07 |
| Session (UTC) | London 07-12 | 62 | 40.3 | -26.94 | -0.15 |
| Session (UTC) | NY 12-17 | 44 | 31.8 | -39.60 | -0.34 |
| Session (UTC) | Late 17-24 | 74 | 37.8 | -56.32 | -0.26 |
| Stop distance | < 1.5 | 22 | 45.5 | +3.14 | +0.07 |
| Stop distance | 1.5-3 | 161 | 34.8 | -107.35 | -0.26 |
| Stop distance | > 3 | 73 | 53.4 | -31.85 | -0.12 |
| Spread | 0.21-0.35 | 41 | 24.4 | -59.30 | -0.48 |
| Spread | > 0.35 | 215 | 44.2 | -76.76 | -0.13 |

## What the data supports
- Quick stop-outs dominate the loss: 43% of trades close in under 2 minutes at -0.36R average. Trades that survive 10+ minutes are the only profitable hold bucket (small sample, +13.52 USD, not conclusive).
- Stop distance 1.5-3 is the worst bucket. This agrees with the 2026-11-28 live change of `stop_atr_multiplier` from 1.00 to 1.50.
- Spread is not monotonic, so spread alone does not explain the loss. No trade had spread at or below 0.20, so a stricter spread cap has no evidence yet.
- NY (12-17 UTC) and the late session are the weakest. No session is profitable.

## What it does not support
- No subgroup is robustly profitable. Do not claim an edge. Re-run after 100+ trades under the 1.50 stop and compare.
