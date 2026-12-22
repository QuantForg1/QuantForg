"""Monte Carlo of the 2R core (M15 trend breakout) on its 2-year trade list.

Input: core_2r_trades.csv (harness v2, strategy A, 1,474 trades, PF 1.28) from the bar backtest (research harness, spread +
$0.10 slippage each side, no commission/swap). One-year paths (740 trades),
block bootstrap (20-trade blocks), 2,000 paths, seed 7, $1,000 start,
real 0.01-lot minimum per trade (trade skipped if it does not fit).
"""
import sys

import pandas as pd

sys.path.insert(0, ".")
from app.domain.institutional_trading.trend_following.monte_carlo import MCConfig, simulate  # noqa

t = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "scripts/research/core_2r_trades.csv")
t["time"] = pd.to_datetime(t["time"], utc=True)
rs = t["r"].tolist()
days = t["time"].dt.date.tolist()
# dollar risk of 0.01 lot = |pnl / r| / lots * 0.01
min_lot_risk = t["min_lot_risk"].tolist()  # $ risk of one 0.01 lot (1 oz) incl. costs
print(f"sample {len(rs)} trades, avg R {sum(rs)/len(rs):+.3f}, median 0.01-lot risk ${pd.Series(min_lot_risk).median():.2f}")
rows = []
for name, risk, daily, deg in [
    ("conservative 0.5%", 0.5, 3.0, 0.0),
    ("1%", 1.0, 3.0, 0.0),
    ("moderate 1.5%", 1.5, 4.0, 0.0),
    ("current 2% / daily 6%", 2.0, 6.0, 0.0),
    ("higher 3% / daily 6%", 3.0, 6.0, 0.0),
    ("1% degraded edge -0.10R", 1.0, 3.0, -0.10),
    ("2% degraded edge -0.10R", 2.0, 6.0, -0.10),
    ("2% edge gone -0.16R", 2.0, 6.0, -0.16),
]:
    for start in (1000.0, 5000.0):
        cfg = MCConfig(risk_pct=risk, start_equity=start, trades_per_path=740, daily_stop_pct=daily,
                       degrade_r=deg)
        r = simulate(rs, cfg, day_labels=days, min_risk_by_trade=min_lot_risk)
        rows.append({"scenario": name, "start": int(start), "trades_taken": r["avg_trades_taken"],
                     "end_p5": r["final_equity"]["p5"], "end_median": r["final_equity"]["median"],
                     "end_p95": r["final_equity"]["p95"], "P(loss)": r["prob_loss"],
                     "DD_med": r["max_drawdown_pct"]["median"], "DD_p95": r["max_drawdown_pct"]["p95"],
                     "P(DD>30%)": r["prob_drawdown_over_30pct"], "P(-50%)": r["prob_depletion"],
                     "streak_p95": r["longest_losing_streak"]["p95"],
                     "underwater_p95": r["longest_underwater_trades"]["p95"]})
df = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(df.to_string(index=False))
df.to_csv("/tmp/mc_results.csv", index=False)
