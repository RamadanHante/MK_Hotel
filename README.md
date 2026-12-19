# MK Hotel — Food Ordering and Order Management

Web application for **Metama Keenyaa Hotel**: React frontend, FastAPI backend, PostgreSQL database,
WebSocket live updates and offline support.

---

## 1. Run it on your computer

### What to install first
| Program | Version |
|---|---|
| Python | 3.11 or newer |
| Node.js | 20.19+ or 22.12+ |
| PostgreSQL | 14 or newer (tested on 16) |

### Step 1 — create the database
Open `psql` as the PostgreSQL administrator (Windows: "SQL Shell (psql)"; Linux: `sudo -u postgres psql`):

```sql
CREATE USER mkhotel WITH PASSWORD 'choose-a-database-password';
CREATE DATABASE mkhotel OWNER mkhotel;
```

### Step 2 — backend

Linux / macOS:
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"   # paste into SECRET_KEY in .env
```

Windows (PowerShell):
```powershell
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"   # paste into SECRET_KEY in .env
```
(If PowerShell blocks activation, first run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.)

Edit `.env`: set the database password in `DATABASE_URL` and the `SECRET_KEY`. Then:

```bash
alembic upgrade head              # create the tables
python -m app.database.seed       # 4 accounts + 27 menu items (safe to run again)
uvicorn app.main:app --reload --port 8000
```

### Step 3 — frontend (second terminal)
```bash
cd frontend
npm ci
npm run dev
```
Open **http://localhost:5173**. The dev server forwards `/api` (including the WebSocket) to port 8000,
so no frontend `.env` is needed.

---

## 2. Initial accounts

| Username | Password | Role |
|---|---|---|
| MKHotelA | MKHotel2250 | Administrator |
| MKHotelB | 12345678u1 | Staff |
| MKHotelC | 12345678u2 | Staff |
| MKHotelD | 12345678u3 | Staff |

**Change these before real use.** The passwords are stored hashed (Argon2). The seed never resets an
existing password. Three ways to change them:

1. Any user: **My account** page.
2. Administrator: **Accounts → Reset password**.
3. On the server (for example if the administrator forgot): `cd backend && python -m scripts.set_password MKHotelA`

You can also set different initial passwords in `.env` (`SEED_PASSWORD_...`) before the first seed.

---


### Render deployment note (important for login sessions)

The frontend and API use separate Render subdomains. In the backend Render service,
set these environment variables:

- `CORS_ORIGINS=https://<your-frontend-service>.onrender.com`
- `COOKIE_SECURE=true`
- `DATABASE_URL` = your Render PostgreSQL internal connection URL
- `SECRET_KEY` = a strong random secret (at least 32 characters)

The API sets the login session as an HttpOnly `SameSite=None; Secure` cookie.
The frontend API client must keep `credentials: "include"` enabled. Do not add a
Bearer token header: this project authenticates with the `mk_session` cookie.

For local HTTP development, keep `COOKIE_SECURE=false` in `backend/.env`.

## 3. Features

- Login, logout, server-side sessions in an HttpOnly cookie, login rate limit, two roles.
- Menu of 27 items in ETB; administrator can add, rename, reprice, categorise, activate and deactivate.
- One order with any number of combinations, each with several foods and quantities; review before creating.
- Order numbers `AJAJA 1, 2, 3 …` issued by the server: unique, no gaps, never reused.
- Prices and names are saved on each order line, so menu changes never alter old orders.
- Order cards with combinations, subtotals, total, creator, date, live server-based timer, status and approvals.
- Approval by any of the four accounts, recorded with server time.
- Staff edit/delete only their own orders for 30 minutes; administrator any time. Enforced by the server.
- Live updates for new, edited, deleted and approved orders and menu changes, with reconnection.
- Offline: saved copy of orders and menu, saved drafts, pending queue, safe retries without duplicates.
- Administrator: dashboard, food management, order search (including deleted), daily/weekly/monthly
  sales, sales by food and by user, activity history, append-only audit log, account management.
- Search by AJAJA number, creator, status and date, with pages.
- Layouts for desktop, tablet and phone, using the supplied background photograph.

---

## 4. Business rules chosen where the specification left them open

