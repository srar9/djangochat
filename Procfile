release: bash release.sh
web: bash -c "python manage.py migrate --noinput && python manage.py collectstatic --noinput && daphne -b 0.0.0.0 -p \$PORT chatapp.asgi:application"
