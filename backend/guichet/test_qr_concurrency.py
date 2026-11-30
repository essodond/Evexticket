from concurrent.futures import ThreadPoolExecutor
from datetime import time
from unittest import skipUnless

from django.contrib.auth.models import User
from django.db import close_old_connections, connection
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from transport.models import Booking, City, Company, Payment, ScheduledTrip, Trip
from transport.services.qr_tokens import build_qr_payload

from .models import AgentGuichet, ControlePassager


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
@skipUnless(connection.vendor == 'postgresql', 'Ce test transactionnel critique exige PostgreSQL.')
class QRScanConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.agent_user = User.objects.create_user(
            username='qr-concurrency-agent',
            password='AgentPass123!',
        )
        passenger = User.objects.create_user(
            username='qr-concurrency-passenger',
            password='ClientPass123!',
        )
        departure = City.objects.create(name='QR Concurrence Lomé', region='Maritime')
        arrival = City.objects.create(name='QR Concurrence Kara', region='Kara')
        company = Company.objects.create(
            name='QR Concurrence Transport',
            description='Test',
            address='Lomé',
            phone='90000991',
            email='qr-concurrency@example.test',
        )
        AgentGuichet.objects.create(
            user=self.agent_user,
            compagnie=company,
            nom='Agent',
            prenom='Concurrence',
            telephone='90000992',
            created_by=self.agent_user,
        )
        trip = Trip.objects.create(
            company=company,
            departure_city=departure,
            arrival_city=arrival,
            departure_time=time(8, 0),
            arrival_time=time(14, 0),
            price=6000,
            duration=360,
            bus_type='Standard',
            capacity=50,
        )
        scheduled_trip = ScheduledTrip.objects.create(
            trip=trip,
            date=timezone.localdate(),
            available_seats=50,
            is_active=True,
        )
        self.booking = Booking.objects.create(
            trip=trip,
            scheduled_trip=scheduled_trip,
            passenger_name='Passager Concurrent',
            passenger_email='qr-passenger@example.test',
            passenger_phone='22890000993',
            seat_number='9',
            status='confirmed',
            payment_method='mobile_money',
            total_price=trip.price,
            user=passenger,
        )
        Payment.objects.create(
            booking=self.booking,
            amount=self.booking.total_price,
            payment_method=self.booking.payment_method,
            transaction_id='QR-CONCURRENT-PAID',
            status='completed',
        )
        self.payload = build_qr_payload('booking', self.booking.pk)

    def test_two_scanners_cannot_both_validate_one_ticket(self):
        def scan():
            close_old_connections()
            client = APIClient()
            client.force_authenticate(user=self.agent_user)
            response = client.post(
                '/api/guichet/controle/scanner/',
                {'qr_code_data': self.payload},
                format='json',
            )
            close_old_connections()
            return response.status_code, response.data['resultat']

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: scan(), range(2)))

        self.assertEqual(sorted(result for _, result in results), ['deja_utilise', 'valide'])
        self.assertEqual(
            ControlePassager.objects.filter(
                booking=self.booking,
                resultat='valide',
            ).count(),
            1,
        )
