#!/bin/sh
set -e
python manage.py migrate --noinput
# Một worker nhiều luồng: pipeline AI giữ trạng thái theo từng phiên thi trong bộ nhớ của tiến trình.
exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers 1 \
    --threads "${GUNICORN_THREADS:-8}" \
    --timeout "${GUNICORN_TIMEOUT:-120}" \
    --access-logfile -