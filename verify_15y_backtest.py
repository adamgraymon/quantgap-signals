"""
QUANTGAP 15-YEAR REPRODUCIBLE BACKTEST (100% U.S. EIA PUBLIC DOMAIN SPOT DATA)
==============================================================================
Reproduces exact 15-year Gross vs. Net statistical arbitrage metrics for:
  1. Brent vs. WTI Physical Transatlantic Spread (EIA RBRTE vs. RWTC)
  2. RBOB Gasoline vs. WTI Crack Spread (EIA EER_EPMRU * 42 vs. RWTC)

Includes real-world execution friction (commissions, slippage, annualized futures
roll drag) and daily mark-to-market equity curves (CAGR, Sharpe Ratio, Max Drawdown).

Zero Yahoo Finance, zero paid APIs, 100% reproducible by any human or AI auditor.
Deterministic research telemetry only; not personalized financial advice.
"""

import argparse
import io
import json
import math
import urllib.request
import numpy as np
import pandas as pd

USER_AGENT_WEB = "AdamGraymonQuantLab/1.0 (+https://github.com/adamgraymon/quantgap-signals)"


def fetch_eia_xls(url, col_name):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT_WEB})
    raw = urllib.request.urlopen(req, timeout=25).read()
    xl = pd.ExcelFile(io.BytesIO(raw))
    df = xl.parse("Data 1", skiprows=2)
    df.columns = ["Date", col_name]
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df[col_name] = pd.to_numeric(df[col_name], errors="coerce")
    return df.dropna().sort_values("Date").reset_index(drop=True)


def _summarize_metrics(trade_returns_pct, daily_returns, years):
    s = pd.Series(trade_returns_pct, dtype=float)
    wins = s[s > 0]
    losses = s[s <= 0]
    pf = float(wins.sum() / abs(losses.sum())) if len(losses) > 0 and losses.sum() != 0 else 99.0

    # Daily mark-to-market compounded equity curve
    dr = pd.Series(daily_returns, dtype=float)
    equity = (1.0 + dr).cumprod()
    total_return = float(equity.iloc[-1] - 1.0) if len(equity) else 0.0
    cagr = ((1.0 + total_return) ** (1.0 / years) - 1.0) if years > 0 and total_return > -1.0 else 0.0

    running_max = equity.cummax()
    drawdown = (equity / running_max) - 1.0
    max_dd = float(drawdown.min()) if len(drawdown) else 0.0

    std_d = float(dr.std(ddof=1)) if len(dr) > 1 else 0.0
    sharpe = (float(dr.mean()) / std_d) * math.sqrt(252.0) if std_d > 0 else 0.0

    return {
        "total_trades": int(len(s)),
        "win_rate_pct": round(float((s > 0).mean() * 100.0), 1) if len(s) else 0.0,
        "profit_factor": round(pf, 2),
        "avg_return_per_trade_pct": round(float(s.mean()), 2) if len(s) else 0.0,
        "total_return_pct": round(total_return * 100.0, 2),
        "cagr_pct": round(cagr * 100.0, 2),
        "sharpe_ratio": round(sharpe, 2),
        "max_drawdown_pct": round(max_dd * 100.0, 2),
    }


