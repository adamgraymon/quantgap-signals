# QuantGap Signals — Deterministic Macro Energy, SEC Form 4 & Perp Funding MCP Server

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Data: Public Domain](https://img.shields.io/badge/Data-100%25_Public_Domain_(EIA_%2B_SEC_EDGAR)-10b981)](./build_legal_signals.py)
[![MCP Registry](https://img.shields.io/badge/MCP_Registry-io.github.adamgraymon%2Fquantgap--signals-38bdf8)](https://proofmarket-z9dq.onrender.com/@quantgap)

Deterministic macro energy (U.S. EIA Cushing, Brent/WTI, RBOB/WTI, VLCC flows), U.S. SEC EDGAR Form 4 open-market insider XML filings, and live crypto perpetual funding telemetry served over **remote HTTP MCP** (`0` local install) with canonical `SHA-256` payload commitments and optional **Base Mainnet `x402` USDC** settlement (`$0.05 USDC` per unlocked snapshot).

---

## 10-Second Quickstart (Zero Install, Zero API Keys)

### Claude Code
```bash
claude mcp add --transport http quantgap-signals https://proofmarket-z9dq.onrender.com/s/quantgap/mcp
```

### Cursor / Windsurf / Claude Desktop (`mcpServers`)
```json
{
  "mcpServers": {
    "quantgap-signals": {
      "url": "https://proofmarket-z9dq.onrender.com/s/quantgap/mcp"
    }
  }
}
```

### Inspect Live Free Telemetry via `curl` (No Wallet Needed)
```bash
curl -s https://proofmarket-z9dq.onrender.com/api/quantgap/pulse | jq .
```

---

## Why Deterministic MCP Telemetry?
- **No LLM arithmetic hallucinations:** Parsing 10+ U.S. EIA `.xls` workbooks, SEC Form 4 XML filings, and 60-day rolling log-ratio Z-Scores inside an LLM context burns `25,000+` tokens and produces inconsistent math. QuantGap runs deterministically in Python (`build_legal_signals.py`) and serves structured JSON in `< 20 ms`.
- **Canonical `SHA-256` verification:** Every payload is hashed over canonical sorted JSON (`json.dumps(telemetry, sort_keys=True, separators=(",", ":"))`) so any consumer can independently verify integrity.
- **100% commercial-safe public-domain core:** Built strictly on official U.S. EIA (`eia.gov`), U.S. SEC EDGAR (`data.sec.gov`), and public crypto exchange market endpoints (zero Yahoo Finance, zero scraped paywalls).

---

## Tools & Endpoints (Free vs. `$0.05 USDC` x402 on Base)

| Tool / Endpoint | Cost | What It Returns |
| :--- | :---: | :--- |
| `get_quantgap_live_pulse_free` · `GET /api/quantgap/pulse` | **Free (`0 USDC`)** | Live data freshness, categorical regime flags (Cushing utilization, Brent/WTI & RBOB/WTI Z-Score regimes, SEC Form 4 activity flags), net backtest risk context, and canonical `SHA-256`. |
| `detect_live_market_gap_alert_free` · `GET /api/quantgap/gap-radar` | **Free (`0 USDC`)** | Real-time 4-Ocean blind gap magnitudes (Crypto, Energy/CFTC, SEC Insiders, Macro Treasuries) with tickers/identities redacted prior to payment. |
| `get_quantgap_hall_of_proof_free` · `GET /api/quantgap/hall-of-proof` | **Free (`0 USDC`)** | Horizon-aware Commit-Reveal archive: past signals sealed at `T=0` with `SHA-256` + `AES-256-GCM` and revealed free once their trading horizon expires (`24h` Crypto · `21d` SEC · `30d` Energy · `45d` Macro). |
| `buy_quantgap_physical_macro_snapshot` · `POST /api/x402/fulfill` | **`$0.05 USDC`** (`$0.15` 5-pack · `$0.30` 25-pack) | Full unredacted payload: exact 60d Z-Scores, spot prices & spreads, SEC Form 4 insider names/roles/USD amounts, VLCC tanker flows, Jet Fuel & NatGas, and per-exchange crypto funding APRs. |

---

## Reproducible 15-Year Quantitative Evidence — Gross vs. Net (`2011–2026`)

Do not trust summary tables — reproduce both spreads locally in 10 seconds directly from official U.S. EIA daily spot `.xls` files using **`python verify_15y_backtest.py --format table`**:

*Default execution friction model: `5.0 bps` commission + `5.0 bps` slippage per side (`20.0 bps` round-trip on the 50/50 spread) + `2.0%/yr` annualized futures roll drag, computed on a **daily mark-to-market equity curve** (`2011-03-30` to `2026-12-08`).*

| Spread (U.S. EIA Official Daily Spot · 60d log-ratio, `\|Z\| >= 2.0`, stop `4.0`, max `40d`) | Trades | Avg Hold | Win Rate (Gross / **Net**) | Profit Factor (Gross / **Net**) | CAGR (Gross / **Net**) | Sharpe Daily MTM (Gross / **Net**) | Max Drawdown Daily MTM (Gross / **Net**) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Brent vs. WTI** (`RBRTE` / `RWTC`) | `96` | `16.7d` | `82.3%` / **`80.2%`** | `5.65` / **`4.28`** | `12.24%` / **`10.00%`** | `0.93` / **`0.78`** | `-12.28%` / **`-17.06%`** |
| **RBOB Gasoline vs. WTI Crack** (`EER_EPMRU*42` / `RWTC`) | `85` | `19.9d` | `81.2%` / **`81.2%`** | `5.74` / **`4.73`** | `17.60%` / **`15.36%`** | `1.14` / **`1.02`** | `-11.97%` / **`-13.69%`** |

### Reproduce Locally with Custom Friction Assumptions (Python 3.12)
```bash
pip install pandas numpy xlrd

# Gross vs. Net table (customize fee, slippage, and annual roll drag)
python verify_15y_backtest.py --format table --fee-bps 5 --slippage-bps 5 --roll-cost-annual 0.02

# JSON output for programmatic verification
python verify_15y_backtest.py --format json
```

---

## Live Out-of-Sample Audit Trail (`LIVE_LOG.md` & Commit-Reveal Hall of Proof)

Backtests can always be questioned for hindsight bias; out-of-sample timestamps cannot.
- **[`LIVE_LOG.md`](./LIVE_LOG.md):** Appended automatically by GitHub Actions on every scheduled run with the UTC timestamp, `commit_id`, regime flags, and full-vault `SHA-256` commitment.
- **[Commit-Reveal Hall of Proof](https://proofmarket-z9dq.onrender.com/api/quantgap/hall-of-proof):** Live API storing `SHA-256` commitments at `T=0` and automatically revealing expired signals free so anyone can audit both hits and misses.

---

## Known Limitations & Honest Architecture Disclosures

1. **Same-operator verification stack:** Both `quantgap-signals`, the storefront (`ProofMarket`), and the verification/settlement layer (**VERITAS-8183 / `Own_adam`**) are built in-house under `adamgraymon` (MIT open-source). VERITAS-8183 is an **automated in-house verification and settlement layer**, not an unaffiliated third-party auditing firm.
2. **Spot series vs. live futures execution:** `verify_15y_backtest.py` uses official U.S. EIA daily spot series with modeled commission, slippage, and `2.0%/yr` roll drag. Live futures execution can experience wider spreads, margin calls, or contango/backwardation shifts that differ from a constant roll-drag assumption.
3. **Centralized API delivery:** While `x402` USDC settlement and `ERC-8183` escrow execute on Base Mainnet, the HTTP MCP server runs on Render. Do not send private API keys or sensitive prompts over remote MCP sessions, and use a small secondary wallet for Web3 testing.
4. **Live Base Mainnet verification proofs (operator self-funded test wallets, Dec 9, 2026):** End-to-end `x402` USDC + `ERC-8021` (`bc_iwegq84q`) + `409` anti-replay ([`0x76d5ac...`](https://basescan.org/tx/0x76d5ac8d75bcd25999a9fab7a04a27f9bcd8a8a44e8db8a216c85b6d50cddaef)) and `ERC-8183` settlement/refund proofs are documented transparently in [`Own_adam/CASE_STUDIES.md`](https://github.com/adamgraymon/Own_adam/blob/main/CASE_STUDIES.md).
5. **Research telemetry only:** Nothing in this repository or MCP server constitutes personalized financial or investment advice.

---

## Links
- **Official MCP Registry ID:** `io.github.adamgraymon/quantgap-signals`
- **Storefront (MCP + A2A + x402 Base USDC):** https://proofmarket-z9dq.onrender.com/@quantgap
- **Free Live JSON Endpoint:** https://proofmarket-z9dq.onrender.com/api/quantgap/pulse
- **Automated Verification & Settlement Layer (built in-house, MIT):** [VERITAS-8183 (`adamgraymon/Own_adam`)](https://github.com/adamgraymon/Own_adam)
