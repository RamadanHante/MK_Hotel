# The Grand Aurelia – Hotel Food Ordering System

Flutter app (`mobile/`) + FastAPI server (`backend/`).
Accounts: `user1`, `user2`, `user3`, `admin`.

## 1. Start the server (Windows)

```
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

On the first run it creates the database, the 27 foods and the 4 accounts with random passwords.
The passwords are printed and saved in `backend/initial_credentials.txt` – write them down, then delete the file.
Change a password later: `python set_password.py admin MyNewPassword`.

Check it works: open http://localhost:8000/docs

## 2. Run the app

```
cd mobile
flutter create . --platforms=android --project-name grand_aurelia_orders
python patch_android.py
flutter pub get
flutter run
```

On the login screen set **Server address**:
- Android emulator: `http://10.0.2.2:8000`
- Real phone (same Wi-Fi as the PC): `http://YOUR-PC-IP:8000` (find it with `ipconfig`; allow port 8000 in Windows Firewall)

Optional: save your restaurant photo as `mobile/assets/images/bg.jpg` to show it faintly behind the screens.

## How it works
- Every order is saved on the phone first (SQLite). If there is no network it waits and syncs automatically; the server ignores duplicates.
- The server (SQLite file `backend/hotel.db`) is the single source of truth; order numbers come from it and are never reused.
- WebSocket pushes changes, so the other users see new/approved orders within a second.
- Timers are calculated from the saved creation time, so they never reset.
- Food price changes only affect new orders; old orders keep their prices.
- Deletes are soft: the admin can see and restore them, and everything is in the Activity log.

## Back up
Copy `backend/hotel.db` regularly.
