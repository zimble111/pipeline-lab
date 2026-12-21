#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
version="${1:?Передайте версию X.Y.Z}"
owner="${2:?Передайте логин GitHub строчными буквами}"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ && "$owner" =~ ^[a-z0-9-]+$ ]]
host="${ARTIFACTORY_DOCKER:-localhost:8081}"
server="${JF_SERVER_ID:-lab}"
source_image="$host/docker/$owner/pipeline-lab:$version"
stage_image="$host/docker-staging-local/pipeline-lab:$version"
release_image="$host/docker-release-local/pipeline-lab:$version"

docker pull "$source_image"
docker tag "$source_image" "$stage_image"
docker push "$stage_image"

export RELEASE_VERSION="$version"
docker compose -f docker-compose.staging.yml pull
docker compose -f docker-compose.staging.yml up -d --force-recreate
trap 'docker compose -f docker-compose.staging.yml down' EXIT
python3 scripts/check_http.py http://127.0.0.1:8083 "$version"

jf rt docker-promote pipeline-lab docker-staging-local docker-release-local \
  --source-tag="$version" --copy=true --server-id="$server"
jf rt s "docker-release-local/pipeline-lab/$version/*" --server-id="$server"

docker pull "$release_image"
stage_id="$(docker image inspect -f '{{.Id}}' "$stage_image")"
release_id="$(docker image inspect -f '{{.Id}}' "$release_image")"
[[ "$stage_id" == "$release_id" ]]
printf 'Image ID совпал: %s\n' "$release_id"
