"""Integration tests for MetraVerify views, templates, roles, and workflows."""

from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from verification.models import (
    Application,
    Certificate,
    Inspection,
    Instrument,
    InstrumentCategory,
    PlatformSettings,
)


class MetraVerifyEndToEndTests(TestCase):
    def setUp(self):
        PlatformSettings.get_solo()
        self.admin = User.objects.create_user(
            username="admin_test",
            password="Password123!",
            role=User.Role.ADMIN,
            first_name="Ada",
            last_name="Admin",
            is_staff=True,
        )
        self.inspector = User.objects.create_user(
            username="insp_test",
            password="Password123!",
            role=User.Role.INSPECTOR,
            first_name="Ian",
            last_name="Inspector",
            license_or_badge_id="INSP-99",
            jurisdiction="Central",
        )
        self.applicant = User.objects.create_user(
            username="app_test",
            password="Password123!",
            role=User.Role.APPLICANT,
            first_name="Amy",
            last_name="Applicant",
            organization_name="Precision Logistics Co.",
        )
        self.category = InstrumentCategory.objects.create(
            name="Weighing Scales",
            slug="weighing-scales",
            code_prefix="WGH",
            default_validity_months=12,
        )
        self.instrument = Instrument.objects.create(
            owner=self.applicant,
            category=self.category,
            name="Bench Scale 50kg",
            serial_number="SN-TEST-001",
            manufacturer="Mettler",
            model_number="B50",
            capacity_range="0-50 kg",
            accuracy_class="Class III",
            location="Dock 1",
        )

    def test_public_pages_and_verification_statuses(self):
        res = self.client.get(reverse("verification:landing"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Digital Verification. Trusted Measurements.")

        # Not found
        res_nf = self.client.get(reverse("verification:verify"), {"q": "MV-9999-000000"})
        self.assertEqual(res_nf.status_code, 200)
        self.assertContains(res_nf, "NOT FOUND")

        # Valid certificate
        app = Application.objects.create(applicant=self.applicant, instrument=self.instrument)
        cert = Certificate.objects.create(
            application=app,
            instrument=self.instrument,
            issued_by=self.admin,
            issue_date=date.today(),
            expiry_date=date.today() + timedelta(days=365),
            status=Certificate.Status.VALID,
        )
        res_valid = self.client.get(reverse("verification:verify_detail", args=[cert.certificate_number]))
        self.assertEqual(res_valid.status_code, 200)
        self.assertContains(res_valid, "VALID CERTIFICATE")
        self.assertContains(res_valid, "<svg")

        api_res = self.client.get(reverse("verification:verify_api"), {"q": cert.certificate_number})
        self.assertEqual(api_res.status_code, 200)
        self.assertEqual(api_res.json()["status"], "VALID")

        # Expired certificate
        cert.expiry_date = date.today() - timedelta(days=1)
        cert.save()
        res_exp = self.client.get(reverse("verification:verify_detail", args=[cert.certificate_number]))
        self.assertContains(res_exp, "EXPIRED CERTIFICATE")

        # Revoked certificate
        cert.status = Certificate.Status.REVOKED
        cert.revocation_reason = "Tamper seal broken"
        cert.save()
        res_rev = self.client.get(reverse("verification:verify_detail", args=[cert.certificate_number]))
        self.assertContains(res_rev, "REVOKED CERTIFICATE")

    def test_role_access_and_all_portal_routes(self):
        # Applicant views
        self.client.force_login(self.applicant)
        for url_name in [
            "verification:applicant_dashboard",
            "verification:applicant_instruments",
            "verification:applicant_instrument_register",
            "verification:applicant_application_create",
            "verification:applicant_applications",
            "verification:applicant_schedule",
            "verification:applicant_certificates",
            "verification:applicant_notifications",
            "verification:applicant_profile",
        ]:
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200, f"Failed route {url_name}")

        # Applicant blocked from admin dashboard
        resp_forbidden = self.client.get(reverse("verification:admin_dashboard"))
        self.assertEqual(resp_forbidden.status_code, 302)

        # Admin views
        self.client.force_login(self.admin)
        for url_name in [
            "verification:admin_dashboard",
            "verification:admin_applicants",
            "verification:admin_inspectors",
            "verification:admin_instruments",
            "verification:admin_applications",
            "verification:admin_inspections",
            "verification:admin_certificates",
            "verification:admin_reports",
            "verification:admin_audit_logs",
            "verification:admin_settings",
        ]:
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200, f"Failed route {url_name}")

        # Inspector views
        self.client.force_login(self.inspector)
        for url_name in [
            "verification:inspector_dashboard",
            "verification:inspector_assigned",
            "verification:inspector_upcoming",
            "verification:inspector_reports",
            "verification:inspector_completed",
            "verification:inspector_profile",
        ]:
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200, f"Failed route {url_name}")

    def test_full_application_to_certificate_workflow(self):
        # 1. Applicant submits application
        self.client.force_login(self.applicant)
        resp = self.client.post(
            reverse("verification:applicant_application_create"),
            {
                "instrument": self.instrument.pk,
                "application_type": Application.ApplicationType.INITIAL,
                "preferred_date": (date.today() + timedelta(days=2)).isoformat(),
                "facility_contact": "Amy 555-0100",
                "notes": "Morning access",
            },
        )
        self.assertEqual(resp.status_code, 302)
        app = Application.objects.get(instrument=self.instrument)
        self.assertEqual(app.status, Application.Status.PENDING)

        # 2. Admin assigns inspector
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse("verification:admin_application_detail", args=[app.pk]),
            {
                "action": "assign",
                "inspector": self.inspector.pk,
                "scheduled_date": (date.today() + timedelta(days=1)).isoformat(),
            },
        )
        self.assertEqual(resp.status_code, 302)
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.SCHEDULED)
        self.assertEqual(app.assigned_inspector, self.inspector)

        # 3. Inspector conducts inspection and passes -> auto issues certificate
        self.client.force_login(self.inspector)
        resp = self.client.post(
            reverse("verification:inspector_conduct", args=[app.pk]),
            {
                "ambient_temperature": "22.0 °C",
                "ambient_humidity": "45 % RH",
                "reference_standard_used": "NIST Class F1 #99",
                "location_verified": "on",
                "overall_result": Inspection.Result.PASS,
                "remarks": "Within Class III MPE",
                "test_point_label[]": ["Zero", "25 kg"],
                "standard_value[]": ["0.00", "25.00"],
                "measured_value[]": ["0.00", "25.01"],
                "unit[]": ["kg", "kg"],
                "tolerance[]": ["0.05", "0.05"],
            },
        )
        self.assertEqual(resp.status_code, 302)
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.APPROVED)
        self.assertTrue(hasattr(app, "certificate"))
        self.assertEqual(app.inspection.measurements.count(), 2)
        self.assertEqual(app.certificate.effective_status, Certificate.Status.VALID)
        self.assertEqual(app.inspection.measurements.last().deviation, Decimal("0.0100"))
