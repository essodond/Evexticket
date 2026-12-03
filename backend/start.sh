#!/usr/bin/env bash
# Script de démarrage pour Render
set -o errexit

echo "=== STARTING SERVER ==="
echo "Starting Gunicorn..."
exec gunicorn togotrans_api.wsgi:application --bind 0.0.0.0:${PORT:-8000}
