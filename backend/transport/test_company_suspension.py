from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.test import TestCase
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from guichet.models import AgentGuichet

from .models import Company


class CompanySuspensionSecurityTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.platform_admin = User.objects.create_superuser(
            username='platform-suspension@example.test',
            email='platform-suspension@example.test',
            password='PlatformPass123!',
        )
        self.legacy_admin = User.objects.create_user(
            username='legacy-admin@example.test',
            email='legacy-admin@example.test',
            password='CompanyPass123!',
        )
        self.company_admin = User.objects.create_user(
            username='company-admin@example.test',
            email='company-admin@example.test',
            password='CompanyPass123!',
        )
        self.agent_user = User.objects.create_user(
            username='counter-agent@example.test',
            email='counter-agent@example.test',
            password='AgentPass123!',
        )
        self.company = Company.objects.create(
            name='Compagnie Suspension',
            description='Tests de suspension',
            address='Lomé',
            phone='90000081',
            email='suspension@example.test',
            admin_user=self.legacy_admin,
            commission_rate='12.50',
        )
        self.company.admins.add(self.company_admin)
        AgentGuichet.objects.create(
            user=self.agent_user,
            compagnie=self.company,
            nom='Agent',
            prenom='Suspendu',
            telephone='90000082',
        )

    def suspend_company(self):
        client = APIClient()
        client.force_authenticate(self.platform_admin)
        return client.patch(
            f'/api/platform-admin/companies/{self.company.id}/status/',
            {'is_active': False, 'reason': 'Contrôle administratif'},
            format='json',
        )

    def test_company_admin_cannot_reactivate_or_change_commission(self):
        self.company.is_active = False
        self.company.save(update_fields=['is_active'])
        client = APIClient()
        client.force_authenticate(self.company_admin)

        response = client.patch(
            f'/api/companies/{self.company.id}/',
            {'is_active': True, 'commission_rate': '1.00'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.company.refresh_from_db()
        self.assertFalse(self.company.is_active)
        self.assertEqual(str(self.company.commission_rate), '12.50')

    def test_platform_suspension_revokes_all_company_tokens(self):
        users = (self.legacy_admin, self.company_admin, self.agent_user)
        for user in users:
            Token.objects.create(user=user)

        response = self.suspend_company()

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertFalse(Token.objects.filter(user__in=users).exists())

    def test_suspended_company_accounts_cannot_recreate_tokens(self):
        response = self.suspend_company()
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)

        attempts = (
            ('/api/auth/company/login/', self.company_admin.email, 'CompanyPass123!'),
            ('/api/login/', self.company_admin.email, 'CompanyPass123!'),
            ('/api/auth/guichet/login/', self.agent_user.email, 'AgentPass123!'),
            ('/api/login/', self.agent_user.email, 'AgentPass123!'),
        )
        for endpoint, email, password in attempts:
            with self.subTest(endpoint=endpoint, email=email):
                login = APIClient().post(
                    endpoint,
                    {'email': email, 'password': password},
                    format='json',
                )
                self.assertEqual(login.status_code, status.HTTP_403_FORBIDDEN)
                self.assertFalse(Token.objects.filter(user__email=email).exists())

    def test_suspension_preserves_access_through_another_active_company_role(self):
        other_company = Company.objects.create(
            name='Compagnie Multi-rôle Active',
            description='Deuxième rôle actif',
            address='Kara',
            phone='90000083',
            email='multi-role@example.test',
        )
        other_company.admins.add(self.company_admin)
        old_token = Token.objects.create(user=self.company_admin)

        response = self.suspend_company()

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertFalse(Token.objects.filter(key=old_token.key).exists())
        self.company_admin.refresh_from_db()
        self.assertTrue(self.company_admin.is_active)

        login = APIClient().post(
            '/api/auth/company/login/',
            {
                'email': self.company_admin.email,
                'password': 'CompanyPass123!',
            },
            format='json',
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK, login.data)
        self.assertEqual(login.data['user']['company_id'], other_company.id)
        self.assertTrue(Token.objects.filter(user=self.company_admin).exists())
        company_client = APIClient()
        company_client.credentials(HTTP_AUTHORIZATION=f"Token {login.data['token']}")
        forbidden_update = company_client.patch(
            f'/api/companies/{self.company.id}/',
            {'address': 'Adresse interdite multi-rôle'},
            format='json',
        )
        self.assertEqual(forbidden_update.status_code, status.HTTP_404_NOT_FOUND)
        self.company.refresh_from_db()
        self.assertEqual(self.company.address, 'Lomé')

    def test_platform_suspension_revokes_company_admin_django_session(self):
        company_client = APIClient()
        self.assertTrue(company_client.login(
            username=self.company_admin.username,
            password='CompanyPass123!',
        ))
        self.assertEqual(company_client.get('/api/me/').status_code, status.HTTP_200_OK)
        self.assertTrue(any(
            session.get_decoded().get('_auth_user_id') == str(self.company_admin.id)
            for session in Session.objects.all()
        ))

        response = self.suspend_company()

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertFalse(any(
            session.get_decoded().get('_auth_user_id') == str(self.company_admin.id)
            for session in Session.objects.all()
        ))
        self.assertIn(
            company_client.get('/api/me/').status_code,
            {status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN},
        )

    def test_suspended_company_admin_cannot_edit_company_profile(self):
        response = self.suspend_company()
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        client = APIClient()
        client.force_authenticate(self.company_admin)

        update = client.patch(
            f'/api/companies/{self.company.id}/',
            {'address': 'Adresse interdite'},
            format='json',
        )

        self.assertEqual(update.status_code, status.HTTP_404_NOT_FOUND)
        self.company.refresh_from_db()
        self.assertEqual(self.company.address, 'Lomé')

    def test_token_refresh_refuses_suspended_company_admin(self):
        response = self.suspend_company()
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertFalse(Token.objects.filter(user=self.company_admin).exists())
        client = APIClient()
        client.force_authenticate(self.company_admin)

        refresh = client.post('/api/token/refresh/', format='json')

        self.assertEqual(refresh.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Token.objects.filter(user=self.company_admin).exists())

    def test_suspended_company_admin_cannot_read_stats_or_bookings(self):
        response = self.suspend_company()
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        client = APIClient()
        client.force_authenticate(self.company_admin)

        for endpoint in (
            f'/api/companies/{self.company.id}/stats/',
            f'/api/companies/{self.company.id}/bookings/',
        ):
            with self.subTest(endpoint=endpoint):
                read = client.get(endpoint)
                self.assertEqual(read.status_code, status.HTTP_403_FORBIDDEN)

    def test_suspended_company_roles_cannot_use_guichet_endpoints(self):
        response = self.suspend_company()
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)

        admin_client = APIClient()
        admin_client.force_authenticate(self.company_admin)
        agent_client = APIClient()
        agent_client.force_authenticate(self.agent_user)

        self.assertEqual(
            admin_client.get('/api/guichet/agents/').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            agent_client.get('/api/guichet/voyages/disponibles/').status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_platform_admin_can_change_company_commission(self):
        client = APIClient()
        client.force_authenticate(self.platform_admin)

        response = client.patch(
            f'/api/platform-admin/companies/{self.company.id}/',
            {'commission_rate': '15.00'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.company.refresh_from_db()
        self.assertEqual(str(self.company.commission_rate), '15.00')
