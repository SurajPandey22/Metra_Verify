"""Domain models for MetraVerify metrology verification and certification."""

from datetime import date
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone


class InstrumentCategory(models.Model):
    """Category of regulated measuring instruments."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    code_prefix = models.CharField(max_length=12, default="INS")
    description = models.TextField(blank=True)
    icon_name = models.CharField(max_length=40, default="scale")
    accuracy_class_info = models.CharField(max_length=120, blank=True)
    default_validity_months = models.PositiveIntegerField(default=12)

    class Meta:
        verbose_name_plural = "Instrument Categories"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Instrument(models.Model):
    """Registered measuring instrument owned by an applicant."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="instruments",
    )
    category = models.ForeignKey(
        InstrumentCategory,
        on_delete=models.PROTECT,
        related_name="instruments",
    )
    name = models.CharField(max_length=160)
    serial_number = models.CharField(max_length=100, unique=True)
    manufacturer = models.CharField(max_length=120)
    model_number = models.CharField(max_length=120)
    capacity_range = models.CharField(max_length=100, help_text="e.g. 0 - 500 kg, 0 - 120 L/min")
    accuracy_class = models.CharField(max_length=50, default="Class III")
    location = models.CharField(max_length=255)
    installed_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.serial_number})"

    @property
    def latest_certificate(self):
        return self.certificates.order_by("-issue_date", "-id").first()


class Application(models.Model):
    """Verification application submitted by an applicant for an instrument."""

    class ApplicationType(models.TextChoices):
        INITIAL = "INITIAL", "Initial Verification"
        PERIODIC = "PERIODIC", "Periodic Re-verification"
        REPAIR = "REPAIR", "Post-Repair Verification"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Review"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        SCHEDULED = "SCHEDULED", "Inspection Scheduled"
        IN_PROGRESS = "IN_PROGRESS", "Inspection In Progress"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    application_number = models.CharField(max_length=40, unique=True, editable=False)
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    instrument = models.ForeignKey(
        Instrument,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    application_type = models.CharField(
        max_length=20,
        choices=ApplicationType.choices,
        default=ApplicationType.INITIAL,
    )
    preferred_date = models.DateField(null=True, blank=True)
    facility_contact = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    assigned_inspector = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_applications",
    )
    scheduled_date = models.DateField(null=True, blank=True)
    scheduled_time = models.TimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_applications",
    )
    rejection_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.application_number} - {self.instrument.name}"

    def save(self, *args, **kwargs):
        if not self.application_number:
            year = timezone.now().year
            last = Application.objects.filter(application_number__startswith=f"APP-{year}-").order_by("-id").first()
            next_seq = 1
            if last:
                try:
                    next_seq = int(last.application_number.split("-")[-1]) + 1
                except ValueError:
                    next_seq = Application.objects.count() + 1
            self.application_number = f"APP-{year}-{next_seq:04d}"
        super().save(*args, **kwargs)

    @property
    def progress_step(self) -> int:
        mapping = {
            self.Status.PENDING: 1,
            self.Status.UNDER_REVIEW: 2,
            self.Status.SCHEDULED: 3,
            self.Status.IN_PROGRESS: 3,
            self.Status.APPROVED: 4,
            self.Status.REJECTED: 4,
        }
        return mapping.get(self.status, 1)


class Inspection(models.Model):
    """Field or lab metrology inspection conducted by an inspector."""

    class Result(models.TextChoices):
        PASS = "PASS", "Pass - Within Tolerance"
        FAIL = "FAIL", "Fail - Out of Tolerance"
        CONDITIONAL = "CONDITIONAL", "Conditional / Calibration Required"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Report"
        COMPLETED = "COMPLETED", "Completed"

    application = models.OneToOneField(
        Application,
        on_delete=models.CASCADE,
        related_name="inspection",
    )
    inspector = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="inspections",
    )
    inspection_date = models.DateTimeField(default=timezone.now)
    ambient_temperature = models.CharField(max_length=40, blank=True, default="22.5 °C")
    ambient_humidity = models.CharField(max_length=40, blank=True, default="48 % RH")
    reference_standard_used = models.CharField(max_length=160, blank=True)
    location_verified = models.BooleanField(default=True)
    overall_result = models.CharField(
        max_length=20,
        choices=Result.choices,
        default=Result.PASS,
    )
    remarks = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-inspection_date"]

    def __str__(self) -> str:
        return f"Inspection for {self.application.application_number}"


