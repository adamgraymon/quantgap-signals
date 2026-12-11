/**
 * @adamgraymon/quantgap-agentkit (v2.0.0)
 *
 * Zero-dependency Coinbase AgentKit ActionProvider for QuantGap deterministic
 * macro energy, 18-ticker SEC Form 4, and Hyperliquid perp funding telemetry
 * over Base Mainnet x402 USDC (EIP-3009 / txHash) & prepaid pm_pass_* keys.
 */

import crypto from "node:crypto";

export const DEFAULT_BASE_URL = "https://proofmarket-z9dq.onrender.com";

function canonicalize(value) {
  if (Array.isArray(value)) return `[${value.map(canonicalize).join(",")}]`;
  if (value && typeof value === "object") {
    const keys = Object.keys(value).sort();
    return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalize(value[k])}`).join(",")}}`;
  }
  return JSON.stringify(value);
}

/**
 * Recomputes QuantGap canonical SHA-256 (sorted keys, compact JSON) locally.
 */
export function canonicalSha256(obj) {
  return crypto.createHash("sha256").update(canonicalize(obj), "utf8").digest("hex");
}

/**
 * Locally verifies a QuantGap snapshot or /api/x402/fulfill payload against its canonical SHA-256.
 */
export function verifyQuantGapPayload(payload, expectedSha256 = null) {
  if (!payload || typeof payload !== "object") {
    return { verified: false, algorithm: "SHA-256 (Canonical JSON)", computedSha256: null, expectedSha256 };
  }
  let target = payload;
  let embedded = null;
  let sourceField = "raw_payload";

  if (payload?.deliverable?.fullDataPayload?.telemetry) {
    target = payload.deliverable.fullDataPayload.telemetry;
    embedded = payload.deliverable.fullDataPayload.integrity?.sha256 || null;
    sourceField = "deliverable.fullDataPayload.telemetry";
  } else if (payload?.deliverable?.telemetry) {
    target = payload.deliverable.telemetry;
    embedded = payload.deliverable.integrity?.sha256 || null;
    sourceField = "deliverable.telemetry";
  } else if (payload?.telemetry) {
    target = payload.telemetry;
    embedded = payload.integrity?.sha256 || payload.integrity?.full_vault_sha256 || payload.canonicalSha256 || null;
    sourceField = "telemetry";
  }

  const expected = String(expectedSha256 || embedded || "").trim().toLowerCase();
  const computed = canonicalSha256(target);
  return {
    verified: Boolean(expected) && computed === expected,
    algorithm: "SHA-256 (Canonical JSON)",
    sourceField,
    computedSha256: computed,
    expectedSha256: expected || null,
  };
}

/**
 * Creates a Coinbase AgentKit-compatible ActionProvider for QuantGap.
 *
 * Compatible with `@coinbase/agentkit` (`actionProviders: [quantgapActionProvider({ apiKey })]`)
 * and standalone JS/TS agents.
 */
