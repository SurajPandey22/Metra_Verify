"""Inspector portal views for MetraVerify."""

from datetime import date
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from accounts.decorators import role_required
from accounts.forms import ProfileUpdateForm, StyledPasswordChangeForm

from ..forms import InspectionForm
from ..models import (
    Application,
    Certificate,
    Inspection,
    InspectionMeasurement,
    InspectionPhoto,
    Notification,
    PlatformSettings,
)
from ..utils import add_months, log_audit, notify_user


@role_required("INSPECTOR")
def inspector_dashboard(request):
    user = request.user
    assigned_qs = Application.objects.filter(assigned_inspector=user).select_related(
        "applicant", "instrument", "instrument__category"
    )
    assigned_applications = assigned_qs.count()
    upcoming_inspections = assigned_qs.filter(
        status__in=[Application.Status.SCHEDULED, Application.Status.IN_PROGRESS]
    ).count()
    pending_reports = assigned_qs.filter(
        status__in=[Application.Status.SCHEDULED, Application.Status.IN_PROGRESS]
    ).count()
    completed_inspections = Inspection.objects.filter(
        inspector=user, status=Inspection.Status.COMPLETED
    ).count()

    queue = assigned_qs.filter(
        status__in=[Application.Status.SCHEDULED, Application.Status.IN_PROGRESS]
    ).order_by("scheduled_date", "scheduled_time")[:6]

    return render(
        request,
        "inspector_portal/dashboard.html",
        {
            "stats": {
                "assigned_applications": assigned_applications,
                "upcoming_inspections": upcoming_inspections,
                "pending_reports": pending_reports,
                "completed_inspections": completed_inspections,
            },
            "queue": queue,
        },
    )


@role_required("INSPECTOR")
def inspector_assigned(request):
    q = (request.GET.get("q") or "").strip()
    status_filter = (request.GET.get("status") or "").strip()

    qs = (
        Application.objects.filter(assigned_inspector=request.user)
        .select_related("applicant", "instrument", "instrument__category")
        .order_by("-scheduled_date", "-created_at")
    )
    if q:
        qs = qs.filter(
            Q(application_number__icontains=q)
            | Q(instrument__name__icontains=q)
            | Q(instrument__serial_number__icontains=q)
            | Q(applicant__organization_name__icontains=q)
        )
    if status_filter:
        qs = qs.filter(status=status_filter)

    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "inspector_portal/assigned.html",
        {
            "page_obj": page_obj,
            "q": q,
            "status_filter": status_filter,
            "status_choices": Application.Status.choices,
        },
    )


@role_required("INSPECTOR")
def inspector_upcoming(request):
    qs = (
        Application.objects.filter(
            assigned_inspector=request.user,
            status__in=[Application.Status.SCHEDULED, Application.Status.IN_PROGRESS],
        )
        .select_related("applicant", "instrument", "instrument__category")
        .order_by("scheduled_date", "scheduled_time")
    )
    return render(request, "inspector_portal/upcoming.html", {"upcoming_apps": qs})


@role_required("INSPECTOR")
def inspector_reports(request):
    pending_apps = (
        Application.objects.filter(
            assigned_inspector=request.user,
            status__in=[Application.Status.SCHEDULED, Application.Status.IN_PROGRESS],
        )
        .select_related("applicant", "instrument", "instrument__category")
        .order_by("scheduled_date")
    )
    recent_reports = (
        Inspection.objects.filter(inspector=request.user, status=Inspection.Status.COMPLETED)
        .select_related("application", "application__instrument")
        .order_by("-completed_at")[:6]
    )
    return render(
        request,
        "inspector_portal/reports.html",
        {"pending_apps": pending_apps, "recent_reports": recent_reports},
    )


