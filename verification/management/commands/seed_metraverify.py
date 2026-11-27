"""Seed realistic metrology verification data into the MetraVerify database."""

from datetime import date, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from verification.models import (
    Application,
    AuditLog,
    Certificate,
    Inspection,
    InspectionMeasurement,
    Instrument,
    InstrumentCategory,
    Notification,
    PlatformSettings,
)


class Command(BaseCommand):
    help = "Populate MetraVerify with sample users, categories, instruments, applications, inspections, and certificates."

    def handle(self, *args, **options):
        PlatformSettings.get_solo()

        # 1. Users
        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "first_name": "Marcus",
                "last_name": "Sterling",
                "email": "admin@metraverify.gov",
                "role": User.Role.ADMIN,
                "organization_name": "National Weights & Measures Authority",
                "license_or_badge_id": "AUTH-ADM-001",
                "jurisdiction": "National Headquarters",
                "phone": "+1 (555) 100-0001",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password("Admin@1234")
            admin_user.save()

        inspector1, created = User.objects.get_or_create(
            username="inspector1",
            defaults={
                "first_name": "Clara",
                "last_name": "Chen",
                "email": "clara.chen@metraverify.gov",
                "role": User.Role.INSPECTOR,
                "organization_name": "National Weights & Measures Authority",
                "license_or_badge_id": "INSP-2026-014",
                "jurisdiction": "Northern Metro District",
                "phone": "+1 (555) 310-4412",
            },
        )
        if created:
            inspector1.set_password("Inspector@1234")
            inspector1.save()

        inspector2, created = User.objects.get_or_create(
            username="inspector2",
            defaults={
                "first_name": "David",
                "last_name": "Okafor",
                "email": "david.okafor@metraverify.gov",
                "role": User.Role.INSPECTOR,
                "organization_name": "National Weights & Measures Authority",
                "license_or_badge_id": "INSP-2026-029",
                "jurisdiction": "Harbor & Industrial Zone",
                "phone": "+1 (555) 310-8834",
            },
        )
        if created:
            inspector2.set_password("Inspector@1234")
            inspector2.save()

        applicant1, created = User.objects.get_or_create(
            username="applicant1",
            defaults={
                "first_name": "Elena",
                "last_name": "Vance",
                "email": "elena@apexlogistics.com",
                "role": User.Role.APPLICANT,
                "organization_name": "Apex Freight & Cold Chain Ltd.",
                "license_or_badge_id": "BUS-REG-78412",
                "phone": "+1 (555) 234-5678",
                "address": "480 Portside Logistics Parkway, Suite 200",
            },
        )
        if created:
            applicant1.set_password("Applicant@1234")
            applicant1.save()

        applicant2, created = User.objects.get_or_create(
            username="applicant2",
            defaults={
                "first_name": "Rajesh",
                "last_name": "Patel",
                "email": "r.patel@horizonfuels.com",
                "role": User.Role.APPLICANT,
                "organization_name": "Horizon Energy & Fuel Terminals",
                "license_or_badge_id": "BUS-REG-91204",
                "phone": "+1 (555) 890-1122",
                "address": "1200 Refinery Corridor Rd",
            },
        )
        if created:
            applicant2.set_password("Applicant@1234")
            applicant2.save()

        # 2. Instrument Categories
        categories_data = [
            (
                "Weighing Scales & Balances",
                "weighing-scales",
                "WGH",
                "scale",
                "Commercial retail scales, industrial platform scales, and weighbridges.",
                "OIML R76 Class I–III",
                12,
            ),
            (
                "Fuel Dispensers",
                "fuel-dispensers",
                "FUL",
                "fuel",
                "Retail petroleum pumps, CNG dispensers, and high-flow fleet refueling meters.",
                "OIML R117 Class 0.5",
                12,
            ),
            (
                "Liquid Flow Meters",
                "liquid-flow-meters",
                "FLW",
                "gauge",
                "Custody-transfer turbine, Coriolis, and bulk water/chemical flow meters.",
                "Class 0.5 / 1.0",
                12,
            ),
            (
                "Pressure Gauges",
                "pressure-gauges",
                "PRS",
                "activity",
                "Industrial safety relief gauges, hydraulic manometers, and calibrated transducers.",
                "ASME B40.100 Grade 1A",
                12,
            ),
            (
                "Precision Thermometers",
                "precision-thermometers",
                "THM",
                "thermometer",
                "Cold-chain pharmaceutical loggers, RTD probes, and clinical reference thermometers.",
                "ASTM / OIML Class A",
                12,
            ),
            (
                "Volumetric Measures",
                "volumetric-measures",
                "VOL",
                "beaker",
                "Proving tanks, calibrated pipettes, and bulk liquid storage tank strapping.",
                "OIML R120 Standard",
                24,
            ),
        ]
        cats = {}
        for name, slug, prefix, icon, desc, acc, months in categories_data:
            cat, _ = InstrumentCategory.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "code_prefix": prefix,
                    "icon_name": icon,
                    "description": desc,
                    "accuracy_class_info": acc,
                    "default_validity_months": months,
                },
            )
            cats[slug] = cat

        # 3. Instruments
        instruments_data = [
            (
                "SN-MET-2026-8841",
                applicant1,
                cats["weighing-scales"],
                "Heavy-Duty Platform Scale – Bay 4",
                "Mettler Toledo",
                "IND570-500KG",
                "0 – 500 kg (e = 0.05 kg)",
                "Class III",
                "Bay 4, Portside Warehouse",
            ),
            (
                "SN-AVW-2026-4410",
                applicant1,
                cats["weighing-scales"],
                "Truck Weighbridge #1",
                "Avery Weigh-Tronix",
                "ZM615-60T",
                "0 – 60,000 kg (e = 20 kg)",
                "Class III",
                "Main Gate Entrance",
            ),
            (
                "SN-THM-2025-1920",
                applicant1,
                cats["precision-thermometers"],
                "Cold-Chain Vault Sensor Array",
                "Testo",
                "176-T4-PRO",
                "-40 °C to +70 °C",
                "Class I",
                "Cold Storage Unit C",
            ),
            (
                "SN-GIL-2026-3092",
                applicant2,
                cats["fuel-dispensers"],
                "Diesel High-Flow Dispenser #07",
                "Gilbarco Veeder-Root",
                "Encore 700 S",
                "5 – 120 L/min",
                "Class 0.5",
                "Terminal Island 3",
            ),
            (
                "SN-EMR-2025-7721",
                applicant2,
                cats["liquid-flow-meters"],
                "Coriolis Custody Transfer Meter",
                "Emerson Micro Motion",
                "CMF300M",
                "0 – 2,500 L/min",
                "Class 0.5",
                "Pipeline Manifold North",
            ),
            (
                "SN-WIK-2024-0512",
                applicant2,
                cats["pressure-gauges"],
                "Hydrostatic Test Manifold Gauge",
                "WIKA",
                "232.50-160",
                "0 – 400 bar",
                "Class 1.0",
                "Pump Station B",
            ),
        ]
        insts = {}
        for sn, owner, cat, name, mfr, mdl, cap, acc, loc in instruments_data:
            inst, _ = Instrument.objects.get_or_create(
                serial_number=sn,
                defaults={
                    "owner": owner,
                    "category": cat,
                    "name": name,
                    "manufacturer": mfr,
                    "model_number": mdl,
                    "capacity_range": cap,
                    "accuracy_class": acc,
                    "location": loc,
                    "installed_date": date(2025, 3, 15),
                },
            )
            insts[sn] = inst

        if Application.objects.exists():
            self.stdout.write(self.style.SUCCESS("Seed data already present."))
            return

        now = timezone.now()
        today = date.today()

        # 4. Applications across recent months for realistic Chart.js visualization
        app1 = Application.objects.create(
            applicant=applicant1,
            instrument=insts["SN-MET-2026-8841"],
            application_type=Application.ApplicationType.INITIAL,
            preferred_date=today + timedelta(days=5),
            facility_contact="Elena Vance • +1 (555) 234-5678",
            notes="Annual commercial scale certification prior to audit.",
            status=Application.Status.APPROVED,
            assigned_inspector=inspector1,
            scheduled_date=today - timedelta(days=12),
            scheduled_time=time(10, 0),
            reviewed_by=admin_user,
        )
        Application.objects.filter(pk=app1.pk).update(created_at=now - timedelta(days=20))

        app2 = Application.objects.create(
            applicant=applicant1,
            instrument=insts["SN-AVW-2026-4410"],
            application_type=Application.ApplicationType.PERIODIC,
            preferred_date=today + timedelta(days=3),
            facility_contact="Gate Master • Ext 402",
            notes="Scheduled weighbridge load-cell verification.",
            status=Application.Status.SCHEDULED,
            assigned_inspector=inspector1,
            scheduled_date=today + timedelta(days=3),
            scheduled_time=time(9, 30),
            reviewed_by=admin_user,
        )
        Application.objects.filter(pk=app2.pk).update(created_at=now - timedelta(days=4))

        app3 = Application.objects.create(
            applicant=applicant1,
            instrument=insts["SN-THM-2025-1920"],
            application_type=Application.ApplicationType.PERIODIC,
            preferred_date=today + timedelta(days=10),
            facility_contact="Cold Chain QA Lead",
            notes="Waiting for inspector assignment.",
            status=Application.Status.PENDING,
        )

        app4 = Application.objects.create(
            applicant=applicant2,
            instrument=insts["SN-GIL-2026-3092"],
            application_type=Application.ApplicationType.INITIAL,
            preferred_date=today - timedelta(days=45),
            facility_contact="Rajesh Patel • Terminal Ops",
            notes="Initial dispenser calibration.",
            status=Application.Status.APPROVED,
            assigned_inspector=inspector2,
            scheduled_date=today - timedelta(days=42),
            scheduled_time=time(14, 0),
            reviewed_by=admin_user,
        )
        Application.objects.filter(pk=app4.pk).update(created_at=now - timedelta(days=55))

        app5 = Application.objects.create(
            applicant=applicant2,
            instrument=insts["SN-EMR-2025-7721"],
            application_type=Application.ApplicationType.REPAIR,
            preferred_date=today - timedelta(days=75),
            facility_contact="Pipeline Maintenance",
            notes="Re-verification after sensor module replacement.",
            status=Application.Status.APPROVED,
            assigned_inspector=inspector2,
            scheduled_date=today - timedelta(days=70),
            reviewed_by=admin_user,
        )
        Application.objects.filter(pk=app5.pk).update(created_at=now - timedelta(days=88))

        app6 = Application.objects.create(
            applicant=applicant2,
            instrument=insts["SN-WIK-2024-0512"],
            application_type=Application.ApplicationType.PERIODIC,
            preferred_date=today - timedelta(days=105),
            facility_contact="Pump Station B",
            notes="Annual manifold gauge check.",
            status=Application.Status.REJECTED,
            assigned_inspector=inspector1,
            scheduled_date=today - timedelta(days=100),
            reviewed_by=admin_user,
            rejection_reason="Gauge zero-drift exceeded ASME Grade 1A tolerance (+1.8% FS).",
        )
        Application.objects.filter(pk=app6.pk).update(created_at=now - timedelta(days=118))

        # 5. Inspections & Measurements
        insp1 = Inspection.objects.create(
            application=app1,
            inspector=inspector1,
            inspection_date=now - timedelta(days=12),
            ambient_temperature="21.8 °C",
            ambient_humidity="45 % RH",
            reference_standard_used="NIST-Traceable Class F1 Weights #CW-902",
            location_verified=True,
            overall_result=Inspection.Result.PASS,
            remarks="All 4 corner eccentric load tests and linearity checkpoints within Class III MPE. Tamper seal #MV-8812 applied.",
            status=Inspection.Status.COMPLETED,
            completed_at=now - timedelta(days=12),
        )
        for lbl, std, meas, tol in [
            ("Zero Point", "0.0000", "0.0000", "0.0500"),
            ("50 kg Load", "50.0000", "50.0100", "0.0500"),
            ("250 kg Load", "250.0000", "249.9800", "0.1000"),
            ("500 kg Full Scale", "500.0000", "500.0300", "0.1500"),
        ]:
            InspectionMeasurement.objects.create(
                inspection=insp1,
                test_point_label=lbl,
                standard_value=Decimal(std),
                measured_value=Decimal(meas),
                unit="kg",
                tolerance=Decimal(tol),
            )

        insp4 = Inspection.objects.create(
            application=app4,
            inspector=inspector2,
            inspection_date=now - timedelta(days=42),
            ambient_temperature="24.0 °C",
            ambient_humidity="51 % RH",
            reference_standard_used="20L Certified Stainless Prover #PV-118",
            location_verified=True,
            overall_result=Inspection.Result.PASS,
            remarks="Volumetric delivery within ±0.25% at slow and fast flow rates.",
            status=Inspection.Status.COMPLETED,
            completed_at=now - timedelta(days=42),
        )
        InspectionMeasurement.objects.create(
            inspection=insp4,
            test_point_label="20 L Fast Flow",
            standard_value=Decimal("20.0000"),
            measured_value=Decimal("20.0200"),
            unit="L",
            tolerance=Decimal("0.1000"),
        )

        insp6 = Inspection.objects.create(
            application=app6,
            inspector=inspector1,
            inspection_date=now - timedelta(days=100),
            ambient_temperature="23.1 °C",
            ambient_humidity="49 % RH",
            reference_standard_used="Deadweight Pressure Tester #DW-04",
            location_verified=True,
            overall_result=Inspection.Result.FAIL,
            remarks="Pointer hysteresis exceeded maximum permissible error at 200 bar and 400 bar.",
            status=Inspection.Status.COMPLETED,
            completed_at=now - timedelta(days=100),
        )
        InspectionMeasurement.objects.create(
            inspection=insp6,
            test_point_label="200 bar Mid-Scale",
            standard_value=Decimal("200.0000"),
            measured_value=Decimal("204.2000"),
            unit="bar",
            tolerance=Decimal("2.0000"),
        )

        # 6. Certificates (Valid, Expired, and Revoked for full verification testing)
        cert_valid = Certificate.objects.create(
            application=app1,
            instrument=insts["SN-MET-2026-8841"],
            issued_by=admin_user,
            issue_date=today - timedelta(days=12),
            expiry_date=today + timedelta(days=353),
            status=Certificate.Status.VALID,
        )
        cert_expired = Certificate.objects.create(
            application=app4,
            instrument=insts["SN-GIL-2026-3092"],
            issued_by=admin_user,
            issue_date=today - timedelta(days=400),
            expiry_date=today - timedelta(days=35),
            status=Certificate.Status.EXPIRED,
        )
        cert_revoked = Certificate.objects.create(
            application=app5,
            instrument=insts["SN-EMR-2025-7721"],
            issued_by=admin_user,
            issue_date=today - timedelta(days=70),
            expiry_date=today + timedelta(days=295),
            status=Certificate.Status.REVOKED,
            revoked_at=now - timedelta(days=10),
            revoked_by=admin_user,
            revocation_reason="Seal broken during unscheduled pipeline maintenance.",
        )

        # 7. Notifications & Audit Logs
        Notification.objects.create(
            user=applicant1,
            title=f"Certificate Issued ({cert_valid.certificate_number})",
            message=f"Your instrument {insts['SN-MET-2026-8841'].name} has passed verification.",
            link="/dashboard/applicant/certificates/",
            category=Notification.Category.SUCCESS,
        )
        Notification.objects.create(
            user=applicant1,
            title=f"Inspection Scheduled ({app2.application_number})",
            message=f"Inspector Clara Chen is scheduled for {app2.scheduled_date}.",
            link=f"/dashboard/applicant/applications/{app2.pk}/",
            category=Notification.Category.INFO,
        )
        Notification.objects.create(
            user=inspector1,
            title=f"Upcoming Assignment ({app2.application_number})",
            message=f"Truck Weighbridge #1 scheduled for inspection on {app2.scheduled_date}.",
            link=f"/dashboard/inspector/inspect/{app2.pk}/",
            category=Notification.Category.ACTION,
        )

        AuditLog.objects.create(
            actor=admin_user,
            actor_label=admin_user.display_name,
            action="ISSUE_CERTIFICATE",
            target_type="Certificate",
            target_id=cert_valid.certificate_number,
            details=f"Issued valid certificate {cert_valid.certificate_number} for SN-MET-2026-8841.",
        )
        AuditLog.objects.create(
            actor=admin_user,
            actor_label=admin_user.display_name,
            action="ASSIGN_INSPECTOR",
            target_type="Application",
            target_id=app2.application_number,
            details=f"Assigned Clara Chen to {app2.application_number}.",
        )
        AuditLog.objects.create(
            actor=admin_user,
            actor_label=admin_user.display_name,
            action="REVOKE_CERTIFICATE",
            target_type="Certificate",
            target_id=cert_revoked.certificate_number,
            details=f"Revoked {cert_revoked.certificate_number}: Seal broken during maintenance.",
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded MetraVerify! Sample certs: {cert_valid.certificate_number} (VALID), "
                f"{cert_expired.certificate_number} (EXPIRED), {cert_revoked.certificate_number} (REVOKED)."
            )
        )
