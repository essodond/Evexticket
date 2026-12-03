import json
import logging
from unittest import TestCase

from .json_logging import JsonFormatter


class JsonFormatterTests(TestCase):
    def test_outputs_machine_readable_log_with_request_id(self):
        record = logging.LogRecord(
            name='evex.test',
            level=logging.INFO,
            pathname=__file__,
            lineno=12,
            msg='Paiement contrôlé reference=%s',
            args=('EVEX-TEST-001',),
            exc_info=None,
        )
        record.request_id = 'request-123'

        payload = json.loads(JsonFormatter().format(record))

        self.assertEqual(payload['level'], 'INFO')
        self.assertEqual(payload['logger'], 'evex.test')
        self.assertEqual(payload['request_id'], 'request-123')
        self.assertEqual(
            payload['message'],
            'Paiement contrôlé reference=EVEX-TEST-001',
        )
        self.assertIn('timestamp', payload)
