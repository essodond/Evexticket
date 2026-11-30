from datetime import datetime, timedelta

from django.conf import settings
from django.utils import timezone


def scheduled_departure(voyage):
    value = datetime.combine(voyage.date, voyage.trip.departure_time)
    if timezone.is_naive(value):
        value = timezone.make_aware(value, timezone.get_current_timezone())
    return value


def booking_is_closed(voyage, *, now=None):
    cutoff = timedelta(minutes=settings.BOOKING_CUTOFF_MINUTES)
    return scheduled_departure(voyage) <= (now or timezone.now()) + cutoff
