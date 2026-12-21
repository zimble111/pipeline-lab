#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export RELEASE_VERSION="${1:?Передайте версию X.Y.Z}"
[[ "$RELEASE_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
export LAB_PORT="${LAB_PORT:-8080}"
python3 - "$RELEASE_VERSION" "$LAB_PORT" <<'PY'
import os
import subprocess
import sys
import time

version, port = sys.argv[1:]
base = ["docker", "compose", "-f", "docker-compose.deploy.yml"]
start = time.monotonic()
subprocess.run([*base, "pull"], check=True, timeout=60, env=os.environ)
remaining = max(0.1, 60 - (time.monotonic() - start))
subprocess.run(
    [*base, "up", "-d", "--force-recreate", "--pull", "never"],
    check=True, timeout=remaining, env=os.environ,
)
remaining = max(0.1, 60 - (time.monotonic() - start))
subprocess.run(
    [sys.executable, "scripts/check_http.py", f"http://127.0.0.1:{port}", version,
     "--timeout", str(remaining)],
    check=True, timeout=remaining,
)
elapsed = time.monotonic() - start
print(f"Время pull + пересоздание контейнера + проверка HTTP: {elapsed:.2f} с")
if elapsed >= 60:
    sys.exit("Лимит 60 с превышен")
subprocess.run([*base, "ps"], check=True, env=os.environ)
PY
