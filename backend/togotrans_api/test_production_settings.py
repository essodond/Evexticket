import json
import os
import subprocess
import sys

from django.test import SimpleTestCase


class ProductionSettingsTest(SimpleTestCase):
    def production_environment(self, **updates):
        environment = os.environ.copy()
        environment.update({
            'DEBUG': 'False',
            'SECRET_KEY': 'production-test-secret-key-000000000000000000000000000000000',
            'CORS_ALLOW_ALL': 'False',
            'CORS_ALLOWED_ORIGINS': '',
            'CORS_EXTRA_ORIGINS': '',
            'CSRF_TRUSTED_ORIGINS': '',
            **updates,
        })
        return environment

    def test_short_secret_prevents_production_startup(self):
        environment = self.production_environment(SECRET_KEY='too-short')

        result = subprocess.run(
            [sys.executable, 'manage.py', 'check'],
            cwd=os.path.dirname(os.path.dirname(__file__)),
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn('au moins 50', result.stderr)

    def test_cors_allow_all_prevents_production_startup(self):
        result = subprocess.run(
            [sys.executable, 'manage.py', 'check'],
            cwd=os.path.dirname(os.path.dirname(__file__)),
            env=self.production_environment(CORS_ALLOW_ALL='True'),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn('CORS_ALLOW_ALL doit rester False', result.stderr)

    def test_insecure_cors_origin_prevents_production_startup(self):
        result = subprocess.run(
            [sys.executable, 'manage.py', 'check'],
            cwd=os.path.dirname(os.path.dirname(__file__)),
            env=self.production_environment(CORS_ALLOWED_ORIGINS='http://insecure.example'),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn('doivent utiliser HTTPS', result.stderr)

    def test_production_defaults_exclude_local_and_regex_origins(self):
        script = (
            'import json; '
            'from django.conf import settings; '
            'print(json.dumps({'
            '"origins": settings.CORS_ALLOWED_ORIGINS, '
            '"regexes": settings.CORS_ALLOWED_ORIGIN_REGEXES, '
            '"csrf": settings.CSRF_TRUSTED_ORIGINS}))'
        )
        result = subprocess.run(
            [sys.executable, '-c', script],
            cwd=os.path.dirname(os.path.dirname(__file__)),
            env=self.production_environment(DJANGO_SETTINGS_MODULE='togotrans_api.settings'),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        settings = json.loads(result.stdout)
        self.assertEqual(settings['regexes'], [])
        self.assertTrue(all(origin.startswith('https://') for origin in settings['origins']))
        self.assertFalse(any('localhost' in origin or '127.0.0.1' in origin for origin in settings['origins']))
        self.assertTrue(all(origin.startswith('https://') for origin in settings['csrf']))
