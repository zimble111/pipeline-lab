"""Проверка процесса по HTTP, а не только Python-функций."""

import argparse
import json
import time
from urllib.error import URLError
from urllib.request import urlopen


def get_json(url):
    with urlopen(url, timeout=1) as response:
        return json.load(response)


def wait_until_ready(base, deadline):
    while True:
        try:
            status = get_json(f"{base}/health")
        except (URLError, TimeoutError) as error:
            if time.monotonic() >= deadline:
                raise RuntimeError(f"/health не отвечает: {error}") from error
            time.sleep(0.25)
            continue
        if status != {"status": "ok"}:
            raise RuntimeError(f"неожиданный ответ /health: {status!r}")
        return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("version")
    parser.add_argument("--timeout", type=float, default=20)
    options = parser.parse_args()
    base = options.url.rstrip("/")
    started = time.monotonic()
    try:
        health = wait_until_ready(base, started + options.timeout)
        app = get_json(f"{base}/")
        if not isinstance(app, dict) or app.get("version") != options.version:
            raise RuntimeError(f"ожидалась версия {options.version}, получено {app!r}")
    except (RuntimeError, ValueError, URLError, TimeoutError) as error:
        parser.exit(1, f"Smoke не пройден: {error}\n")
    print(json.dumps({"health": health, "app": app}, ensure_ascii=False))
    print(f"Проверка версии и health: {time.monotonic() - started:.2f} с")


if __name__ == "__main__":
    main()
