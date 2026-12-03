from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from payments.models import OutboxEvent


def _publish(event):
    if event.topic != 'payment.confirmed':
        raise ValueError('Unsupported outbox topic')

    from transport.models import Notification, Reservation

    reservation = Reservation.objects.select_related('user').get(
        pk=event.payload['reservation_id'],
    )
    if reservation.user_id:
        Notification.objects.create(
            user=reservation.user,
            type='payment_confirmation',
            title='Paiement confirmé',
            message=f'Votre paiement {reservation.reference_evex} est confirmé.',
        )


@shared_task(name='payments.dispatch_outbox')
def dispatch_outbox(batch_size=100):
    event_ids = list(
        OutboxEvent.objects.filter(
            status=OutboxEvent.STATUS_PENDING,
            available_at__lte=timezone.now(),
        ).order_by('created_at').values_list('pk', flat=True)[:batch_size]
    )
    published = 0
    for event_id in event_ids:
        try:
            with transaction.atomic():
                event = OutboxEvent.objects.select_for_update().get(pk=event_id)
                if event.status != OutboxEvent.STATUS_PENDING:
                    continue
                _publish(event)
                event.status = OutboxEvent.STATUS_PUBLISHED
                event.published_at = timezone.now()
                event.attempts += 1
                event.last_error = ''
                event.save(update_fields=['status', 'published_at', 'attempts', 'last_error'])
                published += 1
        except Exception as exc:
            with transaction.atomic():
                event = OutboxEvent.objects.select_for_update().get(pk=event_id)
                event.attempts += 1
                event.last_error = type(exc).__name__
                if event.attempts >= 10:
                    event.status = OutboxEvent.STATUS_FAILED
                else:
                    delay = min(2 ** event.attempts, 300)
                    event.available_at = timezone.now() + timedelta(seconds=delay)
                event.save(update_fields=['attempts', 'last_error', 'status', 'available_at'])
    return published
