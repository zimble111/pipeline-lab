import os

from flask import Flask


def make_app(*, version: str | None = None, channel: str | None = None) -> Flask:
    app = Flask(__name__)
    build = version if version is not None else os.getenv("APP_VERSION", "dev")
    lane = channel if channel is not None else os.getenv("APP_CHANNEL", "")

    @app.get("/")
    def index():
        payload = {"service": "release-lab", "version": build}
        if lane:
            payload["channel"] = lane
            payload["health_path"] = "/health"
        return payload

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app
