from datetime import time

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Booking, City, Company, Payment, Trip


class CompanyDeletionSecurityTests(APITestCase):
    def test_hard_delete_is_disabled_and_preserves_financial_history(self):
        admin = get_user_model().objects.create_superuser(
            username='deletion-admin@example.test',
            email='deletion-admin@example.test',
            password='PlatformPass123!',
        )
        company = Company.objects.create(
            name='Compagnie à conserver',
            email='conserver@example.test',
            phone='90000201',
        )
        departure = City.objects.create(name='Départ conservation', region='Maritime')
        arrival = City.objects.create(name='Arrivée conservation', region='Kara')
        trip = Trip.objects.create(
            company=company,
            departure_city=departure,
            arrival_city=arrival,
            departure_time=time(8, 0),
            arrival_time=time(12, 0),
            price=5000,
            duration=240,
            bus_type='Standard',
            capacity=20,
        )
        booking = Booking.objects.create(
            trip=trip,
            scheduled_trip=trip.scheduled_trips.first(),
            passenger_name='Historique conservé',
            passenger_email='historique@example.test',
            passenger_phone='22890000202',
            seat_number='1',
            status='confirmed',
            payment_method='mobile_money',
            total_price=trip.price,
        )
        payment = Payment.objects.create(
            booking=booking,
            amount=booking.total_price,
            payment_method=booking.payment_method,
            transaction_id='DELETE-GUARD-001',
            status='completed',
        )
        self.client.force_authenticate(admin)

        response = self.client.post(
            f'/api/companies/{company.id}/hard_delete/',
            {'password': 'PlatformPass123!'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertTrue(Company.all_objects.filter(pk=company.pk).exists())
        self.assertTrue(Booking.all_objects.filter(pk=booking.pk).exists())
        self.assertTrue(Payment.objects.filter(pk=payment.pk).exists())
