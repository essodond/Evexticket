from unittest.mock import patch

from django.test import SimpleTestCase

from transport.tasks import release_expired_seats


class ReleaseExpiredSeatsTaskTest(SimpleTestCase):
    @patch('transport.tasks.liberer_sieges_expires', return_value=3)
    def test_task_delegates_to_transactional_service(self, release):
        self.assertEqual(release_expired_seats.run(), 3)
        release.assert_called_once_with()
