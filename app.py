import os
import re
import sqlite3
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv
from flask import Flask, Response, redirect, render_template, request, url_for
from twilio.rest import Client

load_dotenv()

app = Flask(__name__)
DB_PATH = "pain_logs.db"


def get_tz():
    return ZoneInfo(os.getenv("TIMEZONE", "UTC"))


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pain_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pain_level INTEGER NOT NULL CHECK (pain_level BETWEEN 1 AND 10),
            note TEXT,
            source TEXT NOT NULL DEFAULT 'manual',
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def insert_pain_log(pain_level: int, note: str = "", source: str = "manual"):
    now = datetime.now(tz=get_tz()).isoformat()
    conn = get_db_connection()
    conn.execute(
        "INSERT INTO pain_logs (pain_level, note, source, created_at) VALUES (?, ?, ?, ?)",
        (pain_level, note.strip(), source, now),
    )
    conn.commit()
    conn.close()


def fetch_logs(limit=500):
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT id, pain_level, note, source, created_at FROM pain_logs ORDER BY created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return rows


def send_sms(message: str):
    sid = os.getenv("TWILIO_ACCOUNT_SID")
    token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_FROM_NUMBER")
    to_number = os.getenv("PATIENT_PHONE_NUMBER")

    if not all([sid, token, from_number, to_number]):
        app.logger.warning("Twilio variables are missing; SMS was not sent.")
        return None

    client = Client(sid, token)
    return client.messages.create(body=message, from_=from_number, to=to_number)


def send_prompt_message():
    prompt = (
        "Pain check-in: What is your pain level right now on a scale from 1-10? "
        "Reply with a number (optional note after it)."
    )
    send_sms(prompt)


@app.route("/")
def index():
    logs = fetch_logs()
    daily = defaultdict(list)
    for row in logs:
        dt = datetime.fromisoformat(row["created_at"]).astimezone(get_tz())
        daily[dt.date().isoformat()].append(row["pain_level"])

    daily_summary = []
    for day, values in sorted(daily.items(), reverse=True):
        avg = round(sum(values) / len(values), 2)
        daily_summary.append({"day": day, "avg": avg, "count": len(values)})

    latest = logs[0]["pain_level"] if logs else None
    overall_avg = round(sum(r["pain_level"] for r in logs) / len(logs), 2) if logs else None
    return render_template(
        "index.html",
        logs=logs,
        daily_summary=daily_summary,
        latest=latest,
        overall_avg=overall_avg,
    )


@app.post("/log")
def log_manual():
    try:
        pain_level = int(request.form.get("pain_level", ""))
    except ValueError:
        return Response("Pain level must be an integer.", status=400)

    if pain_level < 1 or pain_level > 10:
        return Response("Pain level must be between 1 and 10.", status=400)

    note = request.form.get("note", "")
    insert_pain_log(pain_level, note=note, source="manual")
    return redirect(url_for("index"))


@app.post("/sms/incoming")
def sms_incoming():
    message_body = request.form.get("Body", "")
    match = re.search(r"\b(10|[1-9])\b", message_body)

    if not match:
        response_message = (
            "Sorry, I couldn't find a pain level from 1-10. "
            "Please reply with a number, like: 6 feeling stiff today"
        )
        return Response(
            f"""<?xml version=\"1.0\" encoding=\"UTF-8\"?>
<Response><Message>{response_message}</Message></Response>""",
            mimetype="application/xml",
        )

    pain_level = int(match.group(1))
    insert_pain_log(pain_level, note=message_body, source="sms")
    response_message = "Recorded. Thanks for checking in."
    return Response(
        f"""<?xml version=\"1.0\" encoding=\"UTF-8\"?>
<Response><Message>{response_message}</Message></Response>""",
        mimetype="application/xml",
    )


@app.post("/send-prompts")
def send_prompts_now():
    send_prompt_message()
    return {"status": "ok", "message": "Prompt sent (or attempted)."}


def configure_scheduler():
    scheduler = BackgroundScheduler(timezone=os.getenv("TIMEZONE", "UTC"))
    # 8:00 AM, 12:00 PM, 8:00 PM
    scheduler.add_job(send_prompt_message, "cron", hour=8, minute=0, id="prompt_morning", replace_existing=True)
    scheduler.add_job(send_prompt_message, "cron", hour=12, minute=0, id="prompt_noon", replace_existing=True)
    scheduler.add_job(send_prompt_message, "cron", hour=20, minute=0, id="prompt_evening", replace_existing=True)
    scheduler.start()
    return scheduler


init_db()
if os.getenv("RUN_SCHEDULER", "1") == "1":
    configure_scheduler()


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_ENV") == "development")
