FROM python:3.12.3-slim

WORKDIR /app

# Installer les dépendances système
RUN apt-get update && apt-get install -y \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/* \
    && addgroup --system evex \
    && adduser --system --ingroup evex evex

# Copier requirements
COPY requirements.txt .

# Installer les dépendances Python
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copier le code
COPY --chown=evex:evex . .

# Collecter les fichiers statiques
RUN DEBUG=True python manage.py collectstatic --no-input

USER evex

# Exposer le port
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/health/live/' % os.environ.get('PORT', '8000'), timeout=3)" || exit 1

# Utiliser le même démarrage que Render/Railway, avec un port 8000 par défaut.
CMD ["bash", "start.sh"]
