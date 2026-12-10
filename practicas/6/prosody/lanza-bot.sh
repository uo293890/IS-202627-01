#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
test -f ../.cache/bot.env
docker run --rm -d --name bot-xmpp --network pruebas \
  --env-file ../.cache/bot.env -e BOT_JID=bot@ingserv99/docker \
  -v "$(pwd)/etc/prosody/certs/ingserv99.crt:/certs/ingserv99.crt:ro" \
  is6-bot:1.0
