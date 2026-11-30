import hashlib
import hmac
import json
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Transaction


class TransactionStatusSecurityTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username='payment-owner@example.test',
            email='payment-owner@example.test',
            password='ClientPass123!',
        )
        self.owner.profile.phone = '22890123456'
        self.owner.profile.save(update_fields=['phone'])
        self.other_user = User.objects.create_user(
            username='payment-other@example.test',
            email='payment-other@example.test',
            password='ClientPass123!',
        )
        self.transaction = Transaction.objects.create(
            transref='TX-SECURE-001',
            method=Transaction.METHOD_TOGOCEL,
            phone='90123456',
            amount=5300,
            firstname='Prénom privé',
            lastname='Nom privé',
        )

    def test_anonymous_request_is_rejected(self):
        response = self.client.post(
            '/api/payments/status/',
            {'transref': self.transaction.transref},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('payments.views.check_transaction_status')
    def test_unrelated_user_cannot_probe_or_trigger_provider(self, check_status):
        self.client.force_authenticate(self.other_user)

        response = self.client.post(
            '/api/payments/status/',
            {'transref': self.transaction.transref},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        check_status.assert_not_called()

    @patch('payments.views.check_transaction_status')
    def test_owner_receives_minimal_status_without_pii_or_provider_payload(self, check_status):
        self.transaction.status = Transaction.STATUS_SUCCESS
        check_status.return_value = (
            self.transaction,
            {'provider_secret': 'ne doit pas sortir'},
        )
        self.client.force_authenticate(self.owner)

        response = self.client.post(
            '/api/payments/status/',
            {'transref': self.transaction.transref},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            set(response.data['transaction']),
            {'transref', 'status', 'updated_at'},
        )
        self.assertNotIn('qospay_response', response.data)
        self.assertNotIn('phone', response.data['transaction'])
        self.assertNotIn('amount', response.data['transaction'])
        self.assertNotIn('firstname', response.data['transaction'])
        self.assertNotIn('lastname', response.data['transaction'])

    @override_settings(QOSPAY_WEBHOOK_SECRET='')
    @patch('payments.views.check_transaction_status')
    def test_legacy_webhook_fails_closed_without_secret(self, check_status):
        response = self.client.post(
            '/api/payments/webhook/',
            {'transref': self.transaction.transref},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        check_status.assert_not_called()

    @override_settings(
        QOSPAY_WEBHOOK_SECRET='test-webhook-secret',
        QOSPAY_WEBHOOK_TOLERANCE_SECONDS=300,
    )
    @patch('payments.views.check_transaction_status')
    def test_legacy_webhook_rejects_stale_signed_event(self, check_status):
        payload = {'transref': self.transaction.transref}
        body = json.dumps(payload, separators=(',', ':'))
        event_id = 'stale-event-1'
        timestamp = str(int((timezone.now() - timedelta(minutes=10)).timestamp()))
        signature = hmac.new(
            b'test-webhook-secret',
            f'{timestamp}.{event_id}.'.encode() + body.encode(),
            hashlib.sha256,
        ).hexdigest()

        response = self.client.post(
            '/api/payments/webhook/',
            body,
            content_type='application/json',
            HTTP_X_QOS_SIGNATURE=f'sha256={signature}',
            HTTP_X_QOS_EVENT_ID=event_id,
            HTTP_X_QOS_TIMESTAMP=timestamp,
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        check_status.assert_not_called()
