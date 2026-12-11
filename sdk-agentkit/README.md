# `@adamgraymon/quantgap-agentkit`

Zero-dependency **Coinbase AgentKit `ActionProvider`** for **QuantGap** deterministic macro energy (`U.S. EIA`), 18-ticker anti-`10b5-1` `SEC Form 4` insiders, and live **Hyperliquid** perp funding & top-whale liquidation clusters over **Base Mainnet `x402` USDC** (`EIP-3009` via Coinbase CDP Facilitator) and prepaid `pm_pass_*` (`balanceMicroUsdc`) keys.

## Install
```bash
npm install @adamgraymon/quantgap-agentkit
```

## Quickstart (Coinbase AgentKit)
```js
import { quantgapActionProvider } from "@adamgraymon/quantgap-agentkit";

const quantgap = quantgapActionProvider({
  apiKey: process.env.QUANTGAP_PASS_KEY, // optional prepaid pm_pass_* key
  paymentSigner: async (challenge402, walletProvider) => signX402Eip3009(challenge402, walletProvider),
});

// Pass `quantgap` directly in AgentKit's `actionProviders: [quantgap]`
```

## Included Actions (Explicit Routing)
- `quantgap_get_free_pulse` (`$0`): Free live macro regime check (Cushing utilization, 15y EIA spreads, SEC sector flags, canonical `SHA-256`).
- `quantgap_get_crypto_funding_micro` (`$0.005` / `5,000` micro-USDC): Live crypto perp funding APR divergences, Hyperliquid Smart Flow OI & dYdX v4 spreads across 8 assets.
- `quantgap_get_hyperliquid_whales_micro` (`$0.005` / `5,000` micro-USDC): Live Hyperliquid top-whale net Long/Short bias & near-term liquidation clusters across 16 tracked vaults (`45s` cache, strict `liquidationPx: null` handling).
- `quantgap_get_macro_snapshot` (`$0.05` / `50,000` micro-USDC): Full U.S. EIA physical energy (VLCC, PADD3, NatGas), 18-ticker anti-`10b5-1` SEC Form 4 insiders & Composite Alpha Score `v2.0`.
- `quantgap_verify_snapshot`: Locally recomputes canonical `SHA-256` to verify payload integrity bit-for-bit.

## Links
- Storefront & Live Demo: https://proofmarket-z9dq.onrender.com/@quantgap
- x402 Bazaar Catalog: https://proofmarket-z9dq.onrender.com/.well-known/x402-bazaar.json
- Open-Core Repository & 15y Reproducible Backtest: https://github.com/adamgraymon/quantgap-signals
