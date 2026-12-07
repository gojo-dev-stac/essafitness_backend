from django.test import TestCase


class UnprefixedServiceApiTests(TestCase):
    def test_backend_root_returns_api_home_without_frontend_bundle(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["app"], "Essa Fitness")

    def test_services_are_available_without_api_prefix(self):
        for path in ("/services/", "/api/services/"):
            with self.subTest(path=path):
                response = self.client.get(path)

                self.assertEqual(response.status_code, 200)
                self.assertIsInstance(response.json(), list)
