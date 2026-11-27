"""Administrator portal views for MetraVerify."""

import csv
from datetime import date, timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.forms import InspectorCreateForm
from accounts.models import User

from ..forms import AssignInspectorForm, CertificateRevokeForm, PlatformSettingsForm
from ..models import (
    Application,
    AuditLog,
    Certificate,
    Inspection,
    Instrument,
    InstrumentCategory,
    Notification,
    PlatformSettings,
)
from ..utils import add_months, log_audit, notify_user


@role_required("ADMIN")
def admin_dashboard(request):
    today = date.today()
    total_applicants = User.objects.filter(role=User.Role.APPLICANT).count()
    total_instruments = Instrument.objects.count()
    pending_applications = Application.objects.filter(
        status__in=[Application.Status.PENDING, Application.Status.UNDER_REVIEW]
    ).count()
    completed_inspections = Inspection.objects.filter(status=Inspection.Status.COMPLETED).count()
    certificates_issued = Certificate.objects.count()
    expired_certificates = Certificate.objects.filter(
        Q(status=Certificate.Status.EXPIRED)
        | Q(status=Certificate.Status.VALID, expiry_date__lt=today)
    ).count()

    # Monthly application chart (last 6 months from DB)
    six_months_ago = timezone.now() - timedelta(days=180)
    monthly_qs = (
        Application.objects.filter(created_at__gte=six_months_ago)
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Count("id"))
        .order_by("month")
    )
    monthly_labels = [row["month"].strftime("%b %Y") for row in monthly_qs if row["month"]]
    monthly_counts = [row["total"] for row in monthly_qs if row["month"]]

    # Application status distribution chart
    status_counts_qs = Application.objects.values("status").annotate(total=Count("id"))
    status_map = {row["status"]: row["total"] for row in status_counts_qs}
    status_labels = [label for _, label in Application.Status.choices]
    status_values = [status_map.get(code, 0) for code, _ in Application.Status.choices]

    recent_applications = Application.objects.select_related(
        "applicant", "instrument", "instrument__category", "assigned_inspector"
    )[:6]
    recent_activities = AuditLog.objects.select_related("actor")[:8]

    return render(
        request,
        "admin_portal/dashboard.html",
        {
            "stats": {
                "total_applicants": total_applicants,
                "total_instruments": total_instruments,
                "pending_applications": pending_applications,
                "completed_inspections": completed_inspections,
                "certificates_issued": certificates_issued,
                "expired_certificates": expired_certificates,
            },
            "monthly_chart": {"labels": monthly_labels, "data": monthly_counts},
            "status_chart": {"labels": status_labels, "data": status_values},
            "recent_applications": recent_applications,
            "recent_activities": recent_activities,
        },
    )


@role_required("ADMIN")
def admin_applicants(request):
    q = (request.GET.get("q") or "").strip()
    status_filter = (request.GET.get("status") or "").strip()

    qs = (
        User.objects.filter(role=User.Role.APPLICANT)
        .annotate(
            instrument_count=Count("instruments", distinct=True),
            application_count=Count("applications", distinct=True),
        )
        .order_by("-date_joined")
    )
    if q:
        qs = qs.filter(
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(email__icontains=q)
            | Q(organization_name__icontains=q)
        )
    if status_filter == "active":
        qs = qs.filter(is_active=True)
    elif status_filter == "inactive":
        qs = qs.filter(is_active=False)

    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "admin_portal/applicants.html",
        {"page_obj": page_obj, "q": q, "status_filter": status_filter},
    )


@role_required("ADMIN")
@require_POST
def admin_toggle_user_active(request, user_id):
    target = get_object_or_404(User, pk=user_id)
    if target.pk == request.user.pk:
        messages.warning(request, "You cannot deactivate your own active admin account.")
        return redirect(request.META.get("HTTP_REFERER") or "verification:admin_dashboard")
    target.is_active = not target.is_active
    target.save(update_fields=["is_active"])
    state_label = "activated" if target.is_active else "deactivated"
    log_audit(request, request.user, "USER_STATUS", "User", target.pk, f"{target.username} was {state_label}.")
    messages.success(request, f"Account {target.username} has been {state_label}.")
    return redirect(request.META.get("HTTP_REFERER") or "verification:admin_applicants")


