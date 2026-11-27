#!/bin/sh
set -e
flask --app wsgi db upgrade -d database/migrations
flask --app wsgi seed
exec gunicorn -w 3 --threads 2 -b 0.0.0.0:5000 wsgi:app