export function quantgapActionProvider({
  apiKey = "",
  baseUrl = DEFAULT_BASE_URL,
  paymentSigner = null,
  fetchImpl = fetch,
} = {}) {
  const cleanBase = String(baseUrl || DEFAULT_BASE_URL).replace(/\/+$/, "");
  const defaultKey = String(apiKey || "").trim();

  async function requestJson(method, path, { body = null, headers = {}, walletProvider = null, allowRetry = true } = {}) {
    const reqHeaders = {
      Accept: "application/json",
      "User-Agent": "quantgap-agentkit/2.0.0",
      ...headers,
    };
    if (body !== null) reqHeaders["Content-Type"] = "application/json";

    const resp = await fetchImpl(`${cleanBase}${path}`, {
      method,
      headers: reqHeaders,
      ...(body !== null ? { body: JSON.stringify(body) } : {}),
    });
    const data = await resp.json().catch(() => ({ ok: false, status: resp.status }));

    if (resp.status === 402 && allowRetry && typeof paymentSigner === "function") {
      const signedHeader = await paymentSigner(data, walletProvider);
      if (signedHeader) {
        return requestJson(method, path, {
          body,
          headers: { ...headers, "X-PAYMENT": signedHeader },
          walletProvider,
          allowRetry: false,
        });
      }
    }
    return { status: resp.status, data };
  }

  function buildAuthHeaders(args = {}) {
    const hdrs = {};
    const key = String(args.apiKey !== undefined ? args.apiKey : defaultKey || "").trim();
    if (key) hdrs["x-access-pass-key"] = key;
    if (args.txHash) hdrs["x-payment-tx-hash"] = String(args.txHash).trim();
    if (args.xPayment) hdrs["X-PAYMENT"] = String(args.xPayment).trim();
    return hdrs;
  }

  return {
    name: "quantgap",
    supportsNetwork(network) {
      if (!network) return true;
      const id = String(network.networkId || network.chainId || network).toLowerCase();
      return id === "base-mainnet" || id === "base" || id === "8453" || id === "eip155:8453";
    },
    getActions(walletProvider = null) {
      return [
        {
          name: "quantgap_get_free_pulse",
          description:
            "Free macro regime check (Cushing utilization, 15y EIA spreads, SEC sector flags, SHA-256). Call first to see if anomalies are active before paying.",
          schema: {
            type: "object",
            properties: {
              refresh: { type: "boolean", description: "Bypass 5-min cache." },
            },
          },
          invoke: async (args = {}) => {
            const qs = args.refresh ? "?refresh=true" : "";
            const { data } = await requestJson("GET", `/api/quantgap/pulse${qs}`, { allowRetry: false });
            return JSON.stringify(data);
          },
        },
        {
          name: "quantgap_get_crypto_funding_micro",
          description:
            "Use for live crypto perp funding APR divergences, Hyperliquid Smart Flow OI & dYdX v4 spreads across 8 assets ($0.005 USDC / 5,000 micro-USDC).",
          schema: {
            type: "object",
            properties: {
              apiKey: { type: "string", description: "Optional pm_pass_* prepaid key." },
              txHash: { type: "string", description: "Optional Base Mainnet USDC txHash." },
              xPayment: { type: "string", description: "Optional base64 EIP-3009 X-PAYMENT header." },
            },
          },
          invoke: async (args = {}) => {
            const { status, data } = await requestJson("GET", "/api/quantgap/micro/crypto-funding", {
              headers: buildAuthHeaders(args),
              walletProvider,
            });
            return JSON.stringify({ status, ...data });
          },
        },
        {
          name: "quantgap_get_hyperliquid_whales_micro",
          description:
            "Use for live Hyperliquid top-whale net Long/Short bias & liquidation clusters across 16 tracked vaults ($0.005 USDC / 5,000 micro-USDC).",
          schema: {
            type: "object",
            properties: {
              apiKey: { type: "string", description: "Optional pm_pass_* prepaid key." },
              txHash: { type: "string", description: "Optional Base Mainnet USDC txHash." },
              xPayment: { type: "string", description: "Optional base64 EIP-3009 X-PAYMENT header." },
            },
          },
          invoke: async (args = {}) => {
            const { status, data } = await requestJson("GET", "/api/quantgap/micro/hyperliquid-whales", {
              headers: buildAuthHeaders(args),
              walletProvider,
            });
            return JSON.stringify({ status, ...data });
          },
        },
        {
          name: "quantgap_get_macro_snapshot",
          description:
            "Use for full U.S. EIA physical energy (VLCC, PADD3, NatGas), 18-ticker anti-10b5-1 SEC Form 4 insiders & Composite Alpha Score v2.0 ($0.05 USDC / 50,000 micro-USDC).",
          schema: {
            type: "object",
            properties: {
              productId: {
                type: "string",
                description: "Default 'quantgap-physical-macro-snapshot' (All 4 Oceans).",
              },
              apiKey: { type: "string", description: "Optional pm_pass_* prepaid key." },
              txHash: { type: "string", description: "Optional Base Mainnet USDC txHash." },
              xPayment: { type: "string", description: "Optional base64 EIP-3009 X-PAYMENT header." },
            },
          },
          invoke: async (args = {}) => {
            const { status, data } = await requestJson("POST", "/api/x402/fulfill", {
              body: {
                handle: "quantgap",
                productId: args.productId || "quantgap-physical-macro-snapshot",
              },
              headers: buildAuthHeaders(args),
              walletProvider,
            });
            return JSON.stringify({ status, ...data });
          },
        },
        {
          name: "quantgap_verify_snapshot",
          description:
            "Locally recompute canonical SHA-256 of any QuantGap payload to verify bit-for-bit integrity against its commitment.",
          schema: {
            type: "object",
            properties: {
              payload: { type: "object", description: "QuantGap JSON response or snapshot document." },
              expectedSha256: { type: "string", description: "Optional expected 64-hex digest." },
            },
            required: ["payload"],
          },
          invoke: async (args = {}) => {
            return JSON.stringify(verifyQuantGapPayload(args.payload, args.expectedSha256 || null));
          },
        },
      ];
    },
  };
}