@role_required("ADMIN")
def admin_inspectors(request):
    q = (request.GET.get("q") or "").strip()
    form = InspectorCreateForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            inspector = form.save()
            log_audit(
                request,
                request.user,
                "CREATE_INSPECTOR",
                "User",
                inspector.pk,
                f"Onboarded inspector {inspector.display_name} ({inspector.license_or_badge_id}).",
            )
            messages.success(request, f"Inspector {inspector.display_name} created successfully.")
            return redirect("verification:admin_inspectors")
        messages.error(request, "Please correct the errors in the inspector onboarding form.")

    qs = (
        User.objects.filter(role=User.Role.INSPECTOR)
        .annotate(
            assigned_count=Count("assigned_applications", distinct=True),
            completed_count=Count("inspections", distinct=True),
        )
        .order_by("-date_joined")
    )
    if q:
        qs = qs.filter(
            Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(username__icontains=q)
            | Q(license_or_badge_id__icontains=q)
            | Q(jurisdiction__icontains=q)
        )
    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "admin_portal/inspectors.html",
        {"page_obj": page_obj, "q": q, "form": form},
    )


@role_required("ADMIN")
def admin_instruments(request):
    q = (request.GET.get("q") or "").strip()
    category_id = (request.GET.get("category") or "").strip()

    qs = Instrument.objects.select_related("owner", "category").order_by("-created_at")
    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(serial_number__icontains=q)
            | Q(manufacturer__icontains=q)
            | Q(owner__organization_name__icontains=q)
        )
    if category_id:
        qs = qs.filter(category_id=category_id)

    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))
    categories = InstrumentCategory.objects.all()
    return render(
        request,
        "admin_portal/instruments.html",
        {
            "page_obj": page_obj,
            "q": q,
            "category_id": category_id,
            "categories": categories,
        },
    )


@role_required("ADMIN")
def admin_applications(request):
    q = (request.GET.get("q") or "").strip()
    status_filter = (request.GET.get("status") or "").strip()

    qs = Application.objects.select_related(
        "applicant", "instrument", "instrument__category", "assigned_inspector"
    ).order_by("-created_at")
    if q:
        qs = qs.filter(
            Q(application_number__icontains=q)
            | Q(instrument__name__icontains=q)
            | Q(instrument__serial_number__icontains=q)
            | Q(applicant__organization_name__icontains=q)
            | Q(applicant__username__icontains=q)
        )
    if status_filter:
        qs = qs.filter(status=status_filter)

    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "admin_portal/applications.html",
        {
            "page_obj": page_obj,
            "q": q,
            "status_filter": status_filter,
            "status_choices": Application.Status.choices,
        },
    )


