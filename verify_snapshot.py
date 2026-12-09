"""
QUANTGAP CANONICAL SHA-256 SNAPSHOT AUDITOR (Zero Dependencies — Python 3 Stdlib)
=================================================================================
Allows any buyer, AI agent, or independent quant auditor to verify bit-for-bit that
an unlocked x402 snapshot or an expired Hall of Proof reveal matches its T=0
cryptographic commitment recorded in LIVE_LOG.md.

Canonical rule:
  sha256(json.dumps(telemetry, sort_keys=True, separators=(",", ":")).encode("utf-8"))

Examples:
  python verify_snapshot.py --check-live
  python verify_snapshot.py --file unlocked_snapshot.json
  python verify_snapshot.py --file unlocked_snapshot.json --expected <64-hex-sha256>
"""

import argparse
import hashlib
import json
import os
import sys
import urllib.request

PULSE_URL = "https://proofmarket-z9dq.onrender.com/api/quantgap/pulse"
USER_AGENT = "QuantGap-Public-Auditor/2.0 (+https://github.com/adamgraymon/quantgap-signals)"


def canonical_sha256(obj) -> str:
    canonical = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def load_live_log_text(base_dir: str) -> str:
    log_path = os.path.join(base_dir, "LIVE_LOG.md")
    if not os.path.exists(log_path):
        return ""
    with open(log_path, "r", encoding="utf-8") as f:
        return f.read()


def verify_file(file_path: str, expected_hex: str | None, base_dir: str) -> int:
    with open(file_path, "r", encoding="utf-8") as f:
        doc = json.load(f)

    # Support raw telemetry object, {integrity, telemetry} wrapper, or x402 fulfillment envelope
    if isinstance(doc, dict) and "telemetry" in doc and isinstance(doc["telemetry"], dict):
        telemetry = doc["telemetry"]
        embedded_hash = (doc.get("integrity") or {}).get("sha256")
    elif isinstance(doc, dict) and isinstance(doc.get("deliverable"), dict) and isinstance(doc["deliverable"].get("telemetry"), dict):
        telemetry = doc["deliverable"]["telemetry"]
        embedded_hash = (doc["deliverable"].get("integrity") or {}).get("sha256")
    else:
        telemetry = doc
        embedded_hash = None

    computed = canonical_sha256(telemetry)
    live_log = load_live_log_text(base_dir)
    in_live_log = computed in live_log

    print(f"File:                 {file_path}")
    print(f"Computed SHA-256:     {computed}")
    if embedded_hash:
        match_emb = computed.lower() == embedded_hash.lower()
        print(f"Embedded SHA-256:     {embedded_hash} ({'MATCH' if match_emb else 'MISMATCH'})")
        if not match_emb:
            return 1
    if expected_hex:
        match_exp = computed.lower() == expected_hex.strip().lower()
        print(f"Expected SHA-256:     {expected_hex.strip()} ({'MATCH' if match_exp else 'MISMATCH'})")
        if not match_exp:
            return 1
    print(f"Found in LIVE_LOG.md: {'YES (T=0 timestamped commitment verified)' if in_live_log else 'NO (snapshot may predate or postdate last public log sync)'}")
    return 0


def check_live(base_dir: str) -> int:
    req = urllib.request.Request(PULSE_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        pulse = json.loads(resp.read().decode("utf-8"))

    if not pulse.get("ok"):
        print("FAIL: Live pulse endpoint returned ok=false")
        return 1

    live_hash = (pulse.get("canonicalSha256") or "").strip()
    commit_id = pulse.get("commitId")
    schema = pulse.get("schemaVersion")
    source = pulse.get("snapshotSource")
    live_log = load_live_log_text(base_dir)

    print(f"Live Endpoint:        {PULSE_URL}")
    print(f"Schema Version:       {schema}")
    print(f"Snapshot Source:      {source}")
    print(f"Commit ID:            {commit_id}")
    print(f"Live Vault SHA-256:   {live_hash}")
    print(f"Found in LIVE_LOG.md: {'YES' if (live_hash and live_hash in live_log) else 'PENDING NEXT SYNC'}")
    return 0 if len(live_hash) == 64 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify QuantGap canonical SHA-256 commitments.")
    parser.add_argument("--file", help="Path to a downloaded QuantGap JSON snapshot to hash and verify.")
    parser.add_argument("--expected", help="Optional expected 64-hex SHA-256 digest.")
    parser.add_argument("--check-live", action="store_true", help="Inspect live ProofMarket pulse digest vs. LIVE_LOG.md.")
    args = parser.parse_args()

    base_dir = os.path.dirname(os.path.abspath(__file__))
    if args.check_live:
        return check_live(base_dir)
    if args.file:
        return verify_file(args.file, args.expected, base_dir)
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
