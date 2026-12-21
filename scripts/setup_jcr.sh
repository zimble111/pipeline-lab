#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p .lab-local
if [[ ! -s .lab-local/master.key ]]; then
  openssl rand -hex 32 > .lab-local/master.key
fi
# Контейнер JCR работает от другого UID; доступ ограничен каталогом хозяина.
chmod 444 .lab-local/master.key
if [[ ! -s .lab-local/settings.env ]]; then
  printf 'DB_PASSWORD=%s\n' "$(openssl rand -hex 24)" > .lab-local/settings.env
fi
docker compose --env-file .lab-local/settings.env -f docker-compose.jcr.yml up -d
