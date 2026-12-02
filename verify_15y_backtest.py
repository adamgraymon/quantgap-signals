"""
QUANTGAP 15-YEAR REPRODUCIBLE BACKTEST (100% U.S. EIA PUBLIC DOMAIN SPOT DATA)
==============================================================================
Reproduces the exact 15-year statistical arbitrage metrics for:
  1. Brent vs. WTI Physical Transatlantic Spread (EIA RBRTE vs. RWTC)
  2. RBOB Gasoline vs. WTI Crack Spread (EIA EER_EPMRU * 42 vs. RWTC)

Zero Yahoo Finance, zero paid APIs, 100% reproducible by any human or AI auditor.
Deterministic research telemetry only; not personalized financial advice.
"""

import io
import json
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
):
    m = pd.merge(df_a, df_b, on="Date", how="inner").sort_values("Date").reset_index(drop=True)
    m = m[(m["Date"] >= pd.Timestamp(start_date)) & (m[col_a] > 0.5) & (m[col_b] > 10.0)].copy()
    m["ratio"] = np.log(m[col_a] / m[col_b])
    m["ma"] = m["ratio"].rolling(window).mean()
    m["std"] = m["ratio"].rolling(window).std()
    m["z"] = (m["ratio"] - m["ma"]) / m["std"]
    m = m.dropna().reset_index(drop=True)

    trades = []
    i, n = 0, len(m)
    while i < n - 1:
        z = float(m["z"].iloc[i])
        if abs(z) >= entry_z:
            direction = -1 if z >= entry_z else 1
            ea, eb, ei = float(m[col_a].iloc[i]), float(m[col_b].iloc[i]), i
            closed_by_mean = False
            j = i + 1
            while j < min(n, i + max_hold_days + 1):
                zj = float(m["z"].iloc[j])
                if (direction == -1 and zj <= 0.0) or (direction == 1 and zj >= 0.0):
                    closed_by_mean = True
                    break
                if abs(zj) >= stop_z:
                    break
                j += 1
            if j >= n:
                j = n - 1
            ra = float(m[col_a].iloc[j]) / ea - 1.0
            rb = float(m[col_b].iloc[j]) / eb - 1.0
            ret_pct = 0.5 * direction * (ra - rb) * 100.0
            trades.append((ret_pct, j - ei, closed_by_mean))
            i = j + 1
        else:
            i += 1

    tdf = pd.DataFrame(trades, columns=["ret_pct", "hold_days", "closed_by_mean"])
    wins = tdf[tdf["ret_pct"] > 0]["ret_pct"]
    losses = tdf[tdf["ret_pct"] <= 0]["ret_pct"]
    pf = float(wins.sum() / abs(losses.sum())) if len(losses) > 0 and losses.sum() != 0 else 99.0

    last = m.iloc[-1]
    return {
        "data_source": "U.S. EIA Official Daily Spot (Public Domain)",
        "period_start": m["Date"].iloc[0].strftime("%Y-%m-%d"),
        "period_end": last["Date"].strftime("%Y-%m-%d"),
        "parameters": {"window_days": window, "entry_z": entry_z, "stop_z": stop_z, "max_hold_days": max_hold_days},
        "total_trades": int(len(tdf)),
        "win_rate_pct": round(float((tdf["ret_pct"] > 0).mean() * 100.0), 1) if len(tdf) else 0.0,
        "profit_factor": round(pf, 2),
        "avg_return_per_trade_pct": round(float(tdf["ret_pct"].mean()), 2) if len(tdf) else 0.0,
        "avg_hold_trading_days": round(float(tdf["hold_days"].mean()), 1) if len(tdf) else 0.0,
        "mean_reversion_close_pct": round(float(tdf["closed_by_mean"].mean() * 100.0), 1) if len(tdf) else 0.0,
        "latest_as_of_date": last["Date"].strftime("%Y-%m-%d"),
        "latest_zscore_60d": round(float(last["z"]), 3),
    }


def main():
    wti_d = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/RWTCd.xls", "wti")
    brent_d = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls", "brent")
    rbob_d = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/EER_EPMRU_PF4_Y35NY_DPGd.xls", "rbob_gal")
    rbob_d["rbob_bbl"] = rbob_d["rbob_gal"] * 42.0

    report = {
        "brent_vs_wti_eia_spot": run_pair_backtest(brent_d, "brent", wti_d, "wti"),
        "rbob_gasoline_vs_wti_eia_spot": run_pair_backtest(rbob_d[["Date", "rbob_bbl"]], "rbob_bbl", wti_d, "wti"),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
