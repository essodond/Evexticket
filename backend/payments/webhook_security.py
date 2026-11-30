import hashlib
from datetime import datetime, timezone as datetime_timezone
from functools import wraps

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response

from transport.services.qos_service import valider_signature_webhook

from .models import WebhookEvent


def _reject(detail, http_status=status.HTTP_401_UNAUTHORIZED):
    return Response({'detail': detail}, status=http_status)


def secure_qos_webhook(method):
    @wraps(method)
    def wrapped(self, request, *args, **kwargs):
        event_id = str(request.headers.get('X-QOS-Event-ID') or '').strip()
        timestamp = str(request.headers.get('X-QOS-Timestamp') or '').strip()
        signature = request.headers.get('X-QOS-Signature')
        if not event_id or len(event_id) > 128 or not timestamp:
            return _reject('Métadonnées webhook invalides.')
        try:
            provider_time = datetime.fromtimestamp(
                int(timestamp),
                tz=datetime_timezone.utc,
            )
        except (ValueError, TypeError, OverflowError):
            return _reject('Métadonnées webhook invalides.')
        if abs((timezone.now() - provider_time).total_seconds()) > settings.QOSPAY_WEBHOOK_TOLERANCE_SECONDS:
            return _reject('Webhook expiré.')
        if not valider_signature_webhook(
            request.body,
            signature,
            timestamp,
            event_id,
        ):
            return _reject('Signature webhook invalide.')

        payload_hash = hashlib.sha256(request.body).hexdigest()
        with transaction.atomic():
            event, created = WebhookEvent.objects.select_for_update().get_or_create(
                provider='qospay',
                event_id=event_id,
                defaults={
                    'payload_hash': payload_hash,
                    'provider_timestamp': provider_time,
                    'status': WebhookEvent.STATUS_PROCESSING,
                },
            )
            if not created:
                if event.payload_hash != payload_hash:
                    return _reject(
                        'Identifiant webhook réutilisé avec un contenu différent.',
                        status.HTTP_409_CONFLICT,
                    )
                if event.status == WebhookEvent.STATUS_PROCESSED:
                    return Response({'received': True, 'duplicate': True})
                if event.status == WebhookEvent.STATUS_PROCESSING:
                    return Response(
                        {'received': True, 'duplicate': True, 'processing': True},
                        status=status.HTTP_202_ACCEPTED,
                    )
                event.status = WebhookEvent.STATUS_PROCESSING
                event.response_status = None
                event.processed_at = None
                event.save(update_fields=['status', 'response_status', 'processed_at'])

        try:
            response = method(self, request, *args, **kwargs)
        except Exception:
            WebhookEvent.objects.filter(pk=event.pk).update(
                status=WebhookEvent.STATUS_FAILED,
                processed_at=timezone.now(),
            )
            raise

        final_status = (
            WebhookEvent.STATUS_PROCESSED
            if 200 <= response.status_code < 300
            else WebhookEvent.STATUS_FAILED
        )
        WebhookEvent.objects.filter(pk=event.pk).update(
            status=final_status,
            response_status=response.status_code,
            processed_at=timezone.now(),
        )
        return response

    return wrapped
