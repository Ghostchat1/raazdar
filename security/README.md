# Security test kit (OWASP + VAPT)

- `attack_server.py`: 28 black-box attacks on the relay (HTTP + WebSocket). Run: `python3 attack_server.py 3000`
- `attack_client.py`: 13 attacks by a malicious user against other users in real browsers (needs Playwright and Chrome)
- `mitm_agency.py`: 23 attacks by a hostile agency that controls the server and network (key swaps, wiretap, tampering, replay, impersonation, full man-in-the-middle on chats and calls; checks safety numbers and call codes). Start the server with `CALLS_INSECURE_TEST=1`. Results: `mitm_agency_result.txt`
- `before_*.txt` / `after_*.txt`: results before and after the fixes

Requires: `pip install cryptography websocket-client playwright`. Start the server first (`npm start`).
For the connection-cap test, start it with `MAX_CONNS=300`.
