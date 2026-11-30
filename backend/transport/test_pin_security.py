from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class PinSecurityTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_user(
            username='pin-security@example.test',
            email='pin-security@example.test',
            password='ClientPass123!',
        )
        self.user.profile.phone = '22890121212'
        self.user.profile.save(update_fields=['phone'])

    def tearDown(self):
        cache.clear()

    def test_new_accounts_have_no_predictable_default_pin(self):
        self.assertIsNone(self.user.profile.pin)

    def test_repeated_pin_failures_are_throttled_by_ip_and_identifier(self):
        responses = [
            self.client.post(
                '/api/auth/client/login/',
                {'phone': self.user.profile.phone, 'pin': '0000'},
                format='json',
            )
            for _ in range(6)
        ]

        self.assertTrue(all(
            response.status_code == status.HTTP_401_UNAUTHORIZED
            for response in responses[:5]
        ))
        self.assertEqual(
            responses[5].status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )
