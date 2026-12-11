"""
QuantGap Python SDK — Deterministic EIA Energy, 18-Ticker SEC Form 4 & Hyperliquid Perp Telemetry.
Zero external dependencies (Python 3.10+ stdlib only).
"""

from .client import QuantGap, QuantGapPaymentRequired, canonical_sha256, verify_payload

__all__ = [
    "QuantGap",
    "QuantGapPaymentRequired",
    "canonical_sha256",
    "verify_payload",
]
__version__ = "2.0.0"
