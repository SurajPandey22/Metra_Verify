"""Custom user model and profile fields for MetraVerify roles."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Platform user supporting Admin, Applicant, and Inspector roles."""

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Administrator"
        APPLICANT = "APPLICANT", "Applicant"
        INSPECTOR = "INSPECTOR", "Inspector"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.APPLICANT,
        db_index=True,
    )
    organization_name = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    address = models.TextField(blank=True)
    license_or_badge_id = models.CharField(
        max_length=64,
        blank=True,
        help_text="Business registration ID for applicants or inspector badge ID.",
    )
    jurisdiction = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self) -> str:
        display = self.get_full_name() or self.username
        return f"{display} ({self.get_role_display()})"

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_applicant_role(self) -> bool:
        return self.role == self.Role.APPLICANT

    @property
    def is_inspector_role(self) -> bool:
        return self.role == self.Role.INSPECTOR

    @property
    def display_name(self) -> str:
        return self.get_full_name() or self.organization_name or self.username
