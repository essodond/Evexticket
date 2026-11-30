from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from guichet.models import AgentGuichet

from .models import Company


class CompanyVisibilityTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username='visibility-admin@example.test',
            email='visibility-admin@example.test',
            password='CompanyPass123!',
        )
        self.other_admin = User.objects.create_user(
            username='visibility-other@example.test',
            email='visibility-other@example.test',
            password='CompanyPass123!',
        )
        self.client_user = User.objects.create_user(
            username='visibility-client@example.test',
            email='visibility-client@example.test',
            password='ClientPass123!',
        )
        self.agent_user = User.objects.create_user(
            username='visibility-agent@example.test',
            email='visibility-agent@example.test',
            password='AgentPass123!',
        )
        self.company = Company.objects.create(
            name='Compagnie visible',
            email='visible@example.test',
            phone='90000101',
            admin_user=self.admin,
        )
        self.company.admins.add(self.admin)
        self.other_company = Company.objects.create(
            name='Compagnie masquée',
            email='masquee@example.test',
            phone='90000102',
            admin_user=self.other_admin,
        )
        self.other_company.admins.add(self.other_admin)
        AgentGuichet.objects.create(
            user=self.agent_user,
            compagnie=self.company,
            nom='Agent',
            prenom='Visible',
            telephone='90000103',
        )

    def test_company_admin_only_sees_owned_company_and_its_admins(self):
        self.client.force_authenticate(self.admin)

        listing = self.client.get('/api/companies/')
        hidden = self.client.get(f'/api/companies/{self.other_company.id}/')

        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        results = listing.data['results']
        self.assertEqual([item['id'] for item in results], [self.company.id])
        self.assertEqual(results[0]['admin_user']['id'], self.admin.id)
        self.assertEqual(
            [item['id'] for item in results[0]['admins']],
            [self.admin.id],
        )
        self.assertEqual(hidden.status_code, status.HTTP_404_NOT_FOUND)

    def test_agent_sees_own_company_without_admin_accounts(self):
        self.client.force_authenticate(self.agent_user)

        response = self.client.get(f'/api/companies/{self.company.id}/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data['admin_user'])
        self.assertEqual(response.data['admins'], [])

    def test_client_cannot_enumerate_companies(self):
        self.client.force_authenticate(self.client_user)

        listing = self.client.get('/api/companies/')
        detail = self.client.get(f'/api/companies/{self.company.id}/')

        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual(listing.data['results'], [])
        self.assertEqual(detail.status_code, status.HTTP_404_NOT_FOUND)
