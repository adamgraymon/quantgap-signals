import { test } from "node:test";
import assert from "node:assert/strict";
import { canonicalSha256, quantgapActionProvider, verifyQuantGapPayload } from "../src/index.js";

test("quantgapActionProvider exposes concise AgentKit actions with clear $0.005 vs $0.05 routing", () => {
  const provider = quantgapActionProvider();
  assert.equal(provider.name, "quantgap");
  assert.equal(provider.supportsNetwork({ networkId: "base-mainnet" }), true);
  assert.equal(provider.supportsNetwork({ chainId: 8453 }), true);
  assert.equal(provider.supportsNetwork({ networkId: "ethereum-mainnet" }), false);

  const actions = provider.getActions();
  assert.equal(actions.length, 5);
  for (const act of actions) {
    assert.ok(act.description.length <= 185, `Description too verbose (${act.description.length} chars): ${act.name}`);
  }
  const micro = actions.find((a) => a.name === "quantgap_get_crypto_funding_micro");
  const whales = actions.find((a) => a.name === "quantgap_get_hyperliquid_whales_micro");
  const macro = actions.find((a) => a.name === "quantgap_get_macro_snapshot");
  assert.ok(micro.description.includes("$0.005") && micro.description.includes("Hyperliquid"));
  assert.ok(whales.description.includes("$0.005") && whales.description.includes("liquidation"));
  assert.ok(macro.description.includes("$0.05") && macro.description.includes("EIA") && macro.description.includes("SEC Form 4"));
});

test("AgentKit actions handle 402 -> EIP-3009 paymentSigner retry, pm_pass_* auth, and local canonical SHA-256 verify", async () => {
  const telemetry = { b: 2, a: 1, proprietary_alpha_composite: { composite_score_0_100: 74.6 } };
  const digest = canonicalSha256(telemetry);

  const mockFetch = async (url, opts = {}) => {
    const u = String(url);
    const hdrs = opts.headers || {};
    if (u.endsWith("/api/quantgap/micro/crypto-funding")) {
      if (hdrs["X-PAYMENT"] === "eip3009_signed_ok") {
        return {
          status: 200,
          json: async () => ({ ok: true, deliverable: { productId: "quantgap-crypto-funding-micro", priceUsdc: 0.005 } }),
        };
      }
      return {
        status: 402,
        json: async () => ({ ok: false, x402Version: 1, accepts: [{ maxAmountRequired: "5000" }] }),
      };
    }
    if (u.endsWith("/api/x402/fulfill")) {
      if (hdrs["x-access-pass-key"] === "pm_pass_test") {
        return {
          status: 200,
          json: async () => ({
            ok: true,
            deliverable: { fullDataPayload: { integrity: { sha256: digest }, telemetry } },
          }),
        };
      }
      return { status: 402, json: async () => ({ ok: false, accepts: [{ maxAmountRequired: "50000" }] }) };
    }
    return { status: 404, json: async () => ({ ok: false }) };
  };

  let signerCalled = 0;
  const provider = quantgapActionProvider({
    apiKey: "pm_pass_test",
    fetchImpl: mockFetch,
    paymentSigner: async (challenge) => {
      signerCalled += 1;
      assert.equal(challenge.accepts[0].maxAmountRequired, "5000");
      return "eip3009_signed_ok";
    },
  });

  const actions = Object.fromEntries(provider.getActions().map((a) => [a.name, a]));

  // 1. $0.005 micro funding triggers 402 -> paymentSigner -> 200
  const microOut = JSON.parse(await actions.quantgap_get_crypto_funding_micro.invoke({ apiKey: "" }));
  assert.equal(microOut.status, 200);
  assert.equal(microOut.deliverable.priceUsdc, 0.005);
  assert.equal(signerCalled, 1);

  // 2. $0.05 macro snapshot uses prepaid pm_pass_* key & passes local canonical SHA-256 verification
  const macroOut = JSON.parse(await actions.quantgap_get_macro_snapshot.invoke({}));
  assert.equal(macroOut.status, 200);
  const ver = JSON.parse(await actions.quantgap_verify_snapshot.invoke({ payload: macroOut }));
  assert.equal(ver.verified, true);
  assert.equal(ver.computedSha256, digest);

  // 3. Tampering fails verification
  const tampered = verifyQuantGapPayload({ integrity: { sha256: digest }, telemetry: { ...telemetry, a: 999 } });
  assert.equal(tampered.verified, false);
});