@role_required("ADMIN")
def admin_application_detail(request, pk):
    application = get_object_or_404(
        Application.objects.select_related(
            "applicant", "instrument", "instrument__category", "assigned_inspector", "reviewed_by"
        ),
        pk=pk,
    )
    assign_form = AssignInspectorForm(
        initial={
            "inspector": application.assigned_inspector,
            "scheduled_date": application.scheduled_date or application.preferred_date,
            "scheduled_time": application.scheduled_time,
        }
    )
    inspection = getattr(application, "inspection", None)
    certificate = getattr(application, "certificate", None)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "assign":
            assign_form = AssignInspectorForm(request.POST)
            if assign_form.is_valid():
                inspector = assign_form.cleaned_data["inspector"]
                scheduled_date = assign_form.cleaned_data["scheduled_date"]
                scheduled_time = assign_form.cleaned_data["scheduled_time"]
                application.assigned_inspector = inspector
                application.scheduled_date = scheduled_date
                application.scheduled_time = scheduled_time
                application.status = Application.Status.SCHEDULED
                application.reviewed_by = request.user
                application.save()
                log_audit(
                    request,
                    request.user,
                    "ASSIGN_INSPECTOR",
                    "Application",
                    application.application_number,
                    f"Assigned {inspector.display_name} for {scheduled_date}.",
                )
                notify_user(
                    application.applicant,
                    f"Inspection Scheduled ({application.application_number})",
                    f"Inspector {inspector.display_name} is scheduled for {scheduled_date}.",
                    link=reverse("verification:applicant_application_detail", args=[application.pk]),
                    category=Notification.Category.INFO,
                )
                notify_user(
                    inspector,
                    f"New Inspection Assigned ({application.application_number})",
                    f"You have been assigned {application.instrument.name} scheduled on {scheduled_date}.",
                    link=reverse("verification:inspector_conduct", args=[application.pk]),
                    category=Notification.Category.ACTION,
                )
                messages.success(request, f"Assigned {inspector.display_name} and updated schedule.")
                return redirect("verification:admin_application_detail", pk=application.pk)

        elif action == "approve_issue":
            if certificate:
                messages.info(request, "A certificate has already been issued for this application.")
                return redirect("verification:admin_application_detail", pk=application.pk)
            settings_obj = PlatformSettings.get_solo()
            validity_months = (
                application.instrument.category.default_validity_months
                or settings_obj.default_validity_months
            )
            issue_dt = date.today()
            expiry_dt = add_months(issue_dt, validity_months)
            application.status = Application.Status.APPROVED
            application.reviewed_by = request.user
            application.save(update_fields=["status", "reviewed_by", "updated_at"])
            cert = Certificate.objects.create(
                application=application,
                instrument=application.instrument,
                issued_by=request.user,
                issue_date=issue_dt,
                expiry_date=expiry_dt,
                issuing_authority=settings_obj.authority_name,
            )
            log_audit(
                request,
                request.user,
                "ISSUE_CERTIFICATE",
                "Certificate",
                cert.certificate_number,
                f"Issued certificate {cert.certificate_number} for {application.instrument.serial_number}.",
            )
            notify_user(
                application.applicant,
                f"Certificate Issued ({cert.certificate_number})",
                f"Your instrument {application.instrument.name} has been verified and certified.",
                link=reverse("verification:applicant_certificates"),
                category=Notification.Category.SUCCESS,
            )
            messages.success(request, f"Application approved and certificate {cert.certificate_number} issued.")
            return redirect("verification:admin_application_detail", pk=application.pk)

        elif action == "reject":
            reason = (request.POST.get("rejection_reason") or "").strip()
            if not reason:
                messages.error(request, "Please provide a reason for rejecting this application.")
            else:
                application.status = Application.Status.REJECTED
                application.rejection_reason = reason
                application.reviewed_by = request.user
                application.save(update_fields=["status", "rejection_reason", "reviewed_by", "updated_at"])
                log_audit(
                    request,
                    request.user,
                    "REJECT_APPLICATION",
                    "Application",
                    application.application_number,
                    f"Rejected application: {reason}",
                )
                notify_user(
                    application.applicant,
                    f"Application Rejected ({application.application_number})",
                    f"Reason: {reason}",
                    link=reverse("verification:applicant_application_detail", args=[application.pk]),
                    category=Notification.Category.WARNING,
                )
                messages.warning(request, f"Application {application.application_number} has been rejected.")
                return redirect("verification:admin_application_detail", pk=application.pk)

    return render(
        request,
        "admin_portal/application_detail.html",
        {
            "application": application,
            "assign_form": assign_form,
            "inspection": inspection,
            "certificate": certificate,
        },
    )


@role_required("ADMIN")
def admin_inspections(request):
    q = (request.GET.get("q") or "").strip()
    result_filter = (request.GET.get("result") or "").strip()

    qs = Inspection.objects.select_related(
        "application", "application__instrument", "inspector"
    ).prefetch_related("measurements", "photos").order_by("-inspection_date")
    if q:
        qs = qs.filter(
            Q(application__application_number__icontains=q)
            | Q(application__instrument__name__icontains=q)
            | Q(inspector__first_name__icontains=q)
            | Q(inspector__last_name__icontains=q)
        )
    if result_filter:
        qs = qs.filter(overall_result=result_filter)

    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "admin_portal/inspections.html",
        {
            "page_obj": page_obj,
            "q": q,
            "result_filter": result_filter,
            "result_choices": Inspection.Result.choices,
        },
    )


@role_required("ADMIN")
def admin_certificates(request):
    q = (request.GET.get("q") or "").strip()
    status_filter = (request.GET.get("status") or "").strip()
    today = date.today()

    qs = Certificate.objects.select_related(
        "instrument", "instrument__category", "instrument__owner", "issued_by"
    ).order_by("-issue_date", "-id")
    if q:
        qs = qs.filter(
            Q(certificate_number__icontains=q)
            | Q(instrument__name__icontains=q)
            | Q(instrument__serial_number__icontains=q)
            | Q(instrument__owner__organization_name__icontains=q)
        )
    if status_filter == Certificate.Status.EXPIRED:
        qs = qs.filter(
            Q(status=Certificate.Status.EXPIRED)
            | Q(status=Certificate.Status.VALID, expiry_date__lt=today)
        )
    elif status_filter == Certificate.Status.VALID:
        qs = qs.filter(status=Certificate.Status.VALID, expiry_date__gte=today)
    elif status_filter == Certificate.Status.REVOKED:
        qs = qs.filter(status=Certificate.Status.REVOKED)

    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))
    revoke_form = CertificateRevokeForm()
    return render(
        request,
        "admin_portal/certificates.html",
        {
            "page_obj": page_obj,
            "q": q,
            "status_filter": status_filter,
            "status_choices": Certificate.Status.choices,
            "revoke_form": revoke_form,
        },
    )


