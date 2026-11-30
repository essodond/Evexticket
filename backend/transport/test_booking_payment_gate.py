from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from .models import Booking, City, Company, Payment, ScheduledTrip, Trip
from .platform_admin import build_monthly_series, revenue_totals
from .ticketing import ticket_collection


class BookingPaymentGateTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='payment-gate-client',
            password='ClientPass123!',
        )
        departure = City.objects.create(
            name='Payment Gate Lomé',
            region='Maritime',
            is_active=True,
        )
        arrival = City.objects.create(
            name='Payment Gate Kara',
            region='Kara',
            is_active=True,
        )
        company = Company.objects.create(
            name='Payment Gate Transport',
            description='Test',
            address='Lomé',
            phone='90000071',
            email='payment-gate@example.test',
            is_active=True,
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
            is_active=True,
        )
        self.scheduled_trip = ScheduledTrip.objects.create(
            trip=trip,
            date=timezone.localdate() + timedelta(days=90),
            available_seats=50,
            is_active=True,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def create_booking(self, seat_number):
        return self.client.post(
            '/api/bookings/',
            {
                'scheduled_trip': self.scheduled_trip.id,
                'passenger_name': 'Passager en attente',
                'passenger_email': 'pending@example.test',
                'passenger_phone': '22890000071',
                'seat_number': str(seat_number),
                'origin_stop': None,
                'destination_stop': None,
            },
            format='json',
        )

    def make_confirmed_booking(self, seat_number):
        return Booking.objects.create(
            trip=self.scheduled_trip.trip,
            scheduled_trip=self.scheduled_trip,
            passenger_name=f'Passager payant {seat_number}',
            passenger_email=f'payant-{seat_number}@example.test',
            passenger_phone=f'2289000{seat_number:04d}',
            seat_number=str(seat_number),
            status='confirmed',
            payment_method='mobile_money',
            total_price=self.scheduled_trip.trip.price,
            user=self.user,
        )

    def make_payment(self, booking, *, amount=None, payment_status='completed', suffix='1'):
        return Payment.objects.create(
            booking=booking,
            amount=booking.total_price if amount is None else amount,
            payment_method=booking.payment_method,
            transaction_id=f'PAY-{booking.id}-{suffix}',
            status=payment_status,
            evex_commission=600,
            company_revenue=5400,
        )

    def test_booking_creation_stays_pending_until_payment_confirmation(self):
        with self.assertLogs('transport.views', level='INFO') as logs:
            response = self.create_booking(7)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        booking = Booking.objects.get(pk=response.data['id'])
        self.assertEqual(booking.status, 'pending')
        output = '\n'.join(logs.output)
        self.assertNotIn('Passager en attente', output)
        self.assertNotIn('pending@example.test', output)
        self.assertNotIn('22890000071', output)

    def test_client_cannot_confirm_booking_without_payment_proof(self):
        booking = Booking.objects.create(
            trip=self.scheduled_trip.trip,
            scheduled_trip=self.scheduled_trip,
            passenger_name='Passager sans paiement',
            passenger_email='unpaid@example.test',
            passenger_phone='22890000072',
            seat_number='8',
            status='pending',
            payment_method='mobile_money',
            total_price=self.scheduled_trip.trip.price,
            user=self.user,
        )

        response = self.client.post(f'/api/bookings/{booking.id}/confirm/')

        self.assertIn(
            response.status_code,
            {
                status.HTTP_403_FORBIDDEN,
                status.HTTP_404_NOT_FOUND,
                status.HTTP_405_METHOD_NOT_ALLOWED,
            },
        )
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'pending')

    def test_staff_cannot_confirm_booking_without_payment_proof(self):
        booking = self.make_confirmed_booking(10)
        booking.status = 'pending'
        booking.save(update_fields=['status'])
        staff = get_user_model().objects.create_user(
            username='payment-gate-staff',
            password='StaffPass123!',
            is_staff=True,
        )
        self.client.force_authenticate(staff)

        response = self.client.post(f'/api/bookings/{booking.id}/confirm/')

        self.assertIn(
            response.status_code,
            {
                status.HTTP_403_FORBIDDEN,
                status.HTTP_404_NOT_FOUND,
                status.HTTP_405_METHOD_NOT_ALLOWED,
            },
        )
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'pending')

    def test_unpaid_booking_is_not_platform_revenue(self):
        response = self.create_booking(9)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(revenue_totals()['gross'], 0)

    def test_completed_payment_with_wrong_amount_is_not_platform_revenue(self):
        booking = self.make_confirmed_booking(11)
        self.make_payment(booking, amount=booking.total_price - 1)

        self.assertEqual(
            revenue_totals(),
            {'gross': 0, 'evex': 0, 'company_due': 0},
        )

    def test_exact_completed_payments_count_booking_gross_revenue_once(self):
        booking = self.make_confirmed_booking(12)
        self.make_payment(booking, suffix='first')
        self.make_payment(booking, suffix='duplicate')

        self.assertEqual(revenue_totals()['gross'], float(booking.total_price))

    def test_non_completed_payments_are_not_platform_revenue(self):
        for seat_number, payment_status in enumerate(
            ('pending', 'failed', 'refunded'),
            start=13,
        ):
            booking = self.make_confirmed_booking(seat_number)
            self.make_payment(
                booking,
                payment_status=payment_status,
                suffix=payment_status,
            )

        self.assertEqual(
            revenue_totals(),
            {'gross': 0, 'evex': 0, 'company_due': 0},
        )

    def test_valid_ticket_collection_requires_exact_completed_payment(self):
        self.make_confirmed_booking(16)
        wrong_amount = self.make_confirmed_booking(17)
        paid = self.make_confirmed_booking(18)
        self.make_payment(wrong_amount, amount=wrong_amount.total_price - 1)
        self.make_payment(paid, suffix='first')
        self.make_payment(paid, suffix='duplicate')

        booking_ids = [
            ticket['id']
            for ticket in ticket_collection(valid_sales=True)
            if ticket['source'] == 'booking'
        ]

        self.assertEqual(booking_ids, [str(paid.id)])

    def test_monthly_series_counts_double_paid_booking_once(self):
        booking = self.make_confirmed_booking(19)
        self.make_payment(booking, suffix='first')
        self.make_payment(booking, suffix='duplicate')

        current_month = build_monthly_series(count=1)[0]

        self.assertEqual(current_month['tickets'], 1)
        self.assertEqual(current_month['revenue'], float(booking.total_price))
