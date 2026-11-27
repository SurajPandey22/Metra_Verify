"""Authentication tests for login, signup, email sign-in, and logout."""

from django.test import TestCase
from django.urls import reverse

from accounts.models import User


class AuthFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="elena_vance",
            email="elena@example.com",
            password="StrongPass123!",
            role=User.Role.APPLICANT,
            first_name="Elena",
            last_name="Vance",
            organization_name="Apex Logistics",
        )

    def test_signup_creates_applicant_and_logs_in(self):
        resp = self.client.post(
            reverse("accounts:signup"),
            {
                "username": "new_applicant",
                "first_name": "Sam",
                "last_name": "Taylor",
                "email": "sam@metrology.org",
                "organization_name": "Metro Scale Co",
                "phone": "+1 555 222 3333",
                "license_or_badge_id": "REG-55",
                "address": "100 Main St",
                "password1": "ComplexPass987!",
                "password2": "ComplexPass987!",
            },
        )
        self.assertRedirects(resp, reverse("verification:applicant_dashboard"))
        created = User.objects.get(username="new_applicant")
        self.assertEqual(created.role, User.Role.APPLICANT)
        self.assertEqual(created.email, "sam@metrology.org")

    def test_signup_rejects_duplicate_email(self):
        resp = self.client.post(
            reverse("accounts:signup"),
            {
                "username": "another_user",
                "first_name": "Jane",
                "last_name": "Doe",
                "email": "ELENA@example.com",
                "organization_name": "Test Org",
                "phone": "+1 555 999 0000",
                "password1": "ComplexPass987!",
                "password2": "ComplexPass987!",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "An account with this email address already exists.")

    def test_login_supports_username_and_email(self):
        # Login by username
        resp_user = self.client.post(
            reverse("accounts:login"),
            {"username": "elena_vance", "password": "StrongPass123!", "remember_me": "on"},
        )
        self.assertRedirects(resp_user, reverse("verification:dashboard_redirect"), fetch_redirect_response=False)

        # Logout
        resp_out = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(resp_out, reverse("verification:landing"))

        # Login by email
        resp_email = self.client.post(
            reverse("accounts:login"),
            {"username": "elena@example.com", "password": "StrongPass123!"},
        )
        self.assertRedirects(resp_email, reverse("verification:dashboard_redirect"), fetch_redirect_response=False)
        self.assertTrue(self.client.session.get_expire_at_browser_close())
