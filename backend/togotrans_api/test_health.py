from unittest.mock import patch

from django.test import SimpleTestCase


class HealthEndpointTests(SimpleTestCase):
    def test_liveness_does_not_require_database(self):
        with patch('togotrans_api.health.connection.ensure_connection') as connect:
            response = self.client.get('/health/live/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})
        connect.assert_not_called()

    def test_readiness_requires_database(self):
        with patch('togotrans_api.health.connection.ensure_connection') as connect:
            response = self.client.get('/health/ready/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ready'})
        connect.assert_called_once_with()

    def test_readiness_fails_without_leaking_error_details(self):
        with patch(
            'togotrans_api.health.connection.ensure_connection',
            side_effect=RuntimeError('secret database detail'),
        ):
            response = self.client.get('/health/ready/')

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {'status': 'unavailable'})
        self.assertNotIn('secret database detail', response.content.decode())
