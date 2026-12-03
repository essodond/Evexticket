from unittest.mock import patch

from django.test import TestCase

from payments.models import OutboxEvent
from payments.tasks import dispatch_outbox


class OutboxDispatchTest(TestCase):
    def test_event_is_published_only_once(self):
        event = OutboxEvent.objects.create(
            event_key='payment-confirmed:test',
            topic='payment.confirmed',
            payload={'reservation_id': 'unused-by-mock'},
        )

        with patch('payments.tasks._publish') as publish:
            self.assertEqual(dispatch_outbox.run(), 1)
            self.assertEqual(dispatch_outbox.run(), 0)

        event.refresh_from_db()
        self.assertEqual(event.status, OutboxEvent.STATUS_PUBLISHED)
        self.assertEqual(event.attempts, 1)
        publish.assert_called_once()
