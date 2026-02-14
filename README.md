# Pain Management SMS Tracker

A lightweight Flask app for logging pain levels and reviewing trends over weeks/months.

## Features

- **Automated SMS check-ins** at:
  - Morning (8:00)
  - Noon (12:00)
  - Evening (20:00)
- **Incoming SMS parsing** for pain level (`1-10`) and optional notes.
- **Manual logging form** from the web UI.
- **Dashboard** for recent logs + daily averages.
- **SQLite storage** for easy local operation.

## Quick start

1. Create and activate a virtual environment.

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment:

   ```bash
   cp .env.example .env
   # Fill in Twilio + phone numbers
   ```

4. Run:

   ```bash
   python app.py
   ```

5. Open: `http://localhost:5000`

---

## How to test that it works

Below is a practical, incremental test plan.

### 1) Syntax check

```bash
python -m py_compile app.py
```

### 2) Automated endpoint tests (local)

```bash
python -m unittest discover -s tests -v
```

These tests verify:
- Dashboard loads.
- Manual entry succeeds/fails correctly.
- SMS webhook parses valid messages.
- SMS webhook rejects invalid messages.

### 3) Manual UI check

Start app:

```bash
python app.py
```

Then in a second terminal:

```bash
curl -i -X POST http://127.0.0.1:5000/log -d "pain_level=6" -d "note=afternoon stiffness"
```

Refresh `http://127.0.0.1:5000` and confirm:
- Latest value updates.
- Daily summary includes the new entry.
- Recent logs table includes the note.

### 4) Manual SMS webhook simulation (without Twilio)

With app running:

```bash
curl -i -X POST http://127.0.0.1:5000/sms/incoming -d "Body=8 pain in lower back"
```

Expected:
- HTTP 200.
- XML body containing `Recorded. Thanks for checking in.`
- New row appears on dashboard with `source` = `sms`.

Invalid payload test:

```bash
curl -i -X POST http://127.0.0.1:5000/sms/incoming -d "Body=feeling bad today"
```

Expected:
- HTTP 200.
- XML body asking you to send a number from 1-10.

### 5) Twilio live test (real SMS)

1. Expose your local server:

   ```bash
   ngrok http 5000
   ```

2. In Twilio Console for your number, set incoming message webhook to:
   - `POST https://<your-ngrok-domain>/sms/incoming`

3. Send an SMS to your Twilio number, for example:
   - `7 sore after gym`

4. Confirm it appears in dashboard.

### 6) Scheduled prompt verification

The app schedules prompts for `08:00`, `12:00`, `20:00` in `TIMEZONE`.

To test immediately without waiting, call:

```bash
curl -i -X POST http://127.0.0.1:5000/send-prompts
```

Expected:
- JSON `{"status":"ok", ...}`.
- SMS is sent if Twilio credentials are valid.

---

## Twilio webhook

Set your Twilio incoming message webhook to:

- `POST https://<your-domain>/sms/incoming`

Use ngrok or a deployed URL if running locally.

## Prompt schedule

The app schedules SMS prompt jobs in local app time (default `UTC`):

- `08:00`
- `12:00`
- `20:00`

Set `TIMEZONE` in `.env` (example: `America/New_York`) to align schedule with your day.

## Endpoints

- `GET /` — dashboard
- `POST /log` — manual pain entry
- `POST /sms/incoming` — Twilio webhook for replies
- `POST /send-prompts` — trigger check-in SMS immediately
