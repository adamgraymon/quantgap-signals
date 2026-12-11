"""
Zero-dependency Python client for QuantGap on ProofMarket (Base Mainnet x402 USDC & pm_pass_* keys).

Quickstart:
    from quantgap import QuantGap

    qg = QuantGap(api_key="pm_pass_...")
    funding = qg.crypto_funding()   # $0.005 USDC (5,000 micro-USDC)
    alpha = qg.snapshot()           # $0.05  USDC (50,000 micro-USDC)
    assert qg.verify(alpha)["verified"]
"""

from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

DEFAULT_BASE_URL = "https://proofmarket-z9dq.onrender.com"
DEFAULT_USER_AGENT = "quantgap-python-sdk/2.0.0 (+https://github.com/adamgraymon/quantgap-signals)"


class QuantGapPaymentRequired(Exception):
    """Raised when a paid endpoint returns HTTP 402 Payment Required and no paymentSigner handled it."""

    def __init__(self, challenge: dict[str, Any], payment_required_header: str = ""):
        self.status = 402
        self.challenge = challenge
        self.payment_required_header = payment_required_header
        accepts = challenge.get("accepts") or []
        req_micro = accepts[0].get("maxAmountRequired") if accepts else None
        super().__init__(
            f"HTTP 402 Payment Required (x402 Base USDC). "
            f"Required micro-USDC: {req_micro}. Pass api_key='pm_pass_...', tx_hash='0x...', or x_payment header."
        )


def canonical_sha256(obj: Any) -> str:
    """Computes QuantGap canonical SHA-256: sha256(json.dumps(obj, sort_keys=True, separators=(',', ':')))."""
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def verify_payload(payload: dict[str, Any], expected_sha256: str | None = None) -> dict[str, Any]:
    """
    Locally recomputes the canonical SHA-256 of a QuantGap telemetry payload
    (`sort_keys=True, separators=(',', ':')`) and compares it against its embedded
    `canonicalSha256` / `integrity.sha256` (or an explicit `expected_sha256`).

    Supports:
      - Full v2.0 snapshot docs: {"integrity": {"sha256": ...}, "telemetry": {...}}
      - ProofMarket /api/x402/fulfill responses: {"deliverable": {"fullDataPayload": {"integrity": ..., "telemetry": ...}}}
      - Raw telemetry dicts when `expected_sha256` is supplied.
    """
    if not isinstance(payload, dict):
        return {
            "verified": False,
            "algorithm": "SHA-256 (Canonical JSON)",
            "computed_sha256": None,
            "expected_sha256": expected_sha256,
            "reason": "Payload must be a JSON object (dict).",
        }

    # Unwrap common ProofMarket / QuantGap envelopes cleanly
    target_obj: Any = payload
    embedded_hash: str | None = None
    source_field = "raw_payload"

    full_data = (payload.get("deliverable") or {}).get("fullDataPayload") if isinstance(payload.get("deliverable"), dict) else None
    if isinstance(full_data, dict) and isinstance(full_data.get("telemetry"), dict):
        target_obj = full_data["telemetry"]
        embedded_hash = (full_data.get("integrity") or {}).get("sha256")
        source_field = "deliverable.fullDataPayload.telemetry"
    elif isinstance(payload.get("deliverable"), dict) and isinstance(payload["deliverable"].get("telemetry"), dict):
        target_obj = payload["deliverable"]["telemetry"]
        embedded_hash = (payload["deliverable"].get("integrity") or {}).get("sha256")
        source_field = "deliverable.telemetry"
    elif isinstance(payload.get("telemetry"), dict):
        target_obj = payload["telemetry"]
        embedded_hash = (
            (payload.get("integrity") or {}).get("sha256")
            or (payload.get("integrity") or {}).get("full_vault_sha256")
            or payload.get("canonicalSha256")
        )
        source_field = "telemetry"
    elif isinstance(payload.get("sampleDeliverable"), dict) and isinstance(payload["sampleDeliverable"].get("telemetry"), dict):
        target_obj = payload["sampleDeliverable"]["telemetry"]
        embedded_hash = (payload["sampleDeliverable"].get("integrity") or {}).get("sha256")
        source_field = "sampleDeliverable.telemetry"

    expected = (expected_sha256 or embedded_hash or "").strip().lower()
    computed = canonical_sha256(target_obj)

    if not expected:
        return {
            "verified": False,
            "algorithm": "SHA-256 (Canonical JSON)",
            "source_field": source_field,
            "computed_sha256": computed,
            "expected_sha256": None,
            "reason": "No canonicalSha256 / integrity.sha256 found; pass expected_sha256 explicitly.",
        }

    return {
        "verified": computed == expected,
        "algorithm": "SHA-256 (Canonical JSON)",
        "source_field": source_field,
        "computed_sha256": computed,
        "expected_sha256": expected,
    }


