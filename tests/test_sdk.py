import http.server
import json
import threading
import unittest

from quantgap import QuantGap, QuantGapPaymentRequired, canonical_sha256


class _MockHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002
        return

    def _send(self, status: int, body: dict, headers: dict | None = None):
        raw = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        if headers:
            for k, v in headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path.startswith("/api/quantgap/pulse"):
            return self._send(200, {"ok": True, "schemaVersion": "quantgap-alpha-v2.0", "canonicalSha256": "a" * 64})
        if self.path == "/api/quantgap/micro/crypto-funding":
            if self.headers.get("x-access-pass-key") == "pm_pass_ok" or self.headers.get("X-PAYMENT") == "signed_eip3009":
                return self._send(200, {"ok": True, "deliverable": {"productId": "quantgap-crypto-funding-micro", "priceUsdc": 0.005}})
            return self._send(
                402,
                {"ok": False, "x402Version": 1, "accepts": [{"maxAmountRequired": "5000", "network": "base"}]},
                headers={"X-PAYMENT-REQUIRED": "eyJ4NDAyVmVyc2lvbiI6MX0="},
            )
        return self._send(404, {"ok": False, "error": "NOT_FOUND"})

    def do_POST(self):
        if self.path == "/api/x402/fulfill":
            if self.headers.get("x-access-pass-key") == "pm_pass_ok":
                telemetry = {"schema_version": "quantgap-alpha-v2.0", "proprietary_alpha_composite": {"composite_score_0_100": 74.6}}
                digest = canonical_sha256(telemetry)
                return self._send(
                    200,
                    {
                        "ok": True,
                        "deliverable": {
                            "productId": "quantgap-physical-macro-snapshot",
                            "fullDataPayload": {"integrity": {"sha256": digest}, "telemetry": telemetry},
                        },
                    },
                )
            return self._send(402, {"ok": False, "x402Version": 1, "accepts": [{"maxAmountRequired": "50000"}]})
        return self._send(404, {"ok": False, "error": "NOT_FOUND"})


class TestQuantGapPythonSDK(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _MockHandler)
        cls.port = cls.srv.server_address[1]
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def test_pulse_and_verify_canonical_sha256(self):
        qg = QuantGap(base_url=self.base)
        pulse = qg.pulse()
        self.assertTrue(pulse["ok"])
        self.assertEqual(pulse["schemaVersion"], "quantgap-alpha-v2.0")

        telemetry = {"b": 2, "a": 1, "nested": {"z": True, "y": "ok"}}
        digest = canonical_sha256(telemetry)
        doc = {"canonicalSha256": digest, "telemetry": telemetry}
        res_ok = qg.verify(doc)
        self.assertTrue(res_ok["verified"])
        self.assertEqual(res_ok["computed_sha256"], digest)

        tampered = {"canonicalSha256": digest, "telemetry": {**telemetry, "a": 999}}
        res_bad = qg.verify(tampered)
        self.assertFalse(res_bad["verified"])

    def test_micro_402_and_payment_signer_retry(self):
        qg_unpaid = QuantGap(base_url=self.base)
        with self.assertRaises(QuantGapPaymentRequired) as ctx:
            qg_unpaid.crypto_funding()
        self.assertEqual(ctx.exception.status, 402)
        self.assertEqual(ctx.exception.challenge["accepts"][0]["maxAmountRequired"], "5000")

        qg_auto = QuantGap(base_url=self.base, payment_signer=lambda _challenge: "signed_eip3009")
        res = qg_auto.crypto_funding()
        self.assertTrue(res["ok"])
        self.assertEqual(res["deliverable"]["priceUsdc"], 0.005)

    def test_prepaid_pass_snapshot_and_local_verify(self):
        qg = QuantGap(api_key="pm_pass_ok", base_url=self.base)
        snap = qg.snapshot()
        self.assertTrue(snap["ok"])
        v = qg.verify(snap)
        self.assertTrue(v["verified"])
        self.assertEqual(v["source_field"], "deliverable.fullDataPayload.telemetry")


if __name__ == "__main__":
    unittest.main()
