import os
import sys

if os.environ.get('EVEX_ALLOW_SUPERUSER_BOOTSTRAP') != '1':
    sys.exit(
        'Bootstrap administrateur désactivé. Utilisez createsuperuser manuellement '
        'ou définissez EVEX_ALLOW_SUPERUSER_BOOTSTRAP=1 pour une exécution ponctuelle.'
    )

username = os.environ.get('DJANGO_SUPERUSER_USERNAME')
email = os.environ.get('DJANGO_SUPERUSER_EMAIL')
password = os.environ.get('DJANGO_SUPERUSER_PASSWORD')
if not all([username, email, password]):
    sys.exit(
        'DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_EMAIL et '
        'DJANGO_SUPERUSER_PASSWORD sont obligatoires.'
    )

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'togotrans_api.settings')
django.setup()

from django.contrib.auth.models import User

if not User.objects.filter(username=username).exists():
    User.objects.create_superuser(username=username, email=email, password=password)
    print(f"Superuser '{username}' créé avec succès.")
else:
    print(f"Superuser '{username}' existe déjà.")

