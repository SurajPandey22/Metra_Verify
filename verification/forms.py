"""Django forms for instruments, applications, inspections, certificates, and settings."""

from django import forms

from accounts.models import User

from .models import Application, Instrument, Inspection, PlatformSettings


class InstrumentForm(forms.ModelForm):
    """Form for registering or updating a measuring instrument."""

    class Meta:
        model = Instrument
        fields = [
            "category",
            "name",
            "serial_number",
            "manufacturer",
            "model_number",
            "capacity_range",
            "accuracy_class",
            "location",
            "installed_date",
        ]
        widgets = {
            "category": forms.Select(attrs={"class": "mv-select"}),
            "name": forms.TextInput(
                attrs={"class": "mv-input", "placeholder": "e.g. Platform Digital Scale - Bay 4"}
            ),
            "serial_number": forms.TextInput(
                attrs={"class": "mv-input", "placeholder": "e.g. SN-MET-2026-8841"}
            ),
            "manufacturer": forms.TextInput(
                attrs={"class": "mv-input", "placeholder": "e.g. Mettler Toledo / Avery Weigh-Tronix"}
            ),
            "model_number": forms.TextInput(
                attrs={"class": "mv-input", "placeholder": "e.g. IND570-500KG"}
            ),
            "capacity_range": forms.TextInput(
                attrs={"class": "mv-input", "placeholder": "e.g. 0 – 500 kg (d = 0.05 kg)"}
            ),
            "accuracy_class": forms.Select(
                attrs={"class": "mv-select"},
                choices=[
                    ("Class I", "Class I (Special Accuracy)"),
                    ("Class II", "Class II (High Accuracy)"),
                    ("Class III", "Class III (Medium / Commercial)"),
                    ("Class IIII", "Class IIII (Ordinary)"),
                    ("Class 0.5", "Class 0.5 (Flow / Liquid)"),
                    ("Class 1.0", "Class 1.0 (Industrial Standard)"),
                ],
            ),
            "location": forms.TextInput(
                attrs={"class": "mv-input", "placeholder": "Warehouse B, Loading Dock 2, Austin TX"}
            ),
            "installed_date": forms.DateInput(attrs={"class": "mv-input", "type": "date"}),
        }


class ApplicationCreateForm(forms.ModelForm):
    """Form for applicants to submit a verification application."""

    class Meta:
        model = Application
        fields = ["instrument", "application_type", "preferred_date", "facility_contact", "notes"]
        widgets = {
            "instrument": forms.Select(attrs={"class": "mv-select"}),
            "application_type": forms.Select(attrs={"class": "mv-select"}),
            "preferred_date": forms.DateInput(attrs={"class": "mv-input", "type": "date"}),
            "facility_contact": forms.TextInput(
                attrs={"class": "mv-input", "placeholder": "Site supervisor name & phone"}
            ),
            "notes": forms.Textarea(
                attrs={
                    "class": "mv-input",
                    "rows": 3,
                    "placeholder": "Access instructions, calibration history, or special scheduling notes...",
                }
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["instrument"].queryset = Instrument.objects.filter(owner=user, is_active=True)


class AssignInspectorForm(forms.Form):
    """Admin form to assign an inspector and schedule an inspection date."""

    inspector = forms.ModelChoiceField(
        queryset=User.objects.filter(role=User.Role.INSPECTOR, is_active=True),
        widget=forms.Select(attrs={"class": "mv-select"}),
        label="Assign Inspector",
    )
    scheduled_date = forms.DateField(
        widget=forms.DateInput(attrs={"class": "mv-input", "type": "date"}),
        label="Scheduled Inspection Date",
    )
    scheduled_time = forms.TimeField(
        required=False,
        widget=forms.TimeInput(attrs={"class": "mv-input", "type": "time"}),
        label="Preferred Time Window",
    )


class InspectionForm(forms.ModelForm):
    """Inspector field report submission form."""

    class Meta:
        model = Inspection
        fields = [
            "ambient_temperature",
            "ambient_humidity",
            "reference_standard_used",
            "location_verified",
            "overall_result",
            "remarks",
        ]
        widgets = {
            "ambient_temperature": forms.TextInput(
                attrs={"class": "mv-input", "placeholder": "e.g. 22.4 °C"}
            ),
            "ambient_humidity": forms.TextInput(
                attrs={"class": "mv-input", "placeholder": "e.g. 46 % RH"}
            ),
            "reference_standard_used": forms.TextInput(
                attrs={
                    "class": "mv-input",
                    "placeholder": "e.g. NIST-Traceable Class F1 Calibration Weight Set #CW-902",
                }
            ),
            "location_verified": forms.CheckboxInput(
                attrs={"class": "h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-600"}
            ),
            "overall_result": forms.Select(attrs={"class": "mv-select"}),
            "remarks": forms.Textarea(
                attrs={
                    "class": "mv-input",
                    "rows": 4,
                    "placeholder": "Document seal integrity, zero-drift observations, eccentric loading notes, or corrective actions...",
                }
            ),
        }


class CertificateRevokeForm(forms.Form):
    """Form for revoking an active certificate with an audit reason."""

    revocation_reason = forms.CharField(
        required=True,
        label="Reason for Revocation",
        widget=forms.Textarea(
            attrs={
                "class": "mv-input",
                "rows": 3,
                "placeholder": "Specify the regulatory or calibration failure reason for revoking this certificate...",
            }
        ),
    )


class PlatformSettingsForm(forms.ModelForm):
    """Admin configuration form for authority defaults."""

    class Meta:
        model = PlatformSettings
        fields = [
            "authority_name",
            "authority_code",
            "support_email",
            "default_validity_months",
            "max_allowed_deviation_pct",
            "auto_issue_on_pass",
        ]
        widgets = {
            "authority_name": forms.TextInput(attrs={"class": "mv-input"}),
            "authority_code": forms.TextInput(attrs={"class": "mv-input"}),
            "support_email": forms.EmailInput(attrs={"class": "mv-input"}),
            "default_validity_months": forms.NumberInput(attrs={"class": "mv-input", "min": 1, "max": 60}),
            "max_allowed_deviation_pct": forms.NumberInput(attrs={"class": "mv-input", "step": "0.01"}),
            "auto_issue_on_pass": forms.CheckboxInput(
                attrs={"class": "h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-600"}
            ),
        }
