import json
import logging
import os
from datetime import datetime, timezone

import requests
from flask import Flask, Response, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest

PRIMARY_BACKEND_URL = os.getenv("PRIMARY_BACKEND_URL", "https://jsonplaceholder.typicode.com/todos")
FALLBACK_BACKEND_URL = os.getenv("FALLBACK_BACKEND_URL", "https://dummyjson.com/todos")
REQUEST_TIMEOUT_SECONDS = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "4"))

FALLBACK_TRIGGERED_TOTAL = Counter(
    "fallback_triggered_total",
    "How many times the fallback backend was used",
)

app = Flask(__name__)
logger = logging.getLogger("fallback-service")
logger.setLevel(logging.INFO)

stream_handler = logging.StreamHandler()
stream_handler.setLevel(logging.INFO)
logger.addHandler(stream_handler)


def log_fallback(error_message: str) -> None:
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": "fallback_triggered",
        "primary_backend": PRIMARY_BACKEND_URL,
        "fallback_backend": FALLBACK_BACKEND_URL,
        "error": error_message,
    }
    logger.info(json.dumps(payload, ensure_ascii=True))


def fetch_todos(url: str) -> dict | list:
    response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()


@app.get("/todos")
def get_todos() -> Response:
    force_fail_primary = request.args.get("force_fail_primary", "false").lower() == "true"

    try:
        if force_fail_primary:
            raise requests.RequestException("Primary backend forced to fail for testing")
        data = fetch_todos(PRIMARY_BACKEND_URL)
        return jsonify({"source": "primary", "data": data})
    except requests.RequestException as primary_error:
        FALLBACK_TRIGGERED_TOTAL.inc()
        log_fallback(str(primary_error))

        try:
            fallback_data = fetch_todos(FALLBACK_BACKEND_URL)
            return jsonify({"source": "fallback", "data": fallback_data})
        except requests.RequestException as fallback_error:
            error_payload = {
                "message": "Both primary and fallback backends failed",
                "primary_error": str(primary_error),
                "fallback_error": str(fallback_error),
            }
            return jsonify(error_payload), 502


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