@role_required("ADMIN")
@require_POST
def admin_revoke_certificate(request, pk):
    cert = get_object_or_404(Certificate, pk=pk)
    form = CertificateRevokeForm(request.POST)
    if form.is_valid():
        reason = form.cleaned_data["revocation_reason"].strip()
        cert.status = Certificate.Status.REVOKED
        cert.revoked_at = timezone.now()
        cert.revoked_by = request.user
        cert.revocation_reason = reason
        cert.save(update_fields=["status", "revoked_at", "revoked_by", "revocation_reason"])
        log_audit(
            request,
            request.user,
            "REVOKE_CERTIFICATE",
            "Certificate",
            cert.certificate_number,
            f"Revoked certificate {cert.certificate_number}: {reason}",
        )
        notify_user(
            cert.instrument.owner,
            f"Certificate Revoked ({cert.certificate_number})",
            f"Your certificate for {cert.instrument.name} was revoked. Reason: {reason}",
            link=reverse("verification:verify_detail", args=[cert.certificate_number]),
            category=Notification.Category.WARNING,
        )
        messages.warning(request, f"Certificate {cert.certificate_number} has been revoked.")
    else:
        messages.error(request, "Please provide a valid revocation reason.")
    return redirect("verification:admin_certificates")


@role_required("ADMIN")
def admin_reports(request):
    category_stats = InstrumentCategory.objects.annotate(
        instrument_total=Count("instruments", distinct=True),
        cert_total=Count("instruments__certificates", distinct=True),
    ).order_by("-instrument_total")

    result_stats = Inspection.objects.filter(status=Inspection.Status.COMPLETED).values("overall_result").annotate(
        total=Count("id")
    )
    inspector_stats = (
        User.objects.filter(role=User.Role.INSPECTOR)
        .annotate(completed=Count("inspections", filter=Q(inspections__status=Inspection.Status.COMPLETED)))
        .order_by("-completed")
    )

    return render(
        request,
        "admin_portal/reports.html",
        {
            "category_stats": category_stats,
            "result_stats": list(result_stats),
            "inspector_stats": inspector_stats,
            "category_chart": {
                "labels": [c.name for c in category_stats],
                "instruments": [c.instrument_total for c in category_stats],
                "certificates": [c.cert_total for c in category_stats],
            },
        },
    )


@role_required("ADMIN")
def admin_reports_export(request):
    """Export all verification certificates as CSV."""
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="metraverify_certificates_report.csv"'
    writer = csv.writer(response)
    writer.writerow(
        ["Certificate Number", "Status", "Instrument", "Serial Number", "Category", "Owner", "Issue Date", "Expiry Date"]
    )
    for cert in Certificate.objects.select_related("instrument", "instrument__category", "instrument__owner"):
        writer.writerow(
            [
                cert.certificate_number,
                cert.effective_status,
                cert.instrument.name,
                cert.instrument.serial_number,
                cert.instrument.category.name,
                cert.instrument.owner.organization_name or cert.instrument.owner.display_name,
                cert.issue_date.isoformat(),
                cert.expiry_date.isoformat(),
            ]
        )
    log_audit(request, request.user, "EXPORT_REPORT", "Certificate", "CSV", "Exported certificates CSV report.")
    return response


@role_required("ADMIN")
def admin_audit_logs(request):
    q = (request.GET.get("q") or "").strip()
    action_filter = (request.GET.get("action") or "").strip()

    qs = AuditLog.objects.select_related("actor").order_by("-created_at")
    if q:
        qs = qs.filter(
            Q(actor_label__icontains=q)
            | Q(target_id__icontains=q)
            | Q(details__icontains=q)
            | Q(target_type__icontains=q)
        )
    if action_filter:
        qs = qs.filter(action=action_filter)

    actions = AuditLog.objects.values_list("action", flat=True).distinct().order_by("action")
    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(
        request,
        "admin_portal/audit_logs.html",
        {"page_obj": page_obj, "q": q, "action_filter": action_filter, "actions": actions},
    )


@role_required("ADMIN")
def admin_settings(request):
    settings_obj = PlatformSettings.get_solo()
    form = PlatformSettingsForm(request.POST or None, instance=settings_obj)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            log_audit(
                request,
                request.user,
                "UPDATE_SETTINGS",
                "PlatformSettings",
                settings_obj.pk,
                "Updated MetraVerify authority configuration.",
            )
            messages.success(request, "Platform settings saved successfully.")
            return redirect("verification:admin_settings")
        messages.error(request, "Please fix the highlighted configuration errors.")

    return render(request, "admin_portal/settings.html", {"form": form, "settings_obj": settings_obj})
