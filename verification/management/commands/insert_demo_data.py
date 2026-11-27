"""Insert rich additional metrology records into MetraVerify for pagination, charts, and testing."""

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
)


class Command(BaseCommand):
    help = "Insert additional realistic applicants, inspectors, instruments, applications, inspections, and certificates."

    def handle(self, *args, **options):
        admin_user = User.objects.filter(role=User.Role.ADMIN).first()
        categories = {c.slug: c for c in InstrumentCategory.objects.all()}
        if not categories:
            self.stderr.write("Run seed_metraverify first to initialize categories.")
            return

        # Additional Inspectors
        extra_inspectors = [
            ("inspector3", "Sonia", "Reyes", "sonia.reyes@metraverify.gov", "INSP-2026-041", "Southern Industrial Corridor", "+1 (555) 310-5521"),
            ("inspector4", "Liam", "Kowalski", "liam.kowalski@metraverify.gov", "INSP-2026-053", "Eastern Agro & Grain Belt", "+1 (555) 310-6640"),
        ]
        inspectors = list(User.objects.filter(role=User.Role.INSPECTOR))
        for uname, fn, ln, email, badge, jur, phone in extra_inspectors:
            insp, created = User.objects.get_or_create(
                username=uname,
                defaults={
                    "first_name": fn,
                    "last_name": ln,
                    "email": email,
                    "role": User.Role.INSPECTOR,
                    "organization_name": "National Weights & Measures Authority",
                    "license_or_badge_id": badge,
                    "jurisdiction": jur,
                    "phone": phone,
                },
            )
            if created:
                insp.set_password("Inspector@1234")
                insp.save()
                inspectors.append(insp)

        # Additional Applicants
        extra_applicants = [
            ("applicant3", "Nadia", "Khoury", "nadia@biomedlabs.org", "BioMed Cold Storage & Labs", "BUS-REG-64320", "+1 (555) 412-9011", "710 Biotech Park, Suite 4B"),
            ("applicant4", "Thomas", "Bergman", "t.bergman@midwestgrain.com", "Midwest Grain Co-op", "BUS-REG-55219", "+1 (555) 602-7745", "920 Silo Terminal Ave"),
            ("applicant5", "Mei", "Lin", "mei.lin@pacificmarine.io", "Pacific Marine Bunkering", "BUS-REG-88301", "+1 (555) 745-3320", "Pier 14 Maritime Terminal"),
            ("applicant6", "Carlos", "Mendez", "c.mendez@valleydairy.com", "Valley Dairy Processing", "BUS-REG-39104", "+1 (555) 519-4822", "305 Creamery Lane"),
        ]
        applicants = list(User.objects.filter(role=User.Role.APPLICANT))
        for uname, fn, ln, email, org, reg_id, phone, addr in extra_applicants:
            app_user, created = User.objects.get_or_create(
                username=uname,
                defaults={
                    "first_name": fn,
                    "last_name": ln,
                    "email": email,
                    "role": User.Role.APPLICANT,
                    "organization_name": org,
                    "license_or_badge_id": reg_id,
                    "phone": phone,
                    "address": addr,
                },
            )
            if created:
                app_user.set_password("Applicant@1234")
                app_user.save()
                applicants.append(app_user)

        app_by_username = {u.username: u for u in applicants}

        # Additional Instruments across all categories
        extra_instruments = [
            ("SN-BIO-2026-1102", "applicant3", "precision-thermometers", "Cryo Freezer Reference Probe #1", "Fluke Calibration", "1524-RTD", "-80 °C to +100 °C", "Class I", "Cleanroom Vault A"),
            ("SN-BIO-2026-1109", "applicant3", "weighing-scales", "Analytical Microbalance – Lab 2", "Sartorius", "Cubis II MCA", "0 – 220 g (d = 0.01 mg)", "Class I", "Formulation Lab 2"),
            ("SN-GRN-2026-2240", "applicant4", "weighing-scales", "Hopper Batching Scale – Silo 3", "Rice Lake", "920i-25T", "0 – 25,000 kg (e = 5 kg)", "Class III", "Silo 3 Conveyor"),
            ("SN-GRN-2026-2255", "applicant4", "volumetric-measures", "Standard 500L Grain Proving Vessel", "Mettler Prover", "PV-500-SS", "0 – 500 L", "Class 0.5", "Calibration Bay West"),
            ("SN-MAR-2026-3310", "applicant5", "liquid-flow-meters", "Marine Bunker Custody Flowmeter", "Krohne", "OPTIMASS 6400", "50 – 4,000 L/min", "Class 0.5", "Pier 14 Manifold A"),
            ("SN-MAR-2026-3318", "applicant5", "fuel-dispensers", "Dockside Marine Diesel Dispenser", "Wayne Fueling", "Helix 6000", "10 – 150 L/min", "Class 0.5", "Berth 2 Fuel Island"),
            ("SN-DRY-2026-4401", "applicant6", "liquid-flow-meters", "Sanitary Milk Intake Flow Meter", "Endress+Hauser", "Promass F 300", "20 – 1,200 L/min", "Class 0.5", "Receiving Bay 1"),
            ("SN-DRY-2026-4415", "applicant6", "pressure-gauges", "Pasteurizer Differential Pressure Gauge", "Ashcroft", "1279-4.5", "0 – 16 bar", "Class 1.0", "Thermal Line 2"),
            ("SN-APX-2026-9901", "applicant1", "pressure-gauges", "Refrigeration Line Safety Gauge", "WIKA", "233.50-100", "0 – 40 bar", "Class 1.0", "Compressor Room B"),
            ("SN-HOR-2026-9908", "applicant2", "volumetric-measures", "2000L Mobile Tank Prover", "Seraphin", "PRO-2000", "0 – 2,000 L", "Class 0.5", "Depot Yard South"),
        ]

        created_instruments = []
        for sn, owner_uname, cat_slug, name, mfr, mdl, cap, acc, loc in extra_instruments:
            owner = app_by_username.get(owner_uname) or applicants[0]
            cat = categories.get(cat_slug) or next(iter(categories.values()))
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
                    "installed_date": date(2025, 8, 1),
                },
            )
            created_instruments.append(inst)

        now = timezone.now()
        today = date.today()

        # Create Applications across past 6 months + different workflow stages
        specs = [
            ("SN-BIO-2026-1102", Application.ApplicationType.INITIAL, Application.Status.APPROVED, 140, True, Inspection.Result.PASS, "VALID"),
            ("SN-BIO-2026-1109", Application.ApplicationType.PERIODIC, Application.Status.SCHEDULED, 6, False, None, None),
            ("SN-GRN-2026-2240", Application.ApplicationType.INITIAL, Application.Status.APPROVED, 95, True, Inspection.Result.PASS, "VALID"),
            ("SN-GRN-2026-2255", Application.ApplicationType.PERIODIC, Application.Status.UNDER_REVIEW, 3, False, None, None),
            ("SN-MAR-2026-3310", Application.ApplicationType.INITIAL, Application.Status.APPROVED, 65, True, Inspection.Result.PASS, "VALID"),
            ("SN-MAR-2026-3318", Application.ApplicationType.REPAIR, Application.Status.IN_PROGRESS, 2, False, None, None),
            ("SN-DRY-2026-4401", Application.ApplicationType.PERIODIC, Application.Status.APPROVED, 35, True, Inspection.Result.PASS, "VALID"),
            ("SN-DRY-2026-4415", Application.ApplicationType.INITIAL, Application.Status.PENDING, 1, False, None, None),
            ("SN-APX-2026-9901", Application.ApplicationType.PERIODIC, Application.Status.APPROVED, 155, True, Inspection.Result.PASS, "EXPIRED"),
            ("SN-HOR-2026-9908", Application.ApplicationType.INITIAL, Application.Status.SCHEDULED, 5, False, None, None),
        ]

        created_apps = 0
        created_certs = 0
        for idx, (sn, app_type, status, days_ago, make_insp, insp_result, cert_state) in enumerate(specs):
            inst = Instrument.objects.filter(serial_number=sn).first()
            if not inst or inst.applications.exists():
                continue

            inspector = inspectors[idx % len(inspectors)] if status != Application.Status.PENDING else None
            sched_dt = (today + timedelta(days=4 + idx)) if status in (Application.Status.SCHEDULED, Application.Status.IN_PROGRESS) else (today - timedelta(days=max(1, days_ago - 3)))

            app = Application.objects.create(
                applicant=inst.owner,
                instrument=inst,
                application_type=app_type,
                preferred_date=today + timedelta(days=5 + idx),
                facility_contact=f"{inst.owner.display_name} • {inst.owner.phone}",
                notes=f"Scheduled compliance verification for {inst.name}.",
                status=status,
                assigned_inspector=inspector,
                scheduled_date=sched_dt if inspector else None,
                scheduled_time=time(10, 30) if inspector else None,
                reviewed_by=admin_user if inspector else None,
            )
            Application.objects.filter(pk=app.pk).update(created_at=now - timedelta(days=days_ago))
            created_apps += 1

            if make_insp and inspector:
                insp = Inspection.objects.create(
                    application=app,
                    inspector=inspector,
                    inspection_date=now - timedelta(days=max(1, days_ago - 2)),
                    ambient_temperature="21.5 °C",
                    ambient_humidity="47 % RH",
                    reference_standard_used=f"Certified Traceable Master Standard #{100 + idx}",
                    location_verified=True,
                    overall_result=insp_result,
                    remarks="Instrument verified within permissible tolerance limits; tamper-evident seal affixed.",
                    status=Inspection.Status.COMPLETED,
                    completed_at=now - timedelta(days=max(1, days_ago - 2)),
                )
                InspectionMeasurement.objects.create(
                    inspection=insp,
                    test_point_label="Low Range Check",
                    standard_value=Decimal("10.0000"),
                    measured_value=Decimal("10.0100"),
                    unit="unit",
                    tolerance=Decimal("0.0500"),
                )
                InspectionMeasurement.objects.create(
                    inspection=insp,
                    test_point_label="High Range Check",
                    standard_value=Decimal("100.0000"),
                    measured_value=Decimal("100.0200"),
                    unit="unit",
                    tolerance=Decimal("0.1000"),
                )

            if cert_state:
                issue_dt = today - timedelta(days=max(1, days_ago - 2))
                expiry_dt = (today - timedelta(days=18)) if cert_state == "EXPIRED" else (issue_dt + timedelta(days=365))
                cert = Certificate.objects.create(
                    application=app,
                    instrument=inst,
                    issued_by=admin_user,
                    issue_date=issue_dt,
                    expiry_date=expiry_dt,
                    status=Certificate.Status.EXPIRED if cert_state == "EXPIRED" else Certificate.Status.VALID,
                )
                created_certs += 1

                Notification.objects.create(
                    user=inst.owner,
                    title=f"Certificate {cert.certificate_number} ({cert.effective_status})",
                    message=f"Certificate status updated for {inst.name} ({inst.serial_number}).",
                    link=f"/verify/{cert.certificate_number}/",
                    category=Notification.Category.SUCCESS if cert_state == "VALID" else Notification.Category.WARNING,
                )

                AuditLog.objects.create(
                    actor=admin_user,
                    actor_label=admin_user.display_name if admin_user else "System",
                    action="ISSUE_CERTIFICATE",
                    target_type="Certificate",
                    target_id=cert.certificate_number,
                    details=f"Issued {cert.effective_status} certificate {cert.certificate_number} for {inst.serial_number}.",
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Inserted {created_apps} applications & {created_certs} certificates. "
                f"Totals -> Users: {User.objects.count()}, Instruments: {Instrument.objects.count()}, "
                f"Applications: {Application.objects.count()}, Certificates: {Certificate.objects.count()}."
            )
        )
