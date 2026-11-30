from datetime import time, timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from .models import City, Company, Reservation, ScheduledTrip, Siege, Trip
from .services import reservation_service


class ReservationExpiryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='expiry-passenger',
            password='ClientPass123!',
        )
        departure = City.objects.create(name='Expiration Lomé', region='Maritime')
        arrival = City.objects.create(name='Expiration Kara', region='Kara')
        company = Company.objects.create(
            name='Expiration Transport',
            description='Test',
            address='Lomé',
            phone='90000881',
            email='expiry@example.test',
        )
        self.trip = Trip.objects.create(
            company=company,
            departure_city=departure,
            arrival_city=arrival,
            departure_time=time(8, 0),
            arrival_time=time(14, 0),
            price=6000,
            duration=360,
            capacity=40,
        )
        self.voyage = ScheduledTrip.objects.get(
            trip=self.trip,
            date=timezone.localdate() + timedelta(days=1),
        )
        self.client = APIClient()

    def make_expired_reservation(self, seat_number=3, suffix='1'):
        seat = Siege.objects.create(
            voyage=self.voyage,
            numero=seat_number,
            statut=Siege.STATUT_RESERVE_TEMP,
            reserve_at=timezone.now() - timedelta(minutes=10),
        )
        reservation = Reservation.objects.create(
            user=self.user,
            voyage=self.voyage,
            siege=seat,
            client_nom='Passager expiration',
            client_telephone='22890123456',
            montant_billet=6000,
            frais_evex=500,
            montant_total=6500,
            frais_qos=111,
            revenu_net_evex=389,
            montant_reverse_compagnie=6000,
            operateur=Reservation.OPERATEUR_FLOOZ,
            reference_evex=f'EVEX-EXPIRY-{suffix}',
            expires_at=timezone.now() - timedelta(minutes=1),
        )
        return reservation, seat

    def test_get_seats_is_read_only_even_when_a_hold_expired(self):
        reservation, seat = self.make_expired_reservation()

        response = self.client.get(f'/api/sieges/{self.voyage.id}/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        reservation.refresh_from_db()
        seat.refresh_from_db()
        self.assertEqual(reservation.statut_paiement, Reservation.STATUT_EN_ATTENTE)
        self.assertEqual(seat.statut, Siege.STATUT_RESERVE_TEMP)

    def test_release_expired_seats_command_expires_and_releases(self):
        reservation, seat = self.make_expired_reservation()
        output = StringIO()

        call_command('release_expired_seats', stdout=output)

        reservation.refresh_from_db()
        seat.refresh_from_db()
        self.assertEqual(reservation.statut_paiement, Reservation.STATUT_EXPIRE)
        self.assertEqual(seat.statut, Siege.STATUT_LIBRE)
        self.assertIn('1 réservation(s) expirée(s)', output.getvalue())

    @override_settings(SIEGE_PAYMENT_EXTENSION_MINUTES=2)
    def test_payment_extension_is_applied_only_once(self):
        seat = Siege.objects.create(
            voyage=self.voyage,
            numero=4,
            statut=Siege.STATUT_RESERVE_TEMP,
            reserve_at=timezone.now(),
        )
        initial_expiry = timezone.now() + timedelta(minutes=5)
        reservation = Reservation.objects.create(
            user=self.user,
            voyage=self.voyage,
            siege=seat,
            client_nom='Passager extension',
            client_telephone='22890123456',
            montant_billet=6000,
            frais_evex=500,
            montant_total=6500,
            frais_qos=111,
            revenu_net_evex=389,
            montant_reverse_compagnie=6000,
            operateur=Reservation.OPERATEUR_FLOOZ,
            reference_evex='EVEX-EXTENSION-1',
            expires_at=initial_expiry,
        )

        first = reservation_service.etendre_expiration_apres_initiation(
            reservation.reference_evex,
        )
        second = reservation_service.etendre_expiration_apres_initiation(
            reservation.reference_evex,
        )

        self.assertTrue(first.payment_extension_used)
        self.assertEqual(first.expires_at, initial_expiry + timedelta(minutes=2))
        self.assertEqual(second.expires_at, first.expires_at)

    @patch('transport.services.qos_service.initier_paiement')
    def test_new_payment_attempt_purges_expired_hold_for_same_seat(self, initiate):
        old_reservation, seat = self.make_expired_reservation()
        initiate.return_value = {
            'succes': True,
            'transaction_id': 'QOS-EXPIRY-NEW',
            'reference_qos': 'QOS-EXPIRY-NEW',
        }
        self.client.force_authenticate(self.user)

        response = self.client.post(
            '/api/payment/initier/',
            {
                'voyage_id': str(self.voyage.id),
                'numero_siege': str(seat.numero),
                'client_nom': 'Nouveau passager',
                'client_telephone': '90123456',
                'montant_billet': 6000,
                'operateur': 'flooz',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        old_reservation.refresh_from_db()
        self.assertEqual(old_reservation.statut_paiement, Reservation.STATUT_EXPIRE)
        replacement = Reservation.objects.get(reference_evex=response.data['reference_evex'])
        self.assertTrue(replacement.payment_extension_used)
        self.assertEqual(replacement.siege_id, seat.id)
