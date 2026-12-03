from payments.models import OutboxEvent


def enqueue_payment_confirmed(reservation):
    event, _ = OutboxEvent.objects.get_or_create(
        event_key=f'payment-confirmed:{reservation.pk}',
        defaults={
            'topic': 'payment.confirmed',
            'payload': {'reservation_id': str(reservation.pk)},
        },
    )
    return event
