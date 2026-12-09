#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
docker run --rm -d --name nginx-p5 -p "${HTTP_PORT:-80}:80" \
  -v "$(pwd)/html:/usr/share/nginx/html:ro" nginx