@role_required("INSPECTOR")
def inspector_conduct_inspection(request, app_id):
    application = get_object_or_404(
        Application.objects.select_related("applicant", "instrument", "instrument__category"),
        pk=app_id,
        assigned_inspector=request.user,
    )
    existing = getattr(application, "inspection", None)
    form = InspectionForm(request.POST or None, instance=existing)

    if request.method == "POST":
        if form.is_valid():
            inspection = form.save(commit=False)
            inspection.application = application
            inspection.inspector = request.user
            inspection.status = Inspection.Status.COMPLETED
            inspection.completed_at = timezone.now()
            inspection.save()

            # Parse dynamic measurement rows
            labels = request.POST.getlist("test_point_label[]")
            standards = request.POST.getlist("standard_value[]")
            measureds = request.POST.getlist("measured_value[]")
            units = request.POST.getlist("unit[]")
            tolerances = request.POST.getlist("tolerance[]")

            inspection.measurements.all().delete()
            for lbl, std, meas, unit, tol in zip(labels, standards, measureds, units, tolerances):
                lbl = lbl.strip()
                if not lbl or not std or not meas:
                    continue
                try:
                    std_dec = Decimal(std)
                    meas_dec = Decimal(meas)
                    tol_dec = Decimal(tol or "0.05")
                except InvalidOperation:
                    continue
                InspectionMeasurement.objects.create(
                    inspection=inspection,
                    test_point_label=lbl,
                    standard_value=std_dec,
                    measured_value=meas_dec,
                    unit=(unit or "kg").strip(),
                    tolerance=tol_dec,
                )

            # Save uploaded inspection photos
            for idx, uploaded_file in enumerate(request.FILES.getlist("photos")):
                InspectionPhoto.objects.create(
                    inspection=inspection,
                    image=uploaded_file,
                    caption=f"Field evidence #{idx + 1}",
                )

            settings_obj = PlatformSettings.get_solo()
            if inspection.overall_result == Inspection.Result.PASS:
                application.status = (
                    Application.Status.APPROVED
                    if settings_obj.auto_issue_on_pass
                    else Application.Status.UNDER_REVIEW
                )
                application.save(update_fields=["status", "updated_at"])

                if settings_obj.auto_issue_on_pass and not hasattr(application, "certificate"):
                    validity_months = (
                        application.instrument.category.default_validity_months
                        or settings_obj.default_validity_months
                    )
                    issue_dt = date.today()
                    expiry_dt = add_months(issue_dt, validity_months)
                    cert = Certificate.objects.create(
                        application=application,
                        instrument=application.instrument,
                        issued_by=request.user,
                        issue_date=issue_dt,
                        expiry_date=expiry_dt,
                        issuing_authority=settings_obj.authority_name,
                    )
                    notify_user(
                        application.applicant,
                        f"Verification Passed & Certified ({cert.certificate_number})",
                        f"{application.instrument.name} passed inspection and received certificate {cert.certificate_number}.",
                        link=reverse("verification:applicant_certificates"),
                        category=Notification.Category.SUCCESS,
                    )
            elif inspection.overall_result == Inspection.Result.FAIL:
                application.status = Application.Status.REJECTED
                application.rejection_reason = inspection.remarks or "Instrument failed metrology tolerance inspection."
                application.save(update_fields=["status", "rejection_reason", "updated_at"])
                notify_user(
                    application.applicant,
                    f"Inspection Failed ({application.application_number})",
                    f"{application.instrument.name} did not meet calibration tolerances. Review inspector remarks.",
                    link=reverse("verification:applicant_application_detail", args=[application.pk]),
                    category=Notification.Category.WARNING,
                )
            else:
                application.status = Application.Status.UNDER_REVIEW
                application.save(update_fields=["status", "updated_at"])

            log_audit(
                request,
                request.user,
                "SUBMIT_INSPECTION",
                "Inspection",
                inspection.pk,
                f"Submitted {inspection.overall_result} report for {application.application_number}.",
            )
            messages.success(
                request,
                f"Inspection report for {application.application_number} submitted ({inspection.get_overall_result_display()}).",
            )
            return redirect("verification:inspector_completed")
        messages.error(request, "Please check the inspection form fields for errors.")

    existing_measurements = existing.measurements.all() if existing else []
    return render(
        request,
        "inspector_portal/inspection_form.html",
        {
            "application": application,
            "form": form,
            "existing": existing,
            "existing_measurements": existing_measurements,
        },
    )


@role_required("INSPECTOR")
def inspector_completed(request):
    q = (request.GET.get("q") or "").strip()
    result_filter = (request.GET.get("result") or "").strip()

    qs = (
        Inspection.objects.filter(inspector=request.user, status=Inspection.Status.COMPLETED)
        .select_related("application", "application__instrument", "application__applicant")
        .prefetch_related("measurements", "photos")
        .order_by("-completed_at")
    )
    if q:
        qs = qs.filter(
            Q(application__application_number__icontains=q)
            | Q(application__instrument__name__icontains=q)
            | Q(application__instrument__serial_number__icontains=q)
        )
    if result_filter:
        qs = qs.filter(overall_result=result_filter)

    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "inspector_portal/completed.html",
        {
            "page_obj": page_obj,
            "q": q,
            "result_filter": result_filter,
            "result_choices": Inspection.Result.choices,
        },
    )


@role_required("INSPECTOR")
def inspector_profile(request):
    profile_form = ProfileUpdateForm(instance=request.user)
    password_form = StyledPasswordChangeForm(user=request.user)

    if request.method == "POST":
        if request.POST.get("form_type") == "password":
            password_form = StyledPasswordChangeForm(user=request.user, data=request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Password updated successfully.")
                return redirect("verification:inspector_profile")
            messages.error(request, "Please correct the password errors below.")
        else:
            profile_form = ProfileUpdateForm(request.POST, instance=request.user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Inspector profile updated.")
                return redirect("verification:inspector_profile")
            messages.error(request, "Please check the profile form fields.")

    return render(
        request,
        "inspector_portal/profile.html",
        {"profile_form": profile_form, "password_form": password_form},
    )