def run_pair_backtest(
    df_a,
    col_a,
    df_b,
    col_b,
    *,
    start_date="2011-01-01",
    window=60,
    entry_z=2.0,
    stop_z=4.0,
    max_hold_days=40,
    fee_bps=5.0,
    slippage_bps=5.0,
    roll_cost_annual=0.02,
):
    m = pd.merge(df_a, df_b, on="Date", how="inner").sort_values("Date").reset_index(drop=True)
    m = m[(m["Date"] >= pd.Timestamp(start_date)) & (m[col_a] > 0.5) & (m[col_b] > 10.0)].copy()
    m["ratio"] = np.log(m[col_a] / m[col_b])
    m["ma"] = m["ratio"].rolling(window).mean()
    m["std"] = m["ratio"].rolling(window).std()
    m["z"] = (m["ratio"] - m["ma"]) / m["std"]
    m = m.dropna().reset_index(drop=True)

    n = len(m)
    # Daily mark-to-market return series (zero when flat, 0.5 * direction * (r_a - r_b) when in position)
    daily_gross = np.zeros(n, dtype=float)
    daily_net = np.zeros(n, dtype=float)

    # Pairs trade turnover: 0.5 notional leg A + 0.5 notional leg B on entry (1.0x) and exit (1.0x) = 2.0x round-trip
    one_way_friction = (fee_bps + slippage_bps) / 10_000.0  # per 1.0x portfolio notional (both 0.5 legs combined)
    daily_roll_drag = roll_cost_annual / 252.0

    gross_trades = []
    net_trades = []
    hold_days_list = []
    mean_close_list = []

    i = 0
    while i < n - 1:
        z = float(m["z"].iloc[i])
        if abs(z) >= entry_z:
            direction = -1 if z >= entry_z else 1
            ea, eb, ei = float(m[col_a].iloc[i]), float(m[col_b].iloc[i]), i
            closed_by_mean = False
            j = i + 1
            while j < min(n, i + max_hold_days + 1):
                # Daily mark-to-market return from day j-1 to day j
                pa_prev, pa_curr = float(m[col_a].iloc[j - 1]), float(m[col_a].iloc[j])
                pb_prev, pb_curr = float(m[col_b].iloc[j - 1]), float(m[col_b].iloc[j])
                day_ret = 0.5 * direction * ((pa_curr / pa_prev - 1.0) - (pb_curr / pb_prev - 1.0))
                daily_gross[j] += day_ret
                net_day_ret = day_ret - daily_roll_drag
                if j == i + 1:
                    net_day_ret -= one_way_friction  # entry commission + slippage
                daily_net[j] += net_day_ret

                zj = float(m["z"].iloc[j])
                if (direction == -1 and zj <= 0.0) or (direction == 1 and zj >= 0.0):
                    closed_by_mean = True
                    break
                if abs(zj) >= stop_z:
                    break
                j += 1

            if j >= n:
                j = n - 1
            daily_net[j] -= one_way_friction  # exit commission + slippage

            hold_d = j - ei
            ra = float(m[col_a].iloc[j]) / ea - 1.0
            rb = float(m[col_b].iloc[j]) / eb - 1.0
            gross_ret_pct = 0.5 * direction * (ra - rb) * 100.0
            round_trip_cost_pct = (2.0 * one_way_friction + hold_d * daily_roll_drag) * 100.0
            net_ret_pct = gross_ret_pct - round_trip_cost_pct

            gross_trades.append(gross_ret_pct)
            net_trades.append(net_ret_pct)
            hold_days_list.append(hold_d)
            mean_close_list.append(closed_by_mean)
            i = j + 1
        else:
            i += 1

    years = max((m["Date"].iloc[-1] - m["Date"].iloc[0]).days / 365.25, 0.1)
    gross_summary = _summarize_metrics(gross_trades, daily_gross, years)
    net_summary = _summarize_metrics(net_trades, daily_net, years)

    last = m.iloc[-1]
    return {
        "data_source": "U.S. EIA Official Daily Spot (Public Domain)",
        "period_start": m["Date"].iloc[0].strftime("%Y-%m-%d"),
        "period_end": last["Date"].strftime("%Y-%m-%d"),
        "years_evaluated": round(years, 2),
        "parameters": {"window_days": window, "entry_z": entry_z, "stop_z": stop_z, "max_hold_days": max_hold_days},
        "cost_assumptions": {
            "fee_bps_per_side": fee_bps,
            "slippage_bps_per_side": slippage_bps,
            "round_trip_friction_bps": round(2.0 * (fee_bps + slippage_bps), 2),
            "roll_cost_annual_pct": round(roll_cost_annual * 100.0, 2),
        },
        # Backward-compatible top-level summary (gross) + explicit gross vs. net side-by-side
        "total_trades": gross_summary["total_trades"],
        "win_rate_pct": gross_summary["win_rate_pct"],
        "profit_factor": gross_summary["profit_factor"],
        "avg_return_per_trade_pct": gross_summary["avg_return_per_trade_pct"],
        "avg_hold_trading_days": round(float(np.mean(hold_days_list)), 1) if hold_days_list else 0.0,
        "mean_reversion_close_pct": round(float(np.mean(mean_close_list) * 100.0), 1) if mean_close_list else 0.0,
        "gross": gross_summary,
        "net": net_summary,
        "latest_as_of_date": last["Date"].strftime("%Y-%m-%d"),
        "latest_zscore_60d": round(float(last["z"]), 3),
    }


