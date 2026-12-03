from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


@override_settings(AUTH_TOKEN_TTL_SECONDS=3600)
class TokenLifecycleTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='token-client@example.test',
            email='token-client@example.test',
            password='ClientPass123!',
        )

    def login(self):
        return self.client.post(
            '/api/auth/client/login/',
            {'email': self.user.email, 'password': 'ClientPass123!'},
            format='json',
        )

    def test_login_returns_expiring_token(self):
        response = self.login()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('expires_at', response.data)
        self.assertTrue(Token.objects.filter(key=response.data['token']).exists())

    def test_registration_token_authenticates_new_account(self):
        response = self.client.post(
            '/api/register/',
            {
                'first_name': 'Nouvelle',
                'last_name': 'Cliente',
                'phone': '90112233',
                'pin': '4826',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
        self.assertEqual(self.client.get('/api/me/').status_code, status.HTTP_200_OK)

    def test_expired_token_is_rejected_and_revoked(self):
        token = Token.objects.create(user=self.user)
        Token.objects.filter(pk=token.pk).update(created=timezone.now() - timedelta(hours=2))
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')

        response = self.client.get('/api/me/')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data['detail'], 'Token expiré.')
        self.assertFalse(Token.objects.filter(pk=token.pk).exists())

    def test_refresh_rotates_token(self):
        login = self.login()
        old_key = login.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {old_key}')

        response = self.client.post('/api/token/refresh/', format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotEqual(response.data['token'], old_key)
        self.assertIn('expires_at', response.data)
        self.assertFalse(Token.objects.filter(key=old_key).exists())
        self.assertTrue(Token.objects.filter(key=response.data['token']).exists())
