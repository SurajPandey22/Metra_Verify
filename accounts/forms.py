"""Forms for authentication, registration, and profile management."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm

from .models import User


class LoginForm(AuthenticationForm):
    """Styled authentication form supporting username or email sign-in."""

    username = forms.CharField(
        label="Username or Email",
        widget=forms.TextInput(
            attrs={
                "class": "mv-input",
                "placeholder": "Enter username or email address",
                "autocomplete": "username",
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={
                "class": "mv-input pr-10",
                "placeholder": "Enter your password",
                "autocomplete": "current-password",
            }
        ),
    )
    remember_me = forms.BooleanField(
        required=False,
        initial=True,
        label="Keep me signed in",
        widget=forms.CheckboxInput(
            attrs={"class": "h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-600"}
        ),
    )

    def clean(self):
        identifier = (self.cleaned_data.get("username") or "").strip()
        if identifier and "@" in identifier:
            matched_user = User.objects.filter(email__iexact=identifier).first()
            if matched_user:
                self.cleaned_data["username"] = matched_user.username
        return super().clean()


class ApplicantRegistrationForm(UserCreationForm):
    """Public registration form creating an Applicant account."""

    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"class": "mv-input", "placeholder": "e.g. Elena"}),
    )
    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"class": "mv-input", "placeholder": "e.g. Vance"}),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={"class": "mv-input", "placeholder": "elena@acme-logistics.com"}),
    )
    organization_name = forms.CharField(
        max_length=200,
        required=True,
        label="Organization / Business Name",
        widget=forms.TextInput(attrs={"class": "mv-input", "placeholder": "e.g. Acme Metrology Logistics Ltd."}),
    )
    phone = forms.CharField(
        max_length=32,
        required=True,
        widget=forms.TextInput(attrs={"class": "mv-input", "placeholder": "+1 (555) 234-5678"}),
    )
    license_or_badge_id = forms.CharField(
        max_length=64,
        required=False,
        label="Business Registration / Tax ID",
        widget=forms.TextInput(attrs={"class": "mv-input", "placeholder": "Optional registration number"}),
    )
    address = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={"class": "mv-input", "rows": 2, "placeholder": "Facility street address, city, and postal code"}
        ),
    )

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "organization_name",
            "phone",
            "license_or_badge_id",
            "address",
            "password1",
            "password2",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "mv-input", "placeholder": "Choose a unique username"}
        )
        self.fields["password1"].widget.attrs.update(
            {"class": "mv-input pr-10", "placeholder": "Create a strong password"}
        )
        self.fields["password2"].widget.attrs.update(
            {"class": "mv-input pr-10", "placeholder": "Confirm your password"}
        )

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = (self.cleaned_data.get("email") or "").strip().lower()
        user.role = User.Role.APPLICANT
        if commit:
            user.save()
        return user


class ProfileUpdateForm(forms.ModelForm):
    """Profile update form shared by Applicants, Inspectors, and Admins."""

    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "email",
            "organization_name",
            "phone",
            "license_or_badge_id",
            "jurisdiction",
            "address",
        ]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "mv-input", "placeholder": "First name"}),
            "last_name": forms.TextInput(attrs={"class": "mv-input", "placeholder": "Last name"}),
            "email": forms.EmailInput(attrs={"class": "mv-input", "placeholder": "Email address"}),
            "organization_name": forms.TextInput(attrs={"class": "mv-input", "placeholder": "Organization or department"}),
            "phone": forms.TextInput(attrs={"class": "mv-input", "placeholder": "+1 (555) 000-0000"}),
            "license_or_badge_id": forms.TextInput(attrs={"class": "mv-input", "placeholder": "ID / Badge number"}),
            "jurisdiction": forms.TextInput(attrs={"class": "mv-input", "placeholder": "Assigned region or district"}),
            "address": forms.Textarea(attrs={"class": "mv-input", "rows": 3, "placeholder": "Street address"}),
        }


class StyledPasswordChangeForm(PasswordChangeForm):
    """Password change form with Tailwind styling."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "mv-input"})


class InspectorCreateForm(UserCreationForm):
    """Admin form to onboard a certified metrology inspector."""

    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"class": "mv-input", "placeholder": "First name"}),
    )
    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"class": "mv-input", "placeholder": "Last name"}),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={"class": "mv-input", "placeholder": "inspector@metraverify.gov"}),
    )
    phone = forms.CharField(
        max_length=32,
        required=True,
        widget=forms.TextInput(attrs={"class": "mv-input", "placeholder": "+1 (555) 310-8800"}),
    )
    license_or_badge_id = forms.CharField(
        max_length=64,
        required=True,
        label="Inspector Badge ID",
        widget=forms.TextInput(attrs={"class": "mv-input", "placeholder": "e.g. INSP-2026-041"}),
    )
    jurisdiction = forms.CharField(
        max_length=120,
        required=True,
        widget=forms.TextInput(attrs={"class": "mv-input", "placeholder": "e.g. Northern Metro District"}),
    )

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "phone",
            "license_or_badge_id",
            "jurisdiction",
            "password1",
            "password2",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({"class": "mv-input", "placeholder": "Inspector username"})
        self.fields["password1"].widget.attrs.update({"class": "mv-input", "placeholder": "Temporary password"})
        self.fields["password2"].widget.attrs.update({"class": "mv-input", "placeholder": "Confirm password"})

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.INSPECTOR
        user.organization_name = "National Weights & Measures Authority"
        if commit:
            user.save()
        return user