def _print_table(report):
    print("\nQUANTGAP 15-YEAR REPRODUCIBLE BACKTEST — GROSS vs. NET (Daily Mark-to-Market)")
    print("=" * 96)
    for key, label in [
        ("brent_vs_wti_eia_spot", "Brent vs. WTI (RBRTE / RWTC)"),
        ("rbob_gasoline_vs_wti_eia_spot", "RBOB Gasoline vs. WTI Crack (EER_EPMRU*42 / RWTC)"),
    ]:
        r = report[key]
        g, n = r["gross"], r["net"]
        c = r["cost_assumptions"]
        print(f"\n{label}  [{r['period_start']} .. {r['period_end']} · {r['total_trades']} trades · avg hold {r['avg_hold_trading_days']}d]")
        print(f"Cost model: {c['fee_bps_per_side']} bps fee + {c['slippage_bps_per_side']} bps slippage per side ({c['round_trip_friction_bps']} bps RT) + {c['roll_cost_annual_pct']}%/yr roll drag")
        print(f"{'Metric':<26} {'Gross (Spot)':>16} {'Net (After Costs)':>20}")
        print("-" * 64)
        print(f"{'Win Rate (%)':<26} {g['win_rate_pct']:>15.1f}% {n['win_rate_pct']:>19.1f}%")
        print(f"{'Profit Factor':<26} {g['profit_factor']:>16.2f} {n['profit_factor']:>20.2f}")
        print(f"{'Avg Return / Trade (%)':<26} {g['avg_return_per_trade_pct']:>15.2f}% {n['avg_return_per_trade_pct']:>19.2f}%")
        print(f"{'CAGR (%)':<26} {g['cagr_pct']:>15.2f}% {n['cagr_pct']:>19.2f}%")
        print(f"{'Sharpe Ratio (Daily MTM)':<26} {g['sharpe_ratio']:>16.2f} {n['sharpe_ratio']:>20.2f}")
        print(f"{'Max Drawdown (%)':<26} {g['max_drawdown_pct']:>15.2f}% {n['max_drawdown_pct']:>19.2f}%")


def main():
    parser = argparse.ArgumentParser(description="QuantGap 15-Year Reproducible EIA Spot Backtest (Gross vs. Net)")
    parser.add_argument("--fee-bps", type=float, default=5.0, help="Commission in bps per side (default: 5.0)")
    parser.add_argument("--slippage-bps", type=float, default=5.0, help="Slippage in bps per side (default: 5.0)")
    parser.add_argument("--roll-cost-annual", type=float, default=0.02, help="Annualized futures roll drag as decimal (default: 0.02 = 2.0%%)")
    parser.add_argument("--format", choices=["json", "table"], default="json", help="Output format (default: json)")
    args = parser.parse_args()

    wti_d = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/RWTCd.xls", "wti")
    brent_d = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls", "brent")
    rbob_d = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/EER_EPMRU_PF4_Y35NY_DPGd.xls", "rbob_gal")
    rbob_d["rbob_bbl"] = rbob_d["rbob_gal"] * 42.0

    kwargs = dict(
        fee_bps=args.fee_bps,
        slippage_bps=args.slippage_bps,
        roll_cost_annual=args.roll_cost_annual,
    )
    report = {
        "brent_vs_wti_eia_spot": run_pair_backtest(brent_d, "brent", wti_d, "wti", **kwargs),
        "rbob_gasoline_vs_wti_eia_spot": run_pair_backtest(rbob_d[["Date", "rbob_bbl"]], "rbob_bbl", wti_d, "wti", **kwargs),
    }
    if args.format == "table":
        _print_table(report)
    else:
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
