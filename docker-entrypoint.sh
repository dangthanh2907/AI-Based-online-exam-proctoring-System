#!/bin/sh
set -e
mkdir -p "${DJANGO_DATA_DIR:-/data}"
python manage.py migrate --noinput
# Chỉ dùng cho demo: tạo tài khoản mẫu (admin/teacher/student) với mật khẩu công khai.
if [ "${DEMO_SEED:-0}" = "1" ]; then python manage.py seed_demo --force; fi
# Một worker nhiều luồng: pipeline AI giữ trạng thái theo từng phiên thi trong bộ nhớ của tiến trình.
exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers 1 \
    --threads "${GUNICORN_THREADS:-8}" \
    --timeout "${GUNICORN_TIMEOUT:-120}" \
    --access-logfile -