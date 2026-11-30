from datetime import time

from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Booking, City, Company, Payment, Trip
from .ticketing import perform_ticket_action


class RefundRequestTests(TestCase):
    def test_booking_refund_is_pending_until_financial_confirmation(self):
        user = get_user_model().objects.create_user(
            username='refund-request@example.test',
            password='ClientPass123!',
        )
        company = Company.objects.create(
            name='Compagnie remboursement',
            email='refund-company@example.test',
            phone='90000301',
        )
        departure = City.objects.create(name='Départ remboursement', region='Maritime')
        arrival = City.objects.create(name='Arrivée remboursement', region='Kara')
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
            user=user,
            trip=trip,
            scheduled_trip=trip.scheduled_trips.first(),
            passenger_name='Voyageur remboursement',
            passenger_email='refund-request@example.test',
            passenger_phone='22890000302',
            seat_number='1',
            status='confirmed',
            payment_method='mobile_money',
            total_price=trip.price,
        )
        payment = Payment.objects.create(
            booking=booking,
            amount=booking.total_price,
            payment_method=booking.payment_method,
            transaction_id='REFUND-REQUEST-001',
            status='completed',
        )

        result = perform_ticket_action(
            user=user,
            company=company,
            source='booking',
            pk=booking.pk,
            action='refund',
            reason='Voyage annulé par la compagnie.',
        )

        booking.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(booking.status, 'cancelled')
        self.assertEqual(payment.status, 'refund_pending')
        self.assertEqual(result['refund_status'], 'requested')
        self.assertNotEqual(payment.status, 'refunded')
