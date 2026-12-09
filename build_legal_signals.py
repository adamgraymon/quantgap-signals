"""
QUANTGAP & PHYSICAL MACRO ENGINE (100% LEGAL PUBLIC DOMAIN DATA PIPELINE)
=========================================================================
Diseñado para correr GRATIS en GitHub Actions (Cron diario + miercoles EIA)
sin depender de Yahoo Finance (yfinance) ni de APIs pagas para su núcleo v1.

FUENTES 100% DOMINIO PUBLICO / REDISTRIBUCION COMERCIAL PERMITIDA:
  1. U.S. Energy Information Administration (EIA.gov - Public Domain):
     - Tapas de Cushing (W_EPC0_SAX_YCUOK_MBBL)
     - Barcos VLCC Llegando/Saliendo (WCRIMUS2, WCREXUS2) & Golfo PADD 3 (WCESTP31)
     - Spot Diario WTI (RWTC), Brent (RBRTE), Gasolina RBOB (EER_EPMRU) y Gas Natural (RNGWHHD)
     - Gasolina Retail en Bombas (EMM_EPM0) y Jet Fuel Vuelos/Precio (WKJUPUS2, EER_EPJK)
     - Inventarios Subterraneos de Gas Natural (NW2_EPG0_SWO_R48_BCF)
  2. U.S. SEC EDGAR Official API (data.sec.gov - Public Domain):
     - Formularios 4 recientes (Insiders 48h) en Defensa/IA/Energia
  3. Crypto Public Perpetual APIs (Binance / Hyperliquid - Public Market Feeds):
     - Arbitraje Cash & Carry (Funding Rate anualizado en BTC)

Genera un snapshot determinista compacto (<25 KB) con hash SHA-256 listo para ser
servido en <10ms por un MCP Server / x402 en ProofMarket o verificado por VERITAS-8183.
"""

import urllib.request
import io
import json
import hashlib
import os
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from verify_15y_backtest import run_pair_backtest

USER_AGENT_SEC = "AdamGraymonQuantLab/1.0 (contact@adamgraymon.dev)"
USER_AGENT_WEB = "Mozilla/5.0 (compatible; AdamGraymonQuantLab/1.0; +https://github.com/adamgraymon/quantgap-signals)"

def fetch_eia_xls(url, col_name):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT_WEB})
    raw = urllib.request.urlopen(req, timeout=25).read()
    xl = pd.ExcelFile(io.BytesIO(raw))
    df = xl.parse("Data 1", skiprows=2)
    df.columns = ["Date", col_name]
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df[col_name] = pd.to_numeric(df[col_name], errors="coerce")
    return df.dropna().sort_values("Date").reset_index(drop=True)

def compute_pair_zscore(df_a, col_a, df_b, col_b, window=60):
    m = pd.merge(df_a, df_b, on="Date", how="inner").sort_values("Date").reset_index(drop=True)
    m = m[(m[col_a] > 0.1) & (m[col_b] > 0.1)]
    m["ratio"] = np.log(m[col_a] / m[col_b])
    m["ma"] = m["ratio"].rolling(window).mean()
    m["std"] = m["ratio"].rolling(window).std()
    m["z"] = (m["ratio"] - m["ma"]) / m["std"]
    m = m.dropna().reset_index(drop=True)
    last = m.iloc[-1]
    return {
        "as_of_date": last["Date"].strftime("%Y-%m-%d"),
        "price_a": round(float(last[col_a]), 3),
        "price_b": round(float(last[col_b]), 3),
        "raw_spread": round(float(last[col_a] - last[col_b]), 3),
        "zscore_60d": round(float(last["z"]), 3),
        "regime": (
            "EXTREME_HIGH_A_VS_B" if last["z"] >= 1.8 else
            "EXTREME_LOW_A_VS_B" if last["z"] <= -1.8 else
            "WATCH_ZONE" if abs(last["z"]) >= 1.3 else
            "NEUTRAL"
        )
    }

