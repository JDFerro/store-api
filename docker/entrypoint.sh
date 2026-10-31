#!/bin/sh
# Container entrypoint: optional one-off tasks, then hand over to the main process.
set -eu

# Demo accounts are for local development only (the CLI refuses to run in production).
if [ "${SEED_DEMO_USERS:-false}" = "true" ]; then
    python -m app.cli seed-demo-users
fi

exec "$@"
