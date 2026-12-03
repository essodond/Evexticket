import os
import json
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase


BACKEND_DIR = Path(__file__).resolve().parent.parent


class DeploymentBootstrapSecurityTests(SimpleTestCase):
    def test_release_only_runs_migrations(self):
        procfile = (BACKEND_DIR / 'Procfile').read_text(encoding='utf-8')
        release = next(line for line in procfile.splitlines() if line.startswith('release:'))

        self.assertIn('manage.py migrate --no-input', release)
        self.assertNotIn('create_superuser', release)

    def test_superuser_bootstrap_requires_explicit_opt_in(self):
        environment = os.environ.copy()
        environment.pop('EVEX_ALLOW_SUPERUSER_BOOTSTRAP', None)

        result = subprocess.run(
            [sys.executable, 'create_superuser.py'],
            cwd=BACKEND_DIR,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Bootstrap administrateur désactivé', result.stderr)

    def test_legacy_model_source_has_no_default_pin(self):
        legacy_source = (BACKEND_DIR / 'transport' / 'models.py').read_text(encoding='utf-8')
        self.assertNotIn("make_password('1234')", legacy_source)

    def test_web_startup_has_no_database_or_account_mutation(self):
        start_script = (BACKEND_DIR / 'start.sh').read_text(encoding='utf-8')

        self.assertNotIn('manage.py migrate', start_script)
        self.assertNotIn('create_superuser', start_script)
        self.assertIn('${PORT:-8000}', start_script)

    def test_container_runs_as_non_root_through_safe_startup(self):
        dockerfile = (BACKEND_DIR / 'Dockerfile').read_text(encoding='utf-8')

        self.assertIn('USER evex', dockerfile)
        self.assertIn('HEALTHCHECK', dockerfile)
        self.assertIn('CMD ["bash", "start.sh"]', dockerfile)

    def test_platforms_run_migrations_only_in_predeploy(self):
        railway = json.loads((BACKEND_DIR / 'railway.json').read_text(encoding='utf-8'))
        render = (BACKEND_DIR / 'render.yaml').read_text(encoding='utf-8')

        self.assertEqual(
            railway['deploy']['preDeployCommand'],
            'python manage.py migrate --no-input',
        )
        self.assertEqual(railway['deploy']['startCommand'], 'bash start.sh')
        self.assertEqual(railway['deploy']['healthcheckPath'], '/health/ready/')
        self.assertIn('preDeployCommand: "python manage.py migrate --no-input"', render)
        self.assertNotIn('create_superuser.py', render)
