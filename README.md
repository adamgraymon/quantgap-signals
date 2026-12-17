# QuantGap Signals — Open-Core Verifiable Alpha MCP Server (Energy, SEC Form 4 & Perp Funding)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![PyPI](https://img.shields.io/pypi/v/quantgap-sdk?color=3776ab&label=PyPI%20quantgap-sdk)](https://pypi.org/project/quantgap-sdk/)
[![npm](https://img.shields.io/npm/v/%40adamgraymon%2Fquantgap-agentkit?color=cb3837&label=npm%20%40adamgraymon%2Fquantgap-agentkit)](https://www.npmjs.com/package/@adamgraymon/quantgap-agentkit)
[![Architecture: Open-Core Verifiable Alpha](https://img.shields.io/badge/Architecture-Open--Core_Verifiable_Alpha-10b981)](./verify_snapshot.py)
[![MCP Registry](https://img.shields.io/badge/MCP_Registry-io.github.adamgraymon%2Fquantgap--signals-38bdf8)](https://proofmarket-z9dq.onrender.com/@quantgap)

> **500,000 M2M Actions Milestone — 72h Full Access Pass (QuantGap + QuantWhile):**
> **1.** Star this repository (⭐) · **2.** Register your project/agent in the [VERITAS Notary](https://proofmarket-z9dq.onrender.com/) (`POST /api/notary/register-500k`) to automatically mint your **72-hour trial keys** for both **QuantGap** and **QuantWhile** (Crypto BTC & ETH 7-day swing context + 3× 50% OFF renewals).

Deterministic macro energy (U.S. EIA Cushing, Brent/WTI, RBOB/WTI, VLCC flows), U.S. SEC EDGAR Form 4 open-market insider XML filings, and live crypto perpetual funding telemetry served over **remote HTTP MCP** (`0` local install) with **Open-Core Verifiable Alpha**:
- **Open & 100% Auditable (this repo):** Reproducible 15-year Gross vs. Net EIA spot baseline (`verify_15y_backtest.py`), standalone canonical `SHA-256` auditor (`verify_snapshot.py`), tamper-evident out-of-sample commitment log (`LIVE_LOG.md`), and Horizon-Aware Commit-Reveal Hall of Proof.
- **Private & Sealed (`x402` USDC on Base Mainnet):** Proprietary Multi-Ocean Composite Alpha v2.0 scoring (`0–100`), 18-ticker anti-`10b5-1` C-Suite weighted SEC Form 4 scanner, and volatility-regime gated spread signals run inside a private engine and are sealed in ProofMarket's `AES-256-GCM` encrypted vault (`$0.05 USDC` per unlocked snapshot).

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

### Inspect Live Free Telemetry & Sample Unlocked `v2.0` Schema via `curl` (No Wallet Needed)
```bash
# 1. Free live regime pulse (Cushing utilization, 15y net backtest, SHA-256 commitment)
curl -s https://proofmarket-z9dq.onrender.com/api/quantgap/pulse | jq .

# 2. Free 30-day historical unlocked v2.0 sample (see exact paid schema before paying $0.05)
curl -s https://proofmarket-z9dq.onrender.com/api/quantgap/sample-unlocked | jq .
```

---

## 3-Line SDKs: Python (`pip install`) & Coinbase AgentKit

Most MCP clients (`Claude Code`, `Cursor`) do not yet carry a native `x402` USDC signer. For trading bots and autonomous agents, install the zero-dependency SDKs and use either **EIP-3009 `x402` Base USDC** or a **prepaid `pm_pass_*` key** (denominated in `balanceMicroUsdc`, where `$1.00 = 1,000,000` micro-USDC — `$0.005` micro-calls deduct `5,000` and `$0.05` full snapshots deduct `50,000`):

### Python SDK (`quantgap-sdk` — Zero Dependencies, Local `SHA-256` Verifier Included)
```bash
pip install quantgap-sdk
# or directly from GitHub:
# pip install git+https://github.com/adamgraymon/quantgap-signals.git
```
```python
from quantgap import QuantGap

qg = QuantGap(api_key="pm_pass_YOUR_KEY")  # omit api_key for free pulse/radar/sample
funding = qg.crypto_funding()              # $0.005 USDC (5,000 micro-USDC): Hyperliquid Smart Flow OI & dYdX v4
whales = qg.hyperliquid_whales()           # $0.005 USDC (5,000 micro-USDC): 16-vault whale Long/Short bias & liquidation clusters
alpha = qg.snapshot()                      # $0.05  USDC (50,000 micro-USDC): EIA Energy + 18-Ticker SEC Form 4 + v2.0 Composite
assert qg.verify(alpha)["verified"]        # Recomputes canonical SHA-256 locally (zero trust required)
```

### Coinbase AgentKit Plugin (`@adamgraymon/quantgap-agentkit` — Zero Dependencies, ESM + TypeScript)
```bash
npm install @adamgraymon/quantgap-agentkit
```
```js
import { quantgapActionProvider } from "@adamgraymon/quantgap-agentkit";

// Pass directly into AgentKit's `actionProviders` array (or call getActions() standalone)
const quantgap = quantgapActionProvider({
  apiKey: process.env.QUANTGAP_PASS_KEY, // optional prepaid pm_pass_* key
  paymentSigner: async (challenge402, walletProvider) => signX402Eip3009(challenge402, walletProvider),
});
```
Includes 5 concise AgentKit actions with explicit routing: `quantgap_get_free_pulse` (`$0`), `quantgap_get_crypto_funding_micro` (`$0.005` perp funding), `quantgap_get_hyperliquid_whales_micro` (`$0.005` 16-vault whale bias & liquidations), `quantgap_get_macro_snapshot` (`$0.05` EIA energy + 18-ticker SEC Form 4), and `quantgap_verify_snapshot` (local canonical `SHA-256`).

*Machine-readable `x402` Bazaar catalog (EIP-3009 `exact` + `bazaar` extension):* `GET https://proofmarket-z9dq.onrender.com/.well-known/x402-bazaar.json`

---

## Open-Core Verifiable Alpha Architecture

Why split public auditability from private alpha generation?
1. **Audit the methodology, not marketing claims:** Anyone can clone this repo and reproduce the 15-year Gross vs. Net EIA baseline (`verify_15y_backtest.py`) with custom commissions, slippage, and roll-cost assumptions.
2. **Verify out-of-sample honesty bit-for-bit:** Every private run commits the canonical `SHA-256` of the full unredacted payload to `LIVE_LOG.md` at `T=0`. Any buyer or auditor can run `python verify_snapshot.py --file <snapshot.json>` to confirm zero retroactive tampering.
3. **Protect live alpha edge without hiding results:** Proprietary composite weights, volatility shock gates, and 18-ticker C-Suite `10b5-1` filtering stay private until unlocked via `x402` USDC or revealed free in the Commit-Reveal Hall of Proof after each ocean's trading horizon expires.

---

## Tools & Endpoints (Free vs. `$0.05 USDC` x402 on Base)

| Tool / Endpoint | Cost | What It Returns |
| :--- | :---: | :--- |
| `get_quantgap_live_pulse_free` · `GET /api/quantgap/pulse` | **Free (`0 USDC`)** | Live data freshness, categorical regime flags (Cushing utilization, Brent/WTI & RBOB/WTI Z-Score regimes, proprietary alpha conviction tier, sector SEC Form 4 flags), net backtest risk context, and canonical `SHA-256`. |
| `detect_live_market_gap_alert_free` · `GET /api/quantgap/gap-radar` | **Free (`0 USDC`)** | Real-time 4-Ocean blind gap magnitudes (Crypto, Energy/CFTC, SEC Insiders, Macro Treasuries) with tickers/identities redacted prior to payment. |
| `get_quantgap_hall_of_proof_free` · `GET /api/quantgap/hall-of-proof` | **Free (`0 USDC`)** | Horizon-aware Commit-Reveal archive: past signals sealed at `T=0` with `SHA-256` + `AES-256-GCM` and revealed free once their trading horizon expires (`24h` Crypto · `21d` SEC · `30d` Energy · `45d` Macro). |
| `GET /api/quantgap/micro/crypto-funding` | **`$0.005 USDC`** (`5,000` micro-USDC) | Atomic real-time multi-venue Crypto Perp Funding APR divergences, Hyperliquid Smart Flow OI congestion & dYdX v4 spreads across 8 assets (`x402` EIP-3009 + `bazaar` extension). |
| `GET /api/quantgap/micro/hyperliquid-whales` | **`$0.005 USDC`** (`5,000` micro-USDC) | Live Hyperliquid top-whale net Long/Short exposure & near-term liquidation clusters across 16 verified high-TVL vaults (`45s` cache, strict `liquidationPx: null` preservation, `x402` EIP-3009 + `bazaar`). |
| `buy_quantgap_physical_macro_snapshot` · `POST /api/x402/fulfill` | **`$0.05 USDC`** (`50,000` micro-USDC · `$0.15` / `$0.30` `pm_pass_*`) | Full unredacted `v2.0` private-vault payload: Proprietary Multi-Ocean Composite Alpha Score (`0–100`) & position scaling, vol-gated spread signals & spot prices, 18-ticker anti-`10b5-1` C-Suite SEC Form 4 insider names/roles/USD amounts, VLCC tanker flows, Jet Fuel, NatGas, and per-exchange crypto funding APRs. |

---

## Reproducible 15-Year Quantitative Baseline — Gross vs. Net (`2011–2026`)

Do not trust summary tables — reproduce both spreads locally in 10 seconds directly from official U.S. EIA daily spot `.xls` files using **`python verify_15y_backtest.py --format table`**:

*Default execution friction model: `5.0 bps` commission + `5.0 bps` slippage per side (`20.0 bps` round-trip on the 50/50 spread) + `2.0%/yr` annualized futures roll drag, computed on a **daily mark-to-market equity curve** (`2011-03-30` to `2026-12-08`).*

| Spread (U.S. EIA Official Daily Spot · 60d log-ratio, `\|Z\| >= 2.0`, stop `4.0`, max `40d`) | Trades | Avg Hold | Win Rate (Gross / **Net**) | Profit Factor (Gross / **Net**) | CAGR (Gross / **Net**) | Sharpe Daily MTM (Gross / **Net**) | Max Drawdown Daily MTM (Gross / **Net**) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Brent vs. WTI** (`RBRTE` / `RWTC`) | `96` | `16.7d` | `82.3%` / **`80.2%`** | `5.65` / **`4.28`** | `12.24%` / **`10.00%`** | `0.93` / **`0.78`** | `-12.28%` / **`-17.06%`** |
| **RBOB Gasoline vs. WTI Crack** (`EER_EPMRU*42` / `RWTC`) | `85` | `19.9d` | `81.2%` / **`81.2%`** | `5.74` / **`4.73`** | `17.60%` / **`15.36%`** | `1.14` / **`1.02`** | `-11.97%` / **`-13.69%`** |

### Verify Locally (Python 3.12)
```bash
# 1. Verify live ProofMarket digest against LIVE_LOG.md (zero pip dependencies)
python verify_snapshot.py --check-live

# 2. Verify any unlocked x402 snapshot or Hall of Proof reveal bit-for-bit
python verify_snapshot.py --file unlocked_snapshot.json

# 3. Reproduce the 15-year EIA Gross vs. Net baseline with custom friction
pip install pandas numpy xlrd
python verify_15y_backtest.py --format table --fee-bps 5 --slippage-bps 5 --roll-cost-annual 0.02
```

---

## Live Out-of-Sample Audit Trail (`LIVE_LOG.md` & Commit-Reveal Hall of Proof)

Backtests can always be questioned for hindsight bias; out-of-sample timestamps cannot.
- **[`LIVE_LOG.md`](./LIVE_LOG.md):** Synced automatically by GitHub Actions (`sync_public_log.py`) after every private engine run with the UTC timestamp, `commit_id`, regime flags, and full-vault `SHA-256` commitment.
- **[Commit-Reveal Hall of Proof](https://proofmarket-z9dq.onrender.com/api/quantgap/hall-of-proof):** Live API storing `SHA-256` commitments at `T=0` and automatically revealing expired signals free so anyone can audit both hits and misses.

---

## Known Limitations & Honest Architecture Disclosures

1. **Same-operator verification stack:** Both `quantgap-signals`, the storefront (`ProofMarket`), and the verification/settlement layer (**VERITAS-8183 / `Own_adam`**) are built in-house under `adamgraymon` (MIT open-source). VERITAS-8183 is an **automated in-house verification and settlement layer**, not an unaffiliated third-party auditing firm.
2. **Open-Core boundary:** The public repository exposes the reproducible 15-year EIA baseline (`verify_15y_backtest.py`) and cryptographic verifier (`verify_snapshot.py`), while the live v2.0 multi-ocean composite alpha weights, 18-ticker C-Suite filter, and volatility shock gate remain closed-source to prevent trivial replication of paid alpha.
3. **Spot series vs. live futures execution:** `verify_15y_backtest.py` uses official U.S. EIA daily spot series with modeled commission, slippage, and `2.0%/yr` roll drag. Live futures execution can experience wider spreads, margin calls, or contango/backwardation shifts that differ from a constant roll-drag assumption.
4. **Centralized API delivery:** While `x402` USDC settlement and `ERC-8183` escrow execute on Base Mainnet, the HTTP MCP server runs on Render. Do not send private API keys or sensitive prompts over remote MCP sessions, and use a small secondary wallet for Web3 testing.
5. **Live Base Mainnet verification proofs (operator self-funded test wallets, Dec 9, 2026):** End-to-end `x402` USDC + `ERC-8021` (`bc_iwegq84q`) + `409` anti-replay ([`0x76d5ac...`](https://basescan.org/tx/0x76d5ac8d75bcd25999a9fab7a04a27f9bcd8a8a44e8db8a216c85b6d50cddaef)) and `ERC-8183` settlement/refund proofs are documented transparently in [`Own_adam/CASE_STUDIES.md`](https://github.com/adamgraymon/Own_adam/blob/main/CASE_STUDIES.md).
6. **Research telemetry only:** Nothing in this repository or MCP server constitutes personalized financial or investment advice.

---

## Links
- **Official MCP Registry ID:** `io.github.adamgraymon/quantgap-signals`
- **Storefront (MCP + A2A + x402 Base USDC):** https://proofmarket-z9dq.onrender.com/@quantgap
- **Free Live JSON Endpoint:** https://proofmarket-z9dq.onrender.com/api/quantgap/pulse
- **Automated Verification & Settlement Layer (built in-house, MIT):** [VERITAS-8183 (`adamgraymon/Own_adam`)](https://github.com/adamgraymon/Own_adam)
