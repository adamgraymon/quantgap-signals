"""
QUANTGAP PUBLIC OPEN-CORE LOG SYNCHRONIZER (Zero Secrets — Zero Proprietary Alpha)
==================================================================================
Fetches the strictly redacted public teaser from ProofMarket (`GET /api/quantgap/pulse`),
updates `signals_latest.json`, and appends the tamper-evident T=0 `SHA-256` commitment
of the sealed private-vault snapshot to `LIVE_LOG.md`.

Proprietary multi-ocean scoring, 18-ticker C-Suite SEC XML weighting, and vol-gated
spread generation run exclusively inside the private engine (`quantgap-engine-private`)
and are sealed inside ProofMarket's AES-256-GCM Redis vault behind Base Mainnet x402 USDC.
"""

import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone

PULSE_URL = os.environ.get(
    "QUANTGAP_PUBLIC_PULSE_URL",
    "https://proofmarket-z9dq.onrender.com/api/quantgap/pulse?refresh=true",
).strip()
USER_AGENT = "QuantGap-Public-LogSync/2.0 (+https://github.com/adamgraymon/quantgap-signals)"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$", re.IGNORECASE)


def main() -> int:
    print(f"[1/3] Fetching strictly redacted public pulse from {PULSE_URL}...")
    req = urllib.request.Request(PULSE_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=25) as resp:
        pulse = json.loads(resp.read().decode("utf-8"))

    if not pulse.get("ok"):
        raise RuntimeError(f"Public pulse returned ok=false: {pulse}")

    digest = (pulse.get("canonicalSha256") or "").strip().lower()
    if not SHA256_RE.match(digest):
        raise RuntimeError(f"Invalid canonicalSha256 in public pulse: {digest!r}")

    commit_id = pulse.get("commitId") or f"qg-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M')}"
    generated_at = pulse.get("generatedAtUtc") or datetime.now(timezone.utc).isoformat()
    cushing = pulse.get("cushingAndRetailLivePulse") or {}
    regime = pulse.get("regimeSummary") or {}
    spreads = pulse.get("reproducible15ySpreads") or {}
    brent = spreads.get("brentVsWti") or {}
    rbob = spreads.get("rbobGasolineVsWtiCrack") or {}
    sec_flags = pulse.get("secForm4SignalFlags14d") or []

    # Strictly redacted public teaser document (zero tickers, zero spot prices, zero proprietary scores)
    public_teaser_doc = {
        "integrity": {
            "full_vault_sha256": digest,
            "sha256": digest,
            "algorithm": "SHA-256 (Canonical Full Vault JSON)",
        },
        "tier": "PUBLIC_OPEN_CORE_REDACTED_TEASER",
        "architecture": {
            "model": "OPEN_CORE_VERIFIABLE_ALPHA",
            "publicAuditSurface": ["verify_15y_backtest.py", "verify_snapshot.py", "LIVE_LOG.md"],
            "proprietaryAlphaVault": "AES-256-GCM encrypted ProofMarket vault (unlocked via Base Mainnet x402 USDC)",
        },
        "unlock": {
            "storefront": "https://proofmarket-z9dq.onrender.com/@quantgap",
            "mcpEndpoint": "https://proofmarket-z9dq.onrender.com/s/quantgap/mcp",
            "a2aEndpoint": "https://proofmarket-z9dq.onrender.com/s/quantgap/a2a",
            "x402Fulfill": "https://proofmarket-z9dq.onrender.com/api/x402/fulfill",
            "pricingUsdc": {"singleGap": 0.05, "pack5GapsKey24h": 0.15, "pack25GapsKey24h": 0.30},
        },
        "telemetry": {
            "schema_version": pulse.get("schemaVersion", "quantgap-alpha-v2.0"),
            "commit_id": commit_id,
            "generated_at_utc": generated_at,
            "data_licensing": pulse.get("dataLicensing"),
            "disclaimer": pulse.get("disclaimer"),
            "regime_summary": {
                "overall_status": regime.get("overallStatus"),
                "proprietary_alpha_tier": regime.get("proprietaryAlphaTier"),
                "brent_wti_spread": regime.get("brentWtiSpread"),
                "rbob_wti_crack": regime.get("rbobWtiCrack"),
                "cushing_utilization_pct": regime.get("cushingUtilizationPct"),
                "sec_insiders": regime.get("secInsiders"),
            },
            "physical_energy_and_tankers": {
                "eia_report_date": cushing.get("eiaReportDate"),
                "cushing_utilization_pct": cushing.get("cushingUtilizationPct"),
                "cushing_estimated_roof_shadow_pct": cushing.get("cushingEstimatedRoofShadowPct"),
                "vlcc_tankers_padd3_natgas_and_exact_barrels": "LOCKED_IN_ENCRYPTED_X402_VAULT_0.05_USDC",
            },
            "verified_statistical_arbitrage_gaps": {
                "brent_vs_wti_spread": {
                    "as_of_date": brent.get("asOfDate"),
                    "regime": brent.get("regime"),
                    "eia_15y_backtest": brent.get("eia15yBacktest"),
                    "exact_spot_prices_vol_gate_and_direction": "LOCKED_IN_ENCRYPTED_X402_VAULT_0.05_USDC",
                },
                "rbob_gasoline_vs_wti_crack": {
                    "as_of_date": rbob.get("asOfDate"),
                    "regime": rbob.get("regime"),
                    "eia_15y_backtest": rbob.get("eia15yBacktest"),
                    "exact_spot_prices_vol_gate_and_direction": "LOCKED_IN_ENCRYPTED_X402_VAULT_0.05_USDC",
                },
            },
            "sec_edgar_form4_pulse_14d": [
                {
                    "sector": item.get("sector", "REDACTED_IN_FREE_TIER"),
                    "form4_count_14d": item.get("form4Count14d", 0),
                    "signal": item.get("signal", "UNKNOWN"),
                    "open_market_cash_buy_detected": bool(item.get("openMarketCashBuyDetected")),
                    "ticker_insider_names_and_exact_usd": "LOCKED_IN_ENCRYPTED_X402_VAULT_0.05_USDC",
                }
                for item in sec_flags
            ],
        },
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    teaser_path = os.path.join(out_dir, "signals_latest.json")
    with open(teaser_path, "w", encoding="utf-8") as f:
        json.dump(public_teaser_doc, f, indent=2)
    print(f"[2/3] Updated strictly redacted public teaser: {teaser_path}")

    live_log_path = os.path.join(out_dir, "LIVE_LOG.md")
    if not os.path.exists(live_log_path):
        header = (
            "# QuantGap Live Out-of-Sample Commitment Log (`SHA-256`)\n\n"
            "Every scheduled run appends the canonical `SHA-256` digest of the full sealed private-vault snapshot\n"
            "**before** the trading horizon expires. Zero live tickers, spot prices, or proprietary alpha scores are leaked here.\n\n"
            "- **Full Horizon-Aware Commit-Reveal Archive (expired signals revealed free):** "
            "https://proofmarket-z9dq.onrender.com/api/quantgap/hall-of-proof\n"
            "- **Local Verification Tool:** `python verify_snapshot.py --file <unlocked_snapshot.json>`\n\n"
            "| UTC Timestamp | Commit ID | EIA Date | Cushing Util | Brent/WTI Regime | RBOB/WTI Regime | SEC Buy Flag | Full Vault SHA-256 |\n"
            "| :--- | :--- | :--- | :---: | :--- | :--- | :---: | :--- |\n"
        )
        with open(live_log_path, "w", encoding="utf-8") as lf:
            lf.write(header)

    existing_log = open(live_log_path, "r", encoding="utf-8").read()
    if digest not in existing_log:
        ts_clean = generated_at[:16].replace("T", " ") + "Z"
        sec_buy_flag = "YES" if any(bool(i.get("openMarketCashBuyDetected")) for i in sec_flags) else "NO"
        row = (
            f"| `{ts_clean}` "
            f"| `{commit_id}` "
            f"| `{cushing.get('eiaReportDate') or 'N/A'}` "
            f"| `{cushing.get('cushingUtilizationPct')}%` "
            f"| `{brent.get('regime') or 'N/A'}` "
            f"| `{rbob.get('regime') or 'N/A'}` "
            f"| `{sec_buy_flag}` "
            f"| `{digest}` |\n"
        )
        with open(live_log_path, "a", encoding="utf-8") as lf:
            lf.write(row)
        print(f"[3/3] Appended new SHA-256 commitment row to LIVE_LOG.md: {digest[:16]}...")
    else:
        print(f"[3/3] SHA-256 {digest[:16]}... already recorded in LIVE_LOG.md (idempotent skip).")

    return 0


if __name__ == "__main__":
    sys.exit(main())
