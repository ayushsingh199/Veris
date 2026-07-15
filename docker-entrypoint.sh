#!/bin/sh
# Container entrypoint: fix ownership of mounted volumes, then drop from
# root to the unprivileged `app` user before running the real command.
#
# Docker named volumes (docker-compose.yml's veris-data/veris-reports)
# inherit the image's ownership the first time they're populated, so the
# Dockerfile's own `chown app:app /app/data /app/reports` is enough there.
# A platform-managed persistent disk (e.g. a Render Disk mounted at
# /app/data) does not — it's attached as a fresh volume owned by root,
# which shadows that baked-in ownership and makes /app/data unwritable by
# `app`, breaking SQLite ("unable to open database file"). This script
# re-applies ownership on every container start so both cases work.
set -e

for dir in /app/data /app/reports; do
    if [ -d "$dir" ]; then
        chown -R app:app "$dir"
    fi
done

exec gosu app "$@"