def parse_sec_form4_xml(cik_int, accession, primary_doc):
    """Downloads and parses official SEC Form 4 XML to separate Open-Market Purchases (Code P) vs Sales (Code S)."""
    acc_nodash = accession.replace("-", "")
    # Primary doc sometimes includes XSLT stylesheet prefix like 'xslF345X05/form4.xml'; strip folder to get raw XML
    raw_xml_name = primary_doc.split("/")[-1]
    xml_url = f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_nodash}/{raw_xml_name}"
    req = urllib.request.Request(xml_url, headers={"User-Agent": USER_AGENT_SEC})
    xml_bytes = urllib.request.urlopen(req, timeout=15).read()
    root = ET.fromstring(xml_bytes)

    owner_el = root.find(".//reportingOwner/reportingOwnerId/rptOwnerName")
    owner = owner_el.text.strip() if owner_el is not None and owner_el.text else "Insider"
    title_el = root.find(".//reportingOwner/reportingOwnerRelationship/officerTitle")
    is_dir_el = root.find(".//reportingOwner/reportingOwnerRelationship/isDirector")
    role = title_el.text.strip() if title_el is not None and title_el.text else ("Director" if (is_dir_el is not None and is_dir_el.text in ("1", "true")) else "Insider")

    buys_usd = 0.0
    sells_usd = 0.0
    buy_shares = 0.0
    sell_shares = 0.0
    tx_date = None

    for tx in root.findall(".//nonDerivativeTransaction"):
        code_el = tx.find(".//transactionCoding/transactionCode")
        if code_el is None or not code_el.text:
            continue
        code = code_el.text.strip().upper()
        dt_el = tx.find(".//transactionDate/value")
        if dt_el is not None and dt_el.text:
            tx_date = dt_el.text.strip()
        sh_el = tx.find(".//transactionAmounts/transactionShares/value")
        pr_el = tx.find(".//transactionAmounts/transactionPricePerShare/value")
        try:
            sh = float(sh_el.text) if sh_el is not None and sh_el.text else 0.0
            pr = float(pr_el.text) if pr_el is not None and pr_el.text else 0.0
        except ValueError:
            sh, pr = 0.0, 0.0

        if code == "P":  # Open-market Purchase (real pocket money!)
            buys_usd += sh * pr
            buy_shares += sh
        elif code == "S":  # Open-market Sale
            sells_usd += sh * pr
            sell_shares += sh

    return {
        "owner": owner,
        "role": role,
        "tx_date": tx_date,
        "buy_usd": round(buys_usd, 2),
        "sell_usd": round(sells_usd, 2),
        "buy_shares": int(buy_shares),
        "sell_shares": int(sell_shares)
    }

def fetch_sec_form4_counts(cik_map):
    out = []
    cutoff = (datetime.now(timezone.utc) - pd.Timedelta(days=14)).strftime("%Y-%m-%d")
    for ticker, cik in cik_map.items():
        try:
            url = f"https://data.sec.gov/submissions/CIK{cik}.json"
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT_SEC})
            data = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8"))
            rec = data["filings"]["recent"]
            recent_indices = [
                i for i in range(len(rec["form"]))
                if rec["form"][i] == "4" and rec["filingDate"][i] >= cutoff
            ][:8]  # inspect up to 8 most recent Form 4 XMLs per ticker

            cik_int = int(cik)
            total_buy_usd = 0.0
            total_sell_usd = 0.0
            open_market_buys = []
            open_market_sells = []

            for i in recent_indices:
                try:
                    time.sleep(0.15)  # Respect SEC EDGAR 10 req/sec fair access policy
                    parsed = parse_sec_form4_xml(cik_int, rec["accessionNumber"][i], rec["primaryDocument"][i])
                    if parsed["buy_usd"] > 0:
                        total_buy_usd += parsed["buy_usd"]
                        open_market_buys.append({
                            "filing_date": rec["filingDate"][i],
                            "owner": parsed["owner"],
                            "role": parsed["role"],
                            "usd": parsed["buy_usd"],
                            "shares": parsed["buy_shares"]
                        })
                    if parsed["sell_usd"] > 0:
                        total_sell_usd += parsed["sell_usd"]
                        open_market_sells.append({
                            "filing_date": rec["filingDate"][i],
                            "owner": parsed["owner"],
                            "role": parsed["role"],
                            "usd": parsed["sell_usd"]
                        })
                except Exception:
                    continue

            signal = (
                "INSIDER_OPEN_MARKET_BUY" if total_buy_usd >= 100000 and total_buy_usd > total_sell_usd else
                "MIXED_WHALE_BUY_AND_EXEC_SELL" if total_buy_usd >= 100000 and total_sell_usd > 0 else
                "INSIDER_SELLING_ONLY" if total_sell_usd > 0 and total_buy_usd == 0 else
                "NEUTRAL"
            )
            out.append({
                "ticker": ticker,
                "cik": cik,
                "entity": data.get("name", ticker),
                "form4_count_14d": len(recent_indices),
                "open_market_buys_usd_14d": round(total_buy_usd, 2),
                "open_market_sells_usd_14d": round(total_sell_usd, 2),
                "signal": signal,
                "notable_buys": open_market_buys[:3]
            })
        except Exception as e:
            out.append({"ticker": ticker, "cik": cik, "error": str(e)})
    return out

