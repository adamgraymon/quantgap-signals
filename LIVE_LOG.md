# QuantGap Live Out-of-Sample Commitment Log (`SHA-256`)

Every daily scheduled GitHub Actions run appends the canonical `SHA-256` digest of the full unredacted snapshot
**before** the trading horizon expires. Zero live tickers or spot prices are leaked here before expiration.

- **Full Horizon-Aware Commit-Reveal Archive (expired signals revealed free):** https://proofmarket-z9dq.onrender.com/api/quantgap/hall-of-proof
- **Verification rule:** `sha256(json.dumps(telemetry, sort_keys=True, separators=(',', ':')))`.

| UTC Timestamp | Commit ID | EIA Date | Cushing Util | Brent/WTI Regime | RBOB/WTI Regime | SEC Buy Flag | Full Vault SHA-256 |
| :--- | :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| `2026-12-09 22:19Z` | `qg-20261209-2219` | `2026-12-04` | `31.4%` | `NEUTRAL` | `NEUTRAL` | `NO` | `973eca9ffa6740f50eb87e78cd6289741cf1e94e99033f659a6fb4e9b9ae773e` |
| `2026-12-09 22:22Z` | `qg-20261209-2222` | `2026-12-04` | `31.4%` | `NEUTRAL` | `NEUTRAL` | `NO` | `da01bb220a80d1ffdbb3991afe58379f8b3bf422250285232afde6c449b4f05f` |
| `2026-12-09 22:29Z` | `qg-20261209-2229` | `2026-12-04` | `31.4%` | `NEUTRAL` | `NEUTRAL` | `NO` | `eaec51dac4e9bad0416764dc9b4ef5eee2672cc7cdc55a690226d770b586a5da` |
| `2026-12-09 22:37Z` | `qg-20261209-2237` | `2026-12-04` | `31.4%` | `NEUTRAL` | `NEUTRAL` | `NO` | `eb7875638f53063f1462e6c75e4af919127fc5bedef0141870958ffc8a80236e` |
| `2026-12-09 23:39Z` | `qg-20261209-2339` | `2026-12-04` | `31.4%` | `NEUTRAL` | `NEUTRAL` | `NO` | `ba8429285d4301188bc70671435a1de6f8b6ab85f58661f94b4b6c54d9b6cfbd` |
| `2026-12-10 22:41Z` | `qg-20261210-2241` | `2026-12-04` | `31.4%` | `NEUTRAL` | `NEUTRAL` | `NO` | `a2ca245a065eb388dc5d7a273c9ce9ea91075617a1ba60429dc37307a01b3630` |
| `2026-12-11 22:31Z` | `qg-20261211-2231` | `2026-12-04` | `31.4%` | `NEUTRAL` | `NEUTRAL` | `NO` | `04793bbe489efc9fa2d8d9c25cb8ed391b4a1770df88acbff4e4e13fa5df2303` |
| `2026-12-14 22:38Z` | `qg-20261214-2238` | `2026-12-04` | `31.4%` | `NEUTRAL` | `NEUTRAL` | `NO` | `9403c0525074e1d9c806467756449a6c62c31abdd60cb631da5ace7039379393` |
| `2026-12-15 22:41Z` | `qg-20261215-2241` | `2026-12-04` | `31.4%` | `NEUTRAL` | `NEUTRAL` | `NO` | `ea75ec7a5193d8474a87b71986184908b112bd196b14ef267418432051d90343` |
| `2026-12-16 16:10Z` | `qg-20261216-1610` | `2026-12-04` | `31.4%` | `NEUTRAL` | `NEUTRAL` | `NO` | `eb3de1df905a7570646f4e76161f5e2c06ffb56a99a1c334fd6694dea739d052` |
| `2026-12-17 01:51Z` | `qg-20261217-0151` | `2026-12-11` | `31.1%` | `NEUTRAL` | `NEUTRAL` | `NO` | `3898619769d9fd4ed068266cef57e76e9627354426343e049f8e6278c3c93156` |
| `2026-12-18 00:49Z` | `qg-20261218-0049` | `2026-12-11` | `31.1%` | `NEUTRAL` | `NEUTRAL` | `NO` | `fdbbdf1aae4a6ebc53b1597825e479846fce45394ef159809ebbc8bce17638fa` |
| `2026-12-19 00:42Z` | `qg-20261219-0042` | `2026-12-11` | `31.1%` | `NEUTRAL` | `NEUTRAL` | `NO` | `19f4789afea8701607b9d9610ec775f83527ac9f4148f2f4b6bbb5d705c5c1d7` |
| `2026-12-22 02:45Z` | `qg-20261222-0245` | `2026-12-11` | `31.1%` | `NEUTRAL` | `NEUTRAL` | `NO` | `2f7409225dc93b895a82a308743c1e43fe13ec24215d8e2369df2a39b2a67a20` |
| `2026-12-23 01:29Z` | `qg-20261223-0129` | `2026-12-11` | `31.1%` | `NEUTRAL` | `NEUTRAL` | `NO` | `29f56cb978d4df2bbb6313a5e31e840c7c78b56a02dc5353e7fb89573621b598` |
| `2026-12-23 20:52Z` | `qg-20261223-2052` | `2026-12-18` | `32.6%` | `NEUTRAL` | `NEUTRAL` | `NO` | `7b10e1879395212f13b0f087f2f6e1cf88432fc93d7d1a5ce8d612a19e9593ea` |
| `2026-12-24 01:35Z` | `qg-20261224-0135` | `2026-12-18` | `32.6%` | `NEUTRAL` | `NEUTRAL` | `NO` | `653a038ab7208c5d6092a97bec9e01ad1f1ca9f58b957ef8e91e50847f308843` |
| `2026-12-25 01:28Z` | `qg-20261225-0128` | `2026-12-18` | `32.6%` | `NEUTRAL` | `NEUTRAL` | `NO` | `f744701516d999ea38f681fb7fe4bd569d3a6fb73ea64fd6e588a02a702f5fc2` |
| `2026-12-26 01:23Z` | `qg-20261226-0123` | `2026-12-18` | `32.6%` | `NEUTRAL` | `NEUTRAL` | `NO` | `73c02b965f1db3dc2d65d250b6363be6fcbee2b57661d5e03bc7440c816bd1f6` |
| `2026-12-29 03:47Z` | `qg-20261229-0347` | `2026-12-18` | `32.6%` | `NEUTRAL` | `NEUTRAL` | `NO` | `b2c012ca4aaf545d9ab55ab228accf796864ee02b1e5c0bbf0e0f4898b1ece62` |
| `2026-12-30 01:57Z` | `qg-20261230-0157` | `2026-12-18` | `32.6%` | `NEUTRAL` | `NEUTRAL` | `NO` | `1cea21b81273b6a08e37fcd9589c89d8005606bfed74f72070b9cbe655c7bad4` |
| `2026-12-30 21:36Z` | `qg-20261230-2136` | `2026-12-25` | `32.6%` | `NEUTRAL` | `NEUTRAL` | `NO` | `7606e6bd5924ca092bf2390c4e974d7007e4338edc39ddcae7cfa7fb3bd22866` |
| `2026-12-31 01:46Z` | `qg-20261231-0146` | `2026-12-25` | `32.6%` | `NEUTRAL` | `NEUTRAL` | `NO` | `e3ec142d9f095388b62ef47c573edb5d6711a618faf9b0d0642a98d0bacc192e` |
| `2027-01-01 01:57Z` | `qg-20270101-0157` | `2026-12-25` | `32.6%` | `NEUTRAL` | `NEUTRAL` | `NO` | `873f42c7402393b42eecd6181ff0301f9d5c86ec5e9f743829ff7646523d9629` |
| `2027-01-02 02:03Z` | `qg-20270102-0203` | `2026-12-25` | `32.6%` | `NEUTRAL` | `NEUTRAL` | `NO` | `42ed6ebeb7cb3ff26eb8157bf64b3527522528265a69812fd326a7bca5f8ce4c` |
