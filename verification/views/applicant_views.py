"""Applicant portal views for MetraVerify."""

from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.forms import ProfileUpdateForm, StyledPasswordChangeForm
from accounts.models import User

from ..forms import ApplicationCreateForm, InstrumentForm
from ..models import Application, Certificate, Instrument, InstrumentCategory, Notification
from ..utils import log_audit, notify_user


@role_required("APPLICANT")
def applicant_dashboard(request):
    user = request.user
    registered_instruments = Instrument.objects.filter(owner=user, is_active=True).count()
    pending_applications = Application.objects.filter(
        applicant=user,
        status__in=[
            Application.Status.PENDING,
            Application.Status.UNDER_REVIEW,
            Application.Status.SCHEDULED,
            Application.Status.IN_PROGRESS,
        ],
    ).count()
    approved_applications = Application.objects.filter(
        applicant=user, status=Application.Status.APPROVED
    ).count()
    issued_certificates = Certificate.objects.filter(instrument__owner=user).count()

    recent_applications = Application.objects.filter(applicant=user).select_related(
        "instrument", "instrument__category", "assigned_inspector"
    )[:5]
    active_application = recent_applications[0] if recent_applications else None

    return render(
        request,
        "applicant_portal/dashboard.html",
        {
            "stats": {
                "registered_instruments": registered_instruments,
                "pending_applications": pending_applications,
                "approved_applications": approved_applications,
                "issued_certificates": issued_certificates,
            },
            "recent_applications": recent_applications,
            "active_application": active_application,
        },
    )


@role_required("APPLICANT")
def applicant_instruments(request):
    q = (request.GET.get("q") or "").strip()
    category_id = (request.GET.get("category") or "").strip()

    qs = Instrument.objects.filter(owner=request.user).select_related("category").order_by("-created_at")
    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(serial_number__icontains=q)
            | Q(manufacturer__icontains=q)
            | Q(location__icontains=q)
        )
    if category_id:
        qs = qs.filter(category_id=category_id)

    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "applicant_portal/instruments.html",
        {
            "page_obj": page_obj,
            "q": q,
            "category_id": category_id,
            "categories": InstrumentCategory.objects.all(),
        },
    )


@role_required("APPLICANT")
def applicant_instrument_register(request):
    form = InstrumentForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            instrument = form.save(commit=False)
            instrument.owner = request.user
            instrument.save()
            log_audit(
                request,
                request.user,
                "REGISTER_INSTRUMENT",
                "Instrument",
                instrument.serial_number,
                f"Registered instrument {instrument.name} ({instrument.serial_number}).",
            )
            messages.success(request, f"Instrument '{instrument.name}' registered successfully.")
            return redirect("verification:applicant_instruments")
        messages.error(request, "Please correct the errors below to register your instrument.")

    return render(request, "applicant_portal/instrument_form.html", {"form": form, "is_edit": False})


@role_required("APPLICANT")
def applicant_instrument_edit(request, pk):
    instrument = get_object_or_404(Instrument, pk=pk, owner=request.user)
    form = InstrumentForm(request.POST or None, instance=instrument)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            log_audit(
                request,
                request.user,
                "UPDATE_INSTRUMENT",
                "Instrument",
                instrument.serial_number,
                f"Updated instrument details for {instrument.name}.",
            )
            messages.success(request, "Instrument details updated.")
            return redirect("verification:applicant_instruments")
        messages.error(request, "Please check the form for validation errors.")

    return render(
        request,
        "applicant_portal/instrument_form.html",
        {"form": form, "is_edit": True, "instrument": instrument},
    )


@role_required("APPLICANT")
@require_POST
def applicant_instrument_delete(request, pk):
    instrument = get_object_or_404(Instrument, pk=pk, owner=request.user)
    if instrument.applications.exists():
        instrument.is_active = False
        instrument.save(update_fields=["is_active"])
        messages.info(request, f"Instrument '{instrument.name}' archived because it has verification history.")
    else:
        name = instrument.name
        instrument.delete()
        messages.success(request, f"Instrument '{name}' removed.")
    return redirect("verification:applicant_instruments")


