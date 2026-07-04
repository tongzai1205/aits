#!/bin/bash
set -e

echo "Waiting for PostgreSQL..."
while ! python -c "import psycopg2; psycopg2.connect(host='${DB_HOST:-db}', port='${DB_PORT:-5432}', dbname='${DB_NAME:-aits}', user='${DB_USER:-aits}', password='${DB_PASSWORD:-aits123}')" 2>/dev/null; do
    sleep 1
done
echo "PostgreSQL is ready!"

python manage.py migrate --noinput
python manage.py collectstatic --noinput 2>/dev/null || true

exec "$@"
