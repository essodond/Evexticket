from django.core.management.base import BaseCommand

from transport.services.reservation_service import liberer_sieges_expires


class Command(BaseCommand):
    help = 'Expire les réservations mobiles échues et libère leurs sièges.'

    def handle(self, *args, **options):
        count = liberer_sieges_expires()
        self.stdout.write(self.style.SUCCESS(f'{count} réservation(s) expirée(s).'))
