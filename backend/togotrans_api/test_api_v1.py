from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import resolve
from rest_framework.test import APIClient


class ApiV1RoutingTest(TestCase):
    def test_versioned_transport_route_resolves(self):
        match = resolve('/api/v1/cities/')
        self.assertEqual(match.url_name, 'cities-list')

    def test_openapi_v1_route_resolves(self):
        match = resolve('/api/v1/openapi.json')
        self.assertEqual(match.url_name, 'openapi-v1')

    def test_staff_can_render_openapi_v1(self):
        staff = get_user_model().objects.create_user(
            username='openapi-staff@example.test',
            is_staff=True,
        )
        client = APIClient()
        client.force_authenticate(staff)

        response = client.get(
            '/api/v1/openapi.json',
            HTTP_ACCEPT='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('application/json', response['Content-Type'])
        self.assertGreater(len(response.content), 100)
