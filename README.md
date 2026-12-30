# HORIC MESSENGER

Android messenger client (Kotlin + Jetpack Compose) and FastAPI backend.

## Backend

```bash
cd server
python -m venv .venv
# activate the venv, then:
pip install -r requirements.txt
export JWT_SECRET='replace-with-a-long-random-secret'
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `/health` and `/docs`. Deploy the `server` directory as a Python web service. Free hosting may sleep and ephemeral SQLite storage may be lost; use managed PostgreSQL for persistent accounts.

## Android

Open `android/` in Android Studio. Set `ApiFactory.BASE_URL` in `android/app/src/main/java/com/horic/messenger/data/Api.kt` to your deployed HTTPS backend URL. Build with `./gradlew assembleDebug`.

## MVP scope

Phone-number login (number is an account identifier; SMS verification is not configured), invite keys, profiles, contacts, direct text messages, dark UI and privacy toggle. No E2E encryption, voice/video calls, media uploads, groups or push notifications yet. Do not use for sensitive conversations before a security audit.
