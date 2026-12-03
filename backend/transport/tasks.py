from celery import shared_task

from transport.services.reservation_service import liberer_sieges_expires


@shared_task(
    name='transport.release_expired_seats',
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=5,
)
def release_expired_seats():
    return liberer_sieges_expires()