Please check these. Each can be changed.

| Topic | What the system does |
|---|---|
| Editing an **approved** order | It returns to *Pending* and old approvals are cleared (kept in the audit log). Set `RESET_APPROVAL_ON_EDIT=false` to keep them. |
| Several approvals | The first one makes the order *Approved*. Each other account may add its own approval, once. |
| Approving your own order | Allowed. |
| Editing and prices | Food already on the order keeps its original price; newly added food uses the current price. |
| "Active orders" | Today's orders (Ethiopian time) plus any still pending. Older ones are under History. |
| Staff history | Staff see all non-deleted orders. Only the administrator sees deleted ones. |
| Sales | Pending + approved orders (also shown separately). Deleted orders are excluded and listed as their own figure. |
| "Delete" a food | Deactivates it; nothing is erased because old orders refer to it. |
| Deleting an order | The record stays (marked deleted, with who, when, reason). |

---

## 5. Project structure

```
mk-hotel/
├── README.md
├── e2e/e2e_test.py            browser tests
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/              settings, password and token security, errors
│   │   ├── database/          connection, seed
│   │   ├── models/            database tables
│   │   ├── schemas/           request validation
│   │   ├── api/               auth, foods, orders, admin, websocket endpoints
│   │   ├── services/          order rules, menu, reports, audit
│   │   ├── repositories/      order queries
│   │   ├── websocket/         live-update broadcaster
│   │   ├── middleware/        CSRF, size limit, security headers
│   │   └── utils/
│   ├── migrations/            Alembic
│   ├── scripts/set_password.py
│   ├── tests/
│   ├── requirements.txt, requirements-dev.txt, .env.example
└── frontend/
    ├── public/assets/images/hotel_background.webp
    ├── public/sw.js           keeps the app screen available offline
    ├── src/
    │   ├── components/  context/  hooks/  layouts/  pages/  services/  styles/  utils/
    │   └── features/          foods, orders, admin
    ├── tests/
    └── package.json, vite.config.js, .env.example
```

---

## 6. Database schema

| Table | Columns |
|---|---|
| users | id, username (unique), password_hash, role, is_active, created_at, updated_at |
| user_sessions | token_hash, user_id → users, created_at, expires_at |
| food_categories | id, name (unique), created_at, updated_at |
| food_items | id, name (unique, ignoring case), price > 0, category_id → food_categories, is_active, created_at, updated_at |
| order_counter | id, last_number |
| orders | id, sequential_order_number (unique), creator_id → users, status, total_amount, version, created_at, updated_at, deleted_at, deleted_by_id → users, delete_reason |
| order_combinations | id, order_id → orders, combination_number (unique per order) |
| order_items | id, combination_id → order_combinations, food_item_id → food_items, food_name_snapshot, unit_price_snapshot, quantity > 0, subtotal |
| approvals | id, order_id → orders, user_id → users, approved_at; unique (order_id, user_id) |
| audit_logs | id, user_id → users, action, entity_type, entity_id, previous_data, new_data, meta, created_at; updates and deletes blocked by a trigger |
| idempotency_keys | user_id + key (primary key), request_hash, order_id → orders, created_at |

---

## 7. API

Interactive documentation: **http://localhost:8000/api/docs**

Every `POST`, `PUT` and `DELETE` must send the header `X-Requested-With: mk-hotel`.
Errors look like `{"code": "...", "message": "..."}`.