class InspectionMeasurement(models.Model):
    """Individual calibration test point recorded during an inspection."""

    inspection = models.ForeignKey(
        Inspection,
        on_delete=models.CASCADE,
        related_name="measurements",
    )
    test_point_label = models.CharField(max_length=80)
    standard_value = models.DecimalField(max_digits=12, decimal_places=4)
    measured_value = models.DecimalField(max_digits=12, decimal_places=4)
    unit = models.CharField(max_length=24, default="kg")
    tolerance = models.DecimalField(max_digits=10, decimal_places=4, default=Decimal("0.0500"))
    deviation = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal("0.0000"))
    passed = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def save(self, *args, **kwargs):
        self.deviation = abs(self.measured_value - self.standard_value)
        self.passed = self.deviation <= abs(self.tolerance)
        super().save(*args, **kwargs)


class InspectionPhoto(models.Model):
    """Photographic evidence captured during inspection."""

    inspection = models.ForeignKey(
        Inspection,
        on_delete=models.CASCADE,
        related_name="photos",
    )
    image = models.FileField(upload_to="inspection_photos/%Y/%m/")
    caption = models.CharField(max_length=160, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["uploaded_at"]


class Certificate(models.Model):
    """Official digital verification certificate with unique ID and QR payload."""

    class Status(models.TextChoices):
        VALID = "VALID", "Valid"
        EXPIRED = "EXPIRED", "Expired"
        REVOKED = "REVOKED", "Revoked"

    certificate_number = models.CharField(max_length=40, unique=True, editable=False)
    application = models.OneToOneField(
        Application,
        on_delete=models.CASCADE,
        related_name="certificate",
    )
    instrument = models.ForeignKey(
        Instrument,
        on_delete=models.CASCADE,
        related_name="certificates",
    )
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="issued_certificates",
    )
    issue_date = models.DateField(default=date.today)
    expiry_date = models.DateField()
    issuing_authority = models.CharField(
        max_length=200,
        default="MetraVerify National Weights & Measures Authority",
    )
    verification_hash = models.CharField(max_length=64, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.VALID,
        db_index=True,
    )
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="revoked_certificates",
    )
    revocation_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-issue_date", "-id"]

    def __str__(self) -> str:
        return self.certificate_number

    @property
    def effective_status(self) -> str:
        if self.status == self.Status.REVOKED:
            return self.Status.REVOKED
        if self.status == self.Status.EXPIRED or self.expiry_date < date.today():
            return self.Status.EXPIRED
        return self.Status.VALID

    def save(self, *args, **kwargs):
        if not self.certificate_number:
            year = timezone.now().year
            last = Certificate.objects.filter(certificate_number__startswith=f"MV-{year}-").order_by("-id").first()
            next_seq = 1
            if last:
                try:
                    next_seq = int(last.certificate_number.split("-")[-1]) + 1
                except ValueError:
                    next_seq = Certificate.objects.count() + 1
            self.certificate_number = f"MV-{year}-{next_seq:06d}"
        if not self.verification_hash:
            import hashlib

            raw = f"{self.certificate_number}:{self.instrument_id}:{self.issue_date}:{self.expiry_date}"
            self.verification_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24].upper()
        super().save(*args, **kwargs)


class Notification(models.Model):
    """User notifications for application status, schedules, and certificates."""

    class Category(models.TextChoices):
        INFO = "INFO", "Information"
        SUCCESS = "SUCCESS", "Success"
        WARNING = "WARNING", "Warning"
        ACTION = "ACTION", "Action Required"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=160)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.INFO)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} -> {self.user.username}"


class AuditLog(models.Model):
    """Immutable audit trail of system actions."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    actor_label = models.CharField(max_length=150, default="System")
    action = models.CharField(max_length=60, db_index=True)
    target_type = models.CharField(max_length=60)
    target_id = models.CharField(max_length=64, blank=True)
    details = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"[{self.action}] {self.target_type} #{self.target_id}"


class PlatformSettings(models.Model):
    """System-wide verification authority configuration."""

    authority_name = models.CharField(
        max_length=200,
        default="MetraVerify National Weights & Measures Authority",
    )
    authority_code = models.CharField(max_length=40, default="MV-NWMA-01")
    support_email = models.EmailField(default="compliance@metraverify.gov")
    default_validity_months = models.PositiveIntegerField(default=12)
    max_allowed_deviation_pct = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.50"))
    auto_issue_on_pass = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Platform Settings"

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
