from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from .models import City, Company, ScheduledTrip, Trip


@override_settings(BOOKING_CUTOFF_MINUTES=30)
class BookingCutoffTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='cutoff-passenger',
            password='ClientPass123!',
        )
        self.departure = City.objects.create(name='Cutoff Lomé', region='Maritime')
        self.arrival = City.objects.create(name='Cutoff Kara', region='Kara')
        self.company = Company.objects.create(
            name='Cutoff Transport',
            description='Test',
            address='Lomé',
            phone='90000771',
            email='cutoff@example.test',
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def make_voyage(self, minutes, suffix):
        departure = timezone.localtime() + timedelta(minutes=minutes)
        trip = Trip.objects.create(
            company=self.company,
            departure_city=self.departure,
            arrival_city=self.arrival,
            departure_time=departure.time().replace(microsecond=0),
            arrival_time=(departure + timedelta(hours=4)).time().replace(microsecond=0),
            price=6000,
            duration=240,
            capacity=40,
            bus_type=f'Standard {suffix}',
        )
        voyage, _ = ScheduledTrip.objects.get_or_create(
            trip=trip,
            date=departure.date(),
            defaults={'available_seats': 40, 'is_active': True},
        )
        return voyage

    def booking_payload(self, voyage, seat):
        return {
            'scheduled_trip': voyage.id,
            'passenger_name': 'Passager cutoff',
            'passenger_email': 'cutoff-passenger@example.test',
            'passenger_phone': '22890123456',
            'seat_number': str(seat),
            'origin_stop': None,
            'destination_stop': None,
        }

    def payment_payload(self, voyage, seat):
        return {
            'voyage_id': str(voyage.id),
            'numero_siege': str(seat),
            'client_nom': 'Passager cutoff',
            'client_telephone': '90123456',
            'montant_billet': 6000,
            'operateur': 'flooz',
        }

    @patch('transport.services.qos_service.initier_paiement')
    def test_both_channels_accept_45_minutes_and_close_at_20_minutes(self, initiate):
        initiate.return_value = {
            'succes': True,
            'transaction_id': 'QOS-CUTOFF-001',
            'reference_qos': 'QOS-CUTOFF-001',
        }
        open_voyage = self.make_voyage(45, 'open')
        closed_voyage = self.make_voyage(20, 'closed')

        booking_open = self.client.post(
            '/api/bookings/',
            self.booking_payload(open_voyage, 1),
            format='json',
        )
        payment_open = self.client.post(
            '/api/payment/initier/',
            self.payment_payload(open_voyage, 2),
            format='json',
        )
        booking_closed = self.client.post(
            '/api/bookings/',
            self.booking_payload(closed_voyage, 1),
            format='json',
        )
        payment_closed = self.client.post(
            '/api/payment/initier/',
            self.payment_payload(closed_voyage, 2),
            format='json',
        )

        self.assertEqual(booking_open.status_code, status.HTTP_201_CREATED)
        self.assertEqual(payment_open.status_code, status.HTTP_200_OK)
        self.assertEqual(booking_closed.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(payment_closed.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(payment_closed.data['erreur'], 'VOYAGE_FERME')
