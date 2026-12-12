# Test results (12 December 2026)

Environment: Linux, Python 3.13, Node 22, PostgreSQL 16, Chromium.

| Suite | Result |
|---|---|
| Backend (`pytest`) | 45 passed |
| Frontend calculations (`npm test`) | 4 passed |
| Browser end to end (`e2e/e2e_test.py`) | 18 passed, no page errors |
| Production build (`npm run build`) | succeeded |
| `npm audit` | 0 vulnerabilities |
| Migration upgrade, downgrade, upgrade, drift check | succeeded |

**Backend:** all four logins; wrong password; rate limit; inactive account; logout revokes the session;
hashed passwords and no reset on re-seed; CSRF and size limits; 27 prices; the 1,190 ETB example;
invalid quantities and browser-sent prices rejected; 40 simultaneous orders numbered 1–40; 8 simultaneous
retries create one order; price snapshots; deleted numbers not reused; search and filters; all permission
and 30-minute cases; version conflicts; approvals; reports; audit log cannot be altered; live events;
WebSocket refuses strangers.

**Browser:** two or more users side by side for create, approve, edit and delete; builder validation; draft
survives refresh; timer; offline order stays pending through a refresh and is sent once; lost server reply
does not duplicate; live menu changes; admin pages; no sideways scrolling at 320, 390 and 768 px wide; logout.
