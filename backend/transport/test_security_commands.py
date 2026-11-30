import os
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase


class DisabledDemoCommandsTests(SimpleTestCase):
    def test_create_admins_is_disabled(self):
        with self.assertRaisesMessage(CommandError, 'Commande désactivée'):
            call_command('create_admins')

    def test_load_initial_data_is_disabled(self):
        with self.assertRaisesMessage(CommandError, 'Commande désactivée'):
            call_command('load_initial_data')

    def test_session_termination_requires_explicit_opt_in(self):
        from scripts.terminate_db_sessions import main

        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(SystemExit, 'Action refusée'):
                main()