def fetch_crypto_funding():
    res = {}
    try:
        req = urllib.request.Request(
            "https://fapi.binance.com/fapi/v1/premiumIndex?symbol=BTCUSDT",
            headers={"User-Agent": USER_AGENT_WEB}
        )
        b = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8"))
        fr8h = float(b["lastFundingRate"])
        res["binance_btc"] = {
            "mark_price": round(float(b["markPrice"]), 2),
            "funding_8h_pct": round(fr8h * 100.0, 4),
            "annualized_apr_pct": round(fr8h * 3 * 365 * 100.0, 2)
        }
    except Exception as e:
        res["binance_btc"] = {"error": str(e)}

    try:
        req = urllib.request.Request(
            "https://api.hyperliquid.xyz/info",
            data=json.dumps({"type": "metaAndAssetCtxs"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": USER_AGENT_WEB}
        )
        hl = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8"))
        ctx = hl[1][0]
        fr1h = float(ctx["funding"])
        res["hyperliquid_btc"] = {
            "mark_price": round(float(ctx["markPx"]), 2),
            "funding_1h_pct": round(fr1h * 100.0, 5),
            "annualized_apr_pct": round(fr1h * 24 * 365 * 100.0, 2)
        }
    except Exception as e:
        res["hyperliquid_btc"] = {"error": str(e)}
    return res

def main():
    print("[1/4] Fetching 100% Public Domain EIA physical energy & tanker series...")
    cush = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/W_EPC0_SAX_YCUOK_MBBLw.xls", "cushing_kbbl")
    imp  = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/WCRIMUS2w.xls", "imports_kbd")
    exp  = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/WCREXUS2w.xls", "exports_kbd")
    gulf = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/WCESTP31w.xls", "gulf_kbbl")
    gasp = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/EMM_EPM0_PTE_NUS_DPGw.xls", "gas_gal")
    jetd = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/WKJUPUS2w.xls", "jet_kbd")
    jetp = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/EER_EPJK_PF4_RGC_DPGw.xls", "jet_gal")
    ngst = fetch_eia_xls("https://www.eia.gov/dnav/ng/hist_xls/NW2_EPG0_SWO_R48_BCFw.xls", "ng_bcf")

    print("[2/4] Fetching 100% Public Domain EIA daily spot prices (WTI, Brent, RBOB Gasoline)...")
    wti_d   = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/RWTCd.xls", "wti")
    brent_d = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls", "brent")
    rbob_d  = fetch_eia_xls("https://www.eia.gov/dnav/pet/hist_xls/EER_EPMRU_PF4_Y35NY_DPGd.xls", "rbob_gal")
    rbob_d["rbob_bbl"] = rbob_d["rbob_gal"] * 42.0

    print("[3/4] Fetching SEC EDGAR Form 4 activity & Crypto Cash-and-Carry funding...")
    sec_ciks = {
        "PLTR": "0001321655",
        "NVDA": "0001045810",
        "LMT":  "0000936468",
        "WMT":  "0000104169",
        "COST": "0000909832"
    }
    sec_activity = fetch_sec_form4_counts(sec_ciks)
    crypto_arb = fetch_crypto_funding()

    print("[4/4] Computing deterministic metrics & SHA-256 verifiable snapshot...")
    cush_mm = round(float(cush["cushing_kbbl"].iloc[-1] / 1000.0), 2)
    cush_4w = round(float((cush["cushing_kbbl"].iloc[-1] - cush["cushing_kbbl"].iloc[-5]) / 1000.0), 2)
    cush_13w = round(float((cush["cushing_kbbl"].iloc[-1] - cush["cushing_kbbl"].iloc[-14]) / 1000.0), 2)
    gulf_4w = round(float((gulf["gulf_kbbl"].iloc[-1] - gulf["gulf_kbbl"].iloc[-5]) / 1000.0), 2)
    imp_4w  = round(float(imp["imports_kbd"].tail(4).mean() / 1000.0), 2)
    exp_4w  = round(float(exp["exports_kbd"].tail(4).mean() / 1000.0), 2)

    gas_now = round(float(gasp["gas_gal"].iloc[-1]), 3)
    gas_13w = round(float(gasp["gas_gal"].iloc[-1] - gasp["gas_gal"].iloc[-14]), 3)
    jetp_13w = round(float((jetp["jet_gal"].iloc[-1] / jetp["jet_gal"].iloc[-14] - 1) * 100.0), 2)
    jetd_yoy = round(float((jetd["jet_kbd"].tail(4).mean() / jetd["jet_kbd"].iloc[-56:-52].mean() - 1) * 100.0), 2)

    ng_now = int(ngst["ng_bcf"].iloc[-1])
    ng_5y_avg = int(ngst["ng_bcf"].tail(260).mean())

    brent_wti_gap = compute_pair_zscore(brent_d, "brent", wti_d, "wti", window=60)
    rbob_wti_gap  = compute_pair_zscore(rbob_d[["Date", "rbob_bbl"]], "rbob_bbl", wti_d, "wti", window=60)
    brent_wti_bt  = run_pair_backtest(brent_d, "brent", wti_d, "wti", start_date="2011-01-01", window=60)
    rbob_wti_bt   = run_pair_backtest(rbob_d[["Date", "rbob_bbl"]], "rbob_bbl", wti_d, "wti", start_date="2011-01-01", window=60)

    now_utc = datetime.now(timezone.utc)
    commit_id = f"qg-{now_utc.strftime('%Y%m%d-%H%M')}"

    payload = {
        "schema_version": "quantgap-physical-v1.1",
        "commit_id": commit_id,
        "generated_at_utc": now_utc.isoformat(),
        "data_licensing": "100% Commercial-Safe Public Domain (U.S. EIA + U.S. SEC EDGAR + Public Crypto Feeds)",
        "disclaimer": "Deterministic statistical & physical telemetry for quantitative research. Not personalized investment advice.",
        "risk_context": {
            "brent_wti_net_sharpe_15y": brent_wti_bt["net"]["sharpe_ratio"],
            "brent_wti_net_max_drawdown_pct": brent_wti_bt["net"]["max_drawdown_pct"],
            "brent_wti_net_profit_factor": brent_wti_bt["net"]["profit_factor"],
            "rbob_wti_net_sharpe_15y": rbob_wti_bt["net"]["sharpe_ratio"],
            "rbob_wti_net_max_drawdown_pct": rbob_wti_bt["net"]["max_drawdown_pct"],
            "rbob_wti_net_profit_factor": rbob_wti_bt["net"]["profit_factor"],
            "cost_assumptions": brent_wti_bt["cost_assumptions"],
        },
        "physical_energy_and_tankers": {
            "eia_report_date": cush["Date"].iloc[-1].strftime("%Y-%m-%d"),
            "cushing_ok_stocks_mmbbl": cush_mm,
            "cushing_utilization_pct": round((cush_mm / 78.0) * 100.0, 1),
            "cushing_estimated_roof_shadow_pct": round(100.0 - (cush_mm / 78.0) * 100.0, 1),
            "cushing_flow_4w_mmbbl": cush_4w,
            "cushing_flow_13w_mmbbl": cush_13w,
            "gulf_padd3_flow_4w_mmbbl": gulf_4w,
            "tanker_vlcc_arrivals_4w_mmbpd": imp_4w,
            "tanker_vlcc_departures_4w_mmbpd": exp_4w,
            "natgas_underground_storage_bcf": ng_now,
            "natgas_vs_5y_mean_bcf": ng_now - ng_5y_avg
        },
        "physical_consumer_and_aviation": {
            "us_retail_gasoline_usd_gal": gas_now,
            "us_retail_gasoline_chg_13w_usd": gas_13w,
            "retail_pocket_relief_active": bool(gas_13w <= -0.35),
            "jet_fuel_price_chg_13w_pct": jetp_13w,
            "jet_fuel_flight_demand_yoy_pct": jetd_yoy,
            "aviation_tailwind_active": bool(jetp_13w <= -10.0 and jetd_yoy > 0)
        },
        "verified_statistical_arbitrage_gaps": {
            "brent_vs_wti_spread": {
                "reproducible_eia_15y_backtest": {
                    "period": f"{brent_wti_bt['period_start']}..{brent_wti_bt['period_end']}",
                    "total_trades": brent_wti_bt["total_trades"],
                    "win_rate_pct": brent_wti_bt["win_rate_pct"],
                    "profit_factor": brent_wti_bt["profit_factor"],
                    "net_win_rate_pct": brent_wti_bt["net"]["win_rate_pct"],
                    "net_profit_factor": brent_wti_bt["net"]["profit_factor"],
                    "net_cagr_pct": brent_wti_bt["net"]["cagr_pct"],
                    "net_sharpe_ratio": brent_wti_bt["net"]["sharpe_ratio"],
                    "net_max_drawdown_pct": brent_wti_bt["net"]["max_drawdown_pct"],
                    "cost_assumptions": brent_wti_bt["cost_assumptions"],
                    "avg_hold_trading_days": brent_wti_bt["avg_hold_trading_days"],
                    "reproduce_cmd": "python verify_15y_backtest.py --format table"
                },
                **brent_wti_gap
            },
            "rbob_gasoline_vs_wti_crack": {
                "reproducible_eia_15y_backtest": {
                    "period": f"{rbob_wti_bt['period_start']}..{rbob_wti_bt['period_end']}",
                    "total_trades": rbob_wti_bt["total_trades"],
                    "win_rate_pct": rbob_wti_bt["win_rate_pct"],
                    "profit_factor": rbob_wti_bt["profit_factor"],
                    "net_win_rate_pct": rbob_wti_bt["net"]["win_rate_pct"],
                    "net_profit_factor": rbob_wti_bt["net"]["profit_factor"],
                    "net_cagr_pct": rbob_wti_bt["net"]["cagr_pct"],
                    "net_sharpe_ratio": rbob_wti_bt["net"]["sharpe_ratio"],
                    "net_max_drawdown_pct": rbob_wti_bt["net"]["max_drawdown_pct"],
                    "cost_assumptions": rbob_wti_bt["cost_assumptions"],
                    "avg_hold_trading_days": rbob_wti_bt["avg_hold_trading_days"],
                    "reproduce_cmd": "python verify_15y_backtest.py --format table"
                },
                **rbob_wti_gap
            }
        },
        "crypto_cash_and_carry_arbitrage": crypto_arb,
        "sec_edgar_form4_pulse_14d": sec_activity
    }

    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()

    output_doc = {
        "integrity": {
            "sha256": digest,
            "algorithm": "SHA-256 (Canonical JSON)"
        },
        "telemetry": payload
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))

    # 1. Save FULL unredacted payload strictly locally (gitignored) & push to encrypted ProofMarket Redis vault
    private_path = os.path.join(out_dir, "signals_private_full.json")
    with open(private_path, "w", encoding="utf-8") as f:
        json.dump(output_doc, f, indent=2)

    owner_key = os.environ.get("QUANTGAP_OWNER_KEY", "").strip()
    ingest_url = os.environ.get(
        "PROOFMARKET_VAULT_INGEST_URL",
        "https://proofmarket-z9dq.onrender.com/api/quantgap/vault-ingest"
    ).strip()
    if owner_key and ingest_url:
        try:
            body = json.dumps(output_doc).encode("utf-8")
            req = urllib.request.Request(
                ingest_url,
                data=body,
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "x-store-owner-key": owner_key,
                    "User-Agent": USER_AGENT_WEB,
                },
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                print("Encrypted Vault Ingest:", resp.status, resp.read().decode("utf-8", errors="ignore"))
        except Exception as e:
            print(f"[WARN] Encrypted vault ingest failed (will retry next run): {e}")

    # 2. Write STRICTLY REDACTED public teaser to signals_latest.json (zero paid secrets in public GitHub)
    redacted_payload = {
        "schema_version": payload["schema_version"],
        "commit_id": payload["commit_id"],
        "generated_at_utc": payload["generated_at_utc"],
        "data_licensing": payload["data_licensing"],
        "disclaimer": payload["disclaimer"],
        "risk_context": payload["risk_context"],
        "access_notice": "FULL_UNREDACTED_SNAPSHOT_SEALED_IN_PROOFMARKET_AES256_VAULT — Unlock via Base Mainnet x402 USDC ($0.05 1-Gap | $0.15 5-Gap Key | $0.30 25-Gap 24h Key) at https://proofmarket-z9dq.onrender.com/@quantgap",
        "physical_energy_and_tankers": {
            "eia_report_date": payload["physical_energy_and_tankers"]["eia_report_date"],
            "cushing_utilization_pct": payload["physical_energy_and_tankers"]["cushing_utilization_pct"],
            "cushing_estimated_roof_shadow_pct": payload["physical_energy_and_tankers"]["cushing_estimated_roof_shadow_pct"],
            "vlcc_tankers_padd3_natgas_and_exact_barrels": "LOCKED_IN_ENCRYPTED_X402_VAULT_0.05_USDC",
        },
        "physical_consumer_and_aviation": {
            "retail_pocket_relief_active": payload["physical_consumer_and_aviation"]["retail_pocket_relief_active"],
            "aviation_tailwind_active": payload["physical_consumer_and_aviation"]["aviation_tailwind_active"],
            "exact_fuel_prices_and_yoy_demand": "LOCKED_IN_ENCRYPTED_X402_VAULT_0.05_USDC",
        },
        "verified_statistical_arbitrage_gaps": {
            "brent_vs_wti_spread": {
                "reproducible_eia_15y_backtest": payload["verified_statistical_arbitrage_gaps"]["brent_vs_wti_spread"]["reproducible_eia_15y_backtest"],
                "as_of_date": payload["verified_statistical_arbitrage_gaps"]["brent_vs_wti_spread"]["as_of_date"],
                "regime": payload["verified_statistical_arbitrage_gaps"]["brent_vs_wti_spread"]["regime"],
                "exact_spot_prices_and_spread": "LOCKED_IN_ENCRYPTED_X402_VAULT_0.05_USDC",
            },
            "rbob_gasoline_vs_wti_crack": {
                "reproducible_eia_15y_backtest": payload["verified_statistical_arbitrage_gaps"]["rbob_gasoline_vs_wti_crack"]["reproducible_eia_15y_backtest"],
                "as_of_date": payload["verified_statistical_arbitrage_gaps"]["rbob_gasoline_vs_wti_crack"]["as_of_date"],
                "regime": payload["verified_statistical_arbitrage_gaps"]["rbob_gasoline_vs_wti_crack"]["regime"],
                "exact_spot_prices_and_spread": "LOCKED_IN_ENCRYPTED_X402_VAULT_0.05_USDC",
            },
        },
        "sec_edgar_form4_pulse_14d": [
            {
                "sector_signal": item.get("signal", "UNKNOWN"),
                "form4_count_14d": item.get("form4_count_14d", 0),
                "open_market_cash_buy_detected": float(item.get("open_market_buys_usd_14d", 0) or 0) >= 100000,
                "ticker_insider_names_and_exact_usd": "LOCKED_IN_ENCRYPTED_X402_VAULT_0.05_USDC",
            }
            for item in payload["sec_edgar_form4_pulse_14d"]
        ],
    }

    public_teaser_doc = {
        "integrity": {
            "full_vault_sha256": digest,
            "sha256": digest,
            "algorithm": "SHA-256 (Canonical Full Vault JSON)",
        },
        "tier": "PUBLIC_REDACTED_TEASER",
        "unlock": {
            "storefront": "https://proofmarket-z9dq.onrender.com/@quantgap",
            "mcpEndpoint": "https://proofmarket-z9dq.onrender.com/s/quantgap/mcp",
            "x402Fulfill": "https://proofmarket-z9dq.onrender.com/api/x402/fulfill",
            "pricingUsdc": {"singleGap": 0.05, "pack5GapsKey24h": 0.15, "pack25GapsKey24h": 0.30},
        },
        "telemetry": redacted_payload,
    }

    out_path = os.path.join(out_dir, "signals_latest.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(public_teaser_doc, f, indent=2)

    # 3. Append tamper-evident SHA-256 commitment row to LIVE_LOG.md (out-of-sample public audit trail)
    live_log_path = os.path.join(out_dir, "LIVE_LOG.md")
    live_log_header = (
        "# QuantGap Live Out-of-Sample Commitment Log (`SHA-256`)\n\n"
        "Every daily scheduled GitHub Actions run appends the canonical `SHA-256` digest of the full unredacted snapshot\n"
        "**before** the trading horizon expires. Zero live tickers or spot prices are leaked here before expiration.\n\n"
        "- **Full Horizon-Aware Commit-Reveal Archive (expired signals revealed free):** "
        "https://proofmarket-z9dq.onrender.com/api/quantgap/hall-of-proof\n"
        "- **Verification rule:** `sha256(json.dumps(telemetry, sort_keys=True, separators=(',', ':')))`.\n\n"
        "| UTC Timestamp | Commit ID | EIA Date | Cushing Util | Brent/WTI Regime | RBOB/WTI Regime | SEC Buy Flag | Full Vault SHA-256 |\n"
        "| :--- | :--- | :--- | :---: | :--- | :--- | :---: | :--- |\n"
    )
    if not os.path.exists(live_log_path):
        with open(live_log_path, "w", encoding="utf-8") as lf:
            lf.write(live_log_header)

    sec_buy_flag = "YES" if any(
        float(item.get("open_market_buys_usd_14d", 0) or 0) >= 100000
        for item in payload["sec_edgar_form4_pulse_14d"]
    ) else "NO"
    log_row = (
        f"| `{now_utc.strftime('%Y-%m-%d %H:%M')}Z` "
        f"| `{commit_id}` "
        f"| `{payload['physical_energy_and_tankers']['eia_report_date']}` "
        f"| `{payload['physical_energy_and_tankers']['cushing_utilization_pct']}%` "
        f"| `{brent_wti_gap['regime']}` "
        f"| `{rbob_wti_gap['regime']}` "
        f"| `{sec_buy_flag}` "
        f"| `{digest}` |\n"
    )
    existing_log = open(live_log_path, "r", encoding="utf-8").read()
    if digest not in existing_log:
        with open(live_log_path, "a", encoding="utf-8") as lf:
            lf.write(log_row)

    print(f"\nOK! Full snapshot guardado localmente (gitignored) en: {private_path}")
    print(f"OK! Teaser publico estrictamente redactado guardado en: {out_path}")
    print(f"OK! Out-of-sample SHA-256 log actualizado en: {live_log_path}")
    print(f"Full Vault SHA-256 Digest: {digest}")

if __name__ == "__main__":
    main()