| Method and path | Who | Purpose |
|---|---|---|
| POST /api/auth/login | anyone | `{username, password}` |
| POST /api/auth/logout | anyone | end the session |
| GET /api/auth/me | signed in | current account |
| POST /api/auth/change-password | signed in | `{current_password, new_password}` |
| GET /api/foods | signed in | menu (admin also sees inactive) |
| GET /api/categories | signed in | category names |
| POST /api/foods | admin | `{name, price, category, is_active}` |
| PUT /api/foods/{id} | admin | update |
| DELETE /api/foods/{id} | admin | deactivate |
| GET /api/orders | signed in | `view=active\|history\|deleted`, `number`, `creator`, `status`, `date_from`, `date_to`, `page`, `page_size` |
| GET /api/orders/{id} | signed in | one order |
| POST /api/orders | signed in | `{combinations:[{items:[{food_id, quantity}]}]}` + header `Idempotency-Key` |
| PUT /api/orders/{id} | owner ≤30 min, admin | same body + `version` |
| DELETE /api/orders/{id} | owner ≤30 min, admin | `{version, reason}` |
| POST /api/orders/{id}/approve?version=n | signed in | approve |
| GET /api/admin/dashboard | admin | totals, recent orders and activity |
| GET /api/admin/reports/sales | admin | `date_from`, `date_to` |
| GET /api/admin/reports/foods | admin | sales by food |
| GET /api/admin/activities | admin | order activity |
| GET /api/admin/audit-logs | admin | audit log |
| GET /api/admin/users | admin | accounts |
| PUT /api/admin/users/{id} | admin | `{new_password?, is_active?}` |
| WS /api/ws | signed in | events `order.created/updated/deleted/approved`, `menu.updated` |

---

## 8. Production deployment

Use **one address** for the app and API, with **HTTPS**. HTTPS is required for secure cookies and for
reopening the app while offline (browsers allow that only on HTTPS or `localhost`).

```bash
# 1. build the frontend
cd frontend && npm ci && npm run build

# 2. in backend/.env
#    COOKIE_SECURE=true
#    CORS_ORIGINS=https://orders.example.com
#    FRONTEND_DIST=../frontend/dist

# 3. start the server: ONE process
cd ../backend && source .venv/bin/activate
alembic upgrade head && python -m app.database.seed
uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers
```

Put an HTTPS proxy in front. With [Caddy](https://caddyserver.com) the whole `Caddyfile` is:

```
orders.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

Keep it running with a service, for example `/etc/systemd/system/mkhotel.service`:

```ini
[Unit]
After=network.target postgresql.service

[Service]
User=mkhotel
WorkingDirectory=/opt/mk-hotel/backend
ExecStart=/opt/mk-hotel/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers
Restart=always

[Install]
WantedBy=multi-user.target
```

Run **one** backend process: live updates and the login rate limit are held in memory.

**Back up every day:** `pg_dump -Fc -h localhost -U mkhotel mkhotel > mkhotel-$(date +%F).dump`

If you host the frontend and API on different addresses, set `VITE_API_URL` before building and
`CORS_ORIGINS` on the backend. Both must be on the same site (for example `app.example.com` and
`api.example.com`), otherwise the browser will not send the login cookie.

---

## 9. Tests

```bash
# backend (create the test database once: CREATE DATABASE mkhotel_test OWNER mkhotel;)
cd backend
pip install -r requirements-dev.txt
export TEST_DATABASE_URL=postgresql+psycopg://mkhotel:YOURPASSWORD@localhost:5432/mkhotel_test
pytest            # WIPES the test database
# Windows PowerShell: $env:TEST_DATABASE_URL="postgresql+psycopg://..."

# frontend calculations
cd ../frontend && npm test

# browser tests: run against a TEST installation only, they create and delete orders
pip install playwright && playwright install chromium
BASE_URL=http://localhost:8000 python ../e2e/e2e_test.py
```
The browser test needs the built frontend served by the backend (`FRONTEND_DIST`) and the initial passwords.

See **TEST_RESULTS.md** for the results and **section 10** for what is not covered.

---

## 10. Limitations

- Not tested on a physical iPhone or Android phone, or in Safari or Firefox. Phone and tablet layouts were
  checked in Chromium at those screen sizes.
- Not tested on Windows, or deployed to a real server with HTTPS.
- One backend process only (enough for a hotel; several would need a shared message broker).
- Offline: you must have logged in once on that device while online. Admin pages and history need a connection.
- If a connection drops while an **edit or delete** is being sent, the retry may report a conflict even
  though the first attempt worked. Check the order, then discard the waiting item. New orders are never duplicated.
- An edit or delete queued offline is refused if the 30 minutes have passed by the time it reaches the server.
- The background photo is tall (portrait), so wide screens show a cropped band of it.
- The interface is in English only.
- There is no receipt printing or payment handling; neither was in the specification.
- This was built from your written specification. The original mobile app's source code was not available,
  so compare the behaviour with your app before relying on it.
