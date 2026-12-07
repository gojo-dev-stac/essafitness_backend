#!/bin/sh
set -eu

echo "[essa-fitness] running migrations..."
python manage.py migrate --noinput

# Agar aap chahte hain ke har baar admin auto-create ho, to yeh command rakh sakte hain.
# python manage.py create_admin

echo "[essa-fitness] collecting static files..."
python manage.py collectstatic --noinput

echo "[essa-fitness] starting gunicorn on :8000"
exec gunicorn config.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers "${GUNICORN_WORKERS:-2}" \
  --threads "${GUNICORN_THREADS:-4}" \
  --timeout "${GUNICORN_TIMEOUT:-60}" \
  --access-logfile - \
  --error-logfile -