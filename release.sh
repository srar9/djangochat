#!/bin/bash
# Release script: se ejecuta antes de arrancar el servidor en Railway.
set -e

echo "==> Migrating database..."
python manage.py migrate --noinput

echo "==> Collecting static files..."
python manage.py collectstatic --noinput

# OPCIONAL: cargar datos demo solo si no existen usuarios aún
if [ "$SEED_DEMO_DATA" = "true" ]; then
  echo "==> Seeding demo data (SEED_DEMO_DATA=true)..."
  python seed_data.py || echo "Seed skipped (already exists)"
fi

echo "==> Release complete."