class QuantGap:
    """Zero-dependency client for QuantGap free telemetry, $0.005 micro-calls, and $0.05 v2.0 snapshots."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 20.0,
        payment_signer: Callable[[dict[str, Any]], str] | None = None,
    ):
        self.api_key = (api_key or "").strip() or None
        self.base_url = base_url.rstrip("/")
        self.timeout = float(timeout)
        self.payment_signer = payment_signer

    def _request_json(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        allow_signer_retry: bool = True,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        req_headers = {"User-Agent": DEFAULT_USER_AGENT, "Accept": "application/json"}
        if headers:
            req_headers.update(headers)
        data_bytes = None
        if body is not None:
            data_bytes = json.dumps(body).encode("utf-8")
            req_headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data_bytes, headers=req_headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw_err = exc.read().decode("utf-8", errors="replace")
            try:
                err_json = json.loads(raw_err)
            except Exception:
                err_json = {"ok": False, "status": exc.code, "error": raw_err}
            if exc.code == 402:
                if allow_signer_retry and self.payment_signer is not None:
                    signed_header = self.payment_signer(err_json)
                    if signed_header:
                        retry_headers = dict(headers or {})
                        retry_headers["X-PAYMENT"] = signed_header
                        return self._request_json(
                            method,
                            path,
                            body=body,
                            headers=retry_headers,
                            allow_signer_retry=False,
                        )
                raise QuantGapPaymentRequired(
                    err_json,
                    payment_required_header=exc.headers.get("X-PAYMENT-REQUIRED", ""),
                ) from None
            raise RuntimeError(f"QuantGap HTTP {exc.code}: {err_json.get('error') or err_json}") from None

    # ---- Free Endpoints ($0 USDC) ----

    def pulse(self, *, refresh: bool = False) -> dict[str, Any]:
        """Free live macro regime pulse (Cushing utilization, 15y net backtest, SEC flags, canonicalSha256)."""
        qs = "?refresh=true" if refresh else ""
        return self._request_json("GET", f"/api/quantgap/pulse{qs}", allow_signer_retry=False)

    def radar(self, *, ocean: str = "ALL") -> dict[str, Any]:
        """Free 4-Ocean Blind Gap Radar (real live magnitudes, identities sealed until payment)."""
        qs = f"?ocean={urllib.parse.quote(ocean)}" if ocean and ocean != "ALL" else ""
        return self._request_json("GET", f"/api/quantgap/gap-radar{qs}", allow_signer_retry=False)

    def sample(self) -> dict[str, Any]:
        """Free 30-day historical unlocked v2.0 schema preview (zero live alpha leaked)."""
        return self._request_json("GET", "/api/quantgap/sample-unlocked", allow_signer_retry=False)

    def hall_of_proof(self) -> dict[str, Any]:
        """Free horizon-aware Commit-Reveal archive (expired signals revealed free with SHA-256 commitments)."""
        return self._request_json("GET", "/api/quantgap/hall-of-proof", allow_signer_retry=False)

    def bazaar_catalog(self) -> dict[str, Any]:
        """Machine-readable x402 Bazaar catalog (Base Mainnet USDC pricing & accepts[])."""
        return self._request_json("GET", "/.well-known/x402-bazaar.json", allow_signer_retry=False)

    # ---- Paid Endpoints (x402 EIP-3009 / Base txHash / pm_pass_* micro-USDC key) ----

    def _auth_headers(
        self,
        *,
        api_key: str | None = None,
        tx_hash: str | None = None,
        x_payment: str | None = None,
    ) -> dict[str, str]:
        hdrs: dict[str, str] = {}
        key = (api_key if api_key is not None else self.api_key) or ""
        if key:
            hdrs["x-access-pass-key"] = key.strip()
        if tx_hash:
            hdrs["x-payment-tx-hash"] = tx_hash.strip()
        if x_payment:
            hdrs["X-PAYMENT"] = x_payment.strip()
        return hdrs

    def crypto_funding(
        self,
        *,
        api_key: str | None = None,
        tx_hash: str | None = None,
        x_payment: str | None = None,
    ) -> dict[str, Any]:
        """
        Atomic $0.005 USDC (5,000 micro-USDC) endpoint:
        Live multi-venue crypto perp funding APR divergences, Hyperliquid Smart Flow OI & dYdX v4 spreads (8 assets).
        """
        hdrs = self._auth_headers(api_key=api_key, tx_hash=tx_hash, x_payment=x_payment)
        return self._request_json("GET", "/api/quantgap/micro/crypto-funding", headers=hdrs)

    def hyperliquid_whales(
        self,
        *,
        api_key: str | None = None,
        tx_hash: str | None = None,
        x_payment: str | None = None,
    ) -> dict[str, Any]:
        """
        Atomic $0.005 USDC (5,000 micro-USDC) endpoint:
        Live Hyperliquid top-whale net Long/Short bias & near-term liquidation clusters across 16 tracked vaults (45s cache).
        """
        hdrs = self._auth_headers(api_key=api_key, tx_hash=tx_hash, x_payment=x_payment)
        return self._request_json("GET", "/api/quantgap/micro/hyperliquid-whales", headers=hdrs)

    def snapshot(
        self,
        *,
        product_id: str = "quantgap-physical-macro-snapshot",
        api_key: str | None = None,
        tx_hash: str | None = None,
        x_payment: str | None = None,
    ) -> dict[str, Any]:
        """
        Full $0.05 USDC (50,000 micro-USDC) v2.0 private-vault snapshot:
        EIA physical energy (VLCC, PADD3, NatGas), vol-gated spreads, 18-ticker anti-10b5-1 SEC Form 4 insiders & Composite Alpha Score.
        """
        hdrs = self._auth_headers(api_key=api_key, tx_hash=tx_hash, x_payment=x_payment)
        return self._request_json(
            "POST",
            "/api/x402/fulfill",
            body={"handle": "quantgap", "productId": product_id},
            headers=hdrs,
        )

    @staticmethod
    def verify(payload: dict[str, Any], expected_sha256: str | None = None) -> dict[str, Any]:
        """Locally recomputes canonical SHA-256 and verifies integrity against canonicalSha256 / integrity.sha256."""
        return verify_payload(payload, expected_sha256=expected_sha256)