@role_required("APPLICANT")
def applicant_application_create(request):
    instruments_count = Instrument.objects.filter(owner=request.user, is_active=True).count()
    initial = {}
    preselected_id = request.GET.get("instrument")
    if preselected_id:
        initial["instrument"] = preselected_id

    form = ApplicationCreateForm(request.POST or None, user=request.user, initial=initial)
    if request.method == "POST":
        if form.is_valid():
            app = form.save(commit=False)
            app.applicant = request.user
            app.status = Application.Status.PENDING
            app.save()
            log_audit(
                request,
                request.user,
                "SUBMIT_APPLICATION",
                "Application",
                app.application_number,
                f"Submitted {app.get_application_type_display()} for {app.instrument.name}.",
            )
            for admin_user in User.objects.filter(role=User.Role.ADMIN, is_active=True):
                notify_user(
                    admin_user,
                    f"New Application ({app.application_number})",
                    f"{request.user.display_name} submitted an application for {app.instrument.name}.",
                    link=reverse("verification:admin_application_detail", args=[app.pk]),
                    category=Notification.Category.ACTION,
                )
            messages.success(request, f"Application {app.application_number} submitted for review.")
            return redirect("verification:applicant_application_detail", pk=app.pk)
        messages.error(request, "Please fix the errors in your application form.")

    return render(
        request,
        "applicant_portal/application_new.html",
        {"form": form, "instruments_count": instruments_count},
    )


@role_required("APPLICANT")
def applicant_applications(request):
    q = (request.GET.get("q") or "").strip()
    status_filter = (request.GET.get("status") or "").strip()

    qs = (
        Application.objects.filter(applicant=request.user)
        .select_related("instrument", "instrument__category", "assigned_inspector")
        .order_by("-created_at")
    )
    if q:
        qs = qs.filter(
            Q(application_number__icontains=q)
            | Q(instrument__name__icontains=q)
            | Q(instrument__serial_number__icontains=q)
        )
    if status_filter:
        qs = qs.filter(status=status_filter)

    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "applicant_portal/applications.html",
        {
            "page_obj": page_obj,
            "q": q,
            "status_filter": status_filter,
            "status_choices": Application.Status.choices,
        },
    )


@role_required("APPLICANT")
def applicant_application_detail(request, pk):
    application = get_object_or_404(
        Application.objects.select_related("instrument", "instrument__category", "assigned_inspector"),
        pk=pk,
        applicant=request.user,
    )
    inspection = getattr(application, "inspection", None)
    certificate = getattr(application, "certificate", None)
    return render(
        request,
        "applicant_portal/application_detail.html",
        {
            "application": application,
            "inspection": inspection,
            "certificate": certificate,
        },
    )


@role_required("APPLICANT")
def applicant_schedule(request):
    qs = (
        Application.objects.filter(
            applicant=request.user,
            status__in=[Application.Status.SCHEDULED, Application.Status.IN_PROGRESS],
        )
        .select_related("instrument", "assigned_inspector")
        .order_by("scheduled_date", "scheduled_time")
    )
    return render(request, "applicant_portal/schedule.html", {"scheduled_apps": qs})


@role_required("APPLICANT")
def applicant_certificates(request):
    q = (request.GET.get("q") or "").strip()
    qs = (
        Certificate.objects.filter(instrument__owner=request.user)
        .select_related("instrument", "instrument__category", "application")
        .order_by("-issue_date", "-id")
    )
    if q:
        qs = qs.filter(
            Q(certificate_number__icontains=q)
            | Q(instrument__name__icontains=q)
            | Q(instrument__serial_number__icontains=q)
        )
    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(request, "applicant_portal/certificates.html", {"page_obj": page_obj, "q": q})


@role_required("APPLICANT")
def applicant_notifications(request):
    if request.method == "POST" and request.POST.get("action") == "mark_all":
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        messages.success(request, "All notifications marked as read.")
        return redirect("verification:applicant_notifications")

    qs = Notification.objects.filter(user=request.user).order_by("-created_at")
    page_obj = Paginator(qs, 12).get_page(request.GET.get("page"))
    return render(request, "applicant_portal/notifications.html", {"page_obj": page_obj})


@role_required("APPLICANT")
def applicant_profile(request):
    profile_form = ProfileUpdateForm(instance=request.user)
    password_form = StyledPasswordChangeForm(user=request.user)

    if request.method == "POST":
        if request.POST.get("form_type") == "password":
            password_form = StyledPasswordChangeForm(user=request.user, data=request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Password updated successfully.")
                return redirect("verification:applicant_profile")
            messages.error(request, "Please correct the password errors below.")
        else:
            profile_form = ProfileUpdateForm(request.POST, instance=request.user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Profile information updated.")
                return redirect("verification:applicant_profile")
            messages.error(request, "Please fix the profile form errors.")

    return render(
        request,
        "applicant_portal/profile.html",
        {"profile_form": profile_form, "password_form": password_form},
    )
