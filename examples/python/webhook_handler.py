"""Receive HeyRuby webhooks (request.completed / request.failed / request.canceled).

Submit jobs with a "webhook_url" (https, public host, port 443 or 1024+), or add an account
endpoint on the Webhooks page. Run this behind HTTPS, for example with a tunnel.

    export HEYRUBY_WEBHOOK_SECRET=whsec_...
    pip install -r requirements.txt
    python webhook_handler.py

Docs: https://platform.heyruby.studio/docs/webhooks
Signature header: HeyRuby-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256 of "<t>." + raw body>
"""
import hashlib
import hmac
import os
import time

from flask import Flask, request

app = Flask(__name__)
SECRET = os.environ.get("HEYRUBY_WEBHOOK_SECRET", "")
seen_event_ids = set()  # use a database in production; the same id is sent on every retry


def verify(secret: str, header: str, raw_body: bytes) -> bool:
    """Check the signature on the raw body and refuse timestamps more than 5 minutes off."""
    try:
        parts = dict(p.split("=", 1) for p in header.split(","))
        good = hmac.new(secret.encode(), parts["t"].encode() + b"." + raw_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(good, parts.get("v1", "")) and abs(time.time() - int(parts["t"])) <= 300
    except (KeyError, ValueError):
        return False


@app.post("/heyruby/webhook")
def webhook():
    raw = request.get_data()  # raw bytes, before any JSON parsing
    if not SECRET or not verify(SECRET, request.headers.get("HeyRuby-Signature", ""), raw):
        return "invalid signature", 401

    event = request.get_json(force=True)
    if event["id"] in seen_event_ids:  # drop duplicates
        return "", 200
    seen_event_ids.add(event["id"])

    data = event["data"]
    if event["type"] == "request.completed":
        # Signed mp4 link, valid at least 7 days: copy the file to your own storage.
        print("Done", data["request_id"], data["output"]["video"]["url"])
    elif event["type"] == "request.failed":
        print("Failed (refunded)", data["request_id"], data.get("error"))
    elif event["type"] == "request.canceled":
        print("Canceled", data["request_id"])

    return "", 200  # answer 2xx within 10 s, then do the heavy work elsewhere


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
