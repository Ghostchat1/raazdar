# Security test kit (OWASP + VAPT)

- `attack_server.py`: 28 black-box attacks on the relay (HTTP + WebSocket). Run: `python3 attack_server.py 3000`
- `attack_client.py`: 13 attacks by a malicious user against other users in real browsers (needs Playwright and Chrome)
- `mitm_agency.py`: 23 attacks by a hostile agency that controls the server and network (key swaps, wiretap, tampering, replay, impersonation, full man-in-the-middle on chats and calls; checks safety numbers and call codes). Start the server with `CALLS_INSECURE_TEST=1`. Results: `mitm_agency_result.txt`
- `feature_linked_devices.py` (26 checks): linking a computer, separate keys and sessions per device, both devices receive, sent-message sync, groups, unsigned device lists ignored, removal erases the device
- `feature_linked_devices_restart_panic.py` (7 checks): server restart (RAM only) brings back the main phone and linked device; panic on the phone erases linked devices
- `feature_owner_panel.py` (19 checks): owner panel sign-in, sessions, two-step sign-in with real authenticator codes, key change, codes, look-up, notice, activity feed, backup
- `feature_owner_money.py` (15 checks): ledger from online payments, recorded sales, GST invoices, refunds (Plus never made, Work code cancelled, no double refund), analytics, persistence across restarts. Start the server with `node -r security/rzp-mock.js server.js` and `RAZORPAY_KEY_ID=rzp_test RAZORPAY_KEY_SECRET=testsecret` (fake Razorpay, for tests only)
- `feature_reports_alerts.py` (14 checks): report form and in-app reports with tickets, honeypot spam block, child-safety urgent alert, owner inbox with 15-day countdown, reply visible to the reporter with ticket + key, wrong key refused, phone alerts setup and test
- `feature_eye_and_agency_letters.py` (25 checks): secrets start hidden behind an eye (admin key, codes, two-step key, alert address, website report key), "Hide private details" screenshot mode, agency letters (draft, numbered, clarify, records, BSA section 63 page, download, copy as email), register stores no user IDs, genuine/fake reference check
- `feature_no_password_manager_leaks.py` (13 checks): no password-type fields on computers (app passcodes, owner-panel key, report key), so browsers never offer to save them; boxes still drawn as dots with working eye buttons; phone browsers keep password fields for passcodes so the keyboard never learns them
- `feature_unlock_fingerprint_autolock.py` (17 checks): auto-lock choice (1–60 minutes or on close, stored in the vault), fingerprint unlock with a stand-in for the Android secure chip: wrong passcode refused, cancel saves nothing, one-touch unlock, out-of-date passcode switched off without counting a wrong attempt, passcode change / erase / panic delete it
- `feature_private_server.py` (26 checks): invite-only private servers (refused without an invite, one-use invites, cancelled invites stop working, codes stored only as hashes, never which ID used an invite), private servers hidden from search engines, Guardian status, backup alert person, handover pack with no secrets
- `feature_elite_tools.py` (26 checks; run the server with LEGACY_DAY_MS=200): payment approvals (same check pictures on both phones, requester cannot self-approve, call-back and amount checks, altered details caught, approval record), legacy letters (server cannot read them or see the writer, check-in pushes the date back, released to the heir with a valid signature, deleted after delivery), staff accounts (label from the server, staff limits)
- `feature_family_console.py` (9 checks; run the server with PRIVATE_NAME="Demo Family"): a server installed private starts invite-only, and its owner panel becomes the Family console (family name, no sales, codes or revenue screens)
- `feature_tor_call_switch.py` (9 checks): calling with Hide my IP on asks first, turns Tor off for the call only, and turns it back on after
- `feature_tor_switch.py` (15 checks): "Hide my IP" switch in the Android app (simulated bridge): calls blocked while on, sockets reconnect through Tor
- `before_*.txt` / `after_*.txt`: results before and after the fixes

Requires: `pip install cryptography websocket-client playwright`. Start the server first (`npm start`).
For the connection-cap test, start it with `MAX_CONNS=300`.
