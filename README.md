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

## Setup

1. Create and activate a virtual environment.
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
