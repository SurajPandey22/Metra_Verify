"""Public and shared views for MetraVerify."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from accounts.models import User

from ..models import Certificate, Instrument, InstrumentCategory, Notification
from ..qr_svg import render_qr_svg


def landing_view(request):
    """Public landing page with live DB counts and instrument categories."""
    categories = InstrumentCategory.objects.annotate(instrument_count=Count("instruments")).order_by("name")
    stats = {
        "certificates_issued": Certificate.objects.count(),
        "instruments_registered": Instrument.objects.filter(is_active=True).count(),
        "certified_inspectors": User.objects.filter(role=User.Role.INSPECTOR, is_active=True).count(),
    }
    sample_cert = Certificate.objects.filter(status=Certificate.Status.VALID).first()
    sample_code = sample_cert.certificate_number if sample_cert else "MV-2026-000001"
    verify_path = reverse("verification:verify_detail", args=[sample_code])
    demo_qr_svg = render_qr_svg(request.build_absolute_uri(verify_path), size_px=132)
    return render(
        request,
        "public/landing.html",
        {
            "categories": categories,
            "stats": stats,
            "sample_code": sample_code,
            "demo_qr_svg": demo_qr_svg,
        },
    )


def verify_certificate_view(request, cert_number=None):
    """Public certificate verification lookup page."""
    query = (cert_number or request.GET.get("q") or "").strip()
    certificate = None
    effective_status = None
    qr_svg = None
    searched = bool(query)

    if query:
        certificate = (
            Certificate.objects.select_related(
                "instrument",
                "instrument__category",
                "instrument__owner",
                "application",
                "issued_by",
            )
            .filter(certificate_number__iexact=query)
            .first()
        )
        if certificate:
            effective_status = certificate.effective_status
            verify_url = request.build_absolute_uri(
                reverse("verification:verify_detail", args=[certificate.certificate_number])
            )
            qr_svg = render_qr_svg(verify_url, size_px=144)
        else:
            effective_status = "NOT_FOUND"

    return render(
        request,
        "public/verify_certificate.html",
        {
            "query": query,
            "searched": searched,
            "certificate": certificate,
            "effective_status": effective_status,
            "qr_svg": qr_svg,
        },
    )


def verify_certificate_api(request):
    """JSON API for certificate lookup and QR verification."""
    query = (request.GET.get("q") or "").strip()
    if not query:
        return JsonResponse({"status": "NOT_FOUND", "message": "Certificate number is required."}, status=400)

    cert = (
        Certificate.objects.select_related("instrument", "instrument__category", "instrument__owner")
        .filter(certificate_number__iexact=query)
        .first()
    )
    if not cert:
        return JsonResponse(
            {"status": "NOT_FOUND", "certificate_number": query, "message": "No matching certificate found."},
            status=404,
        )

    return JsonResponse(
        {
            "status": cert.effective_status,
            "certificate_number": cert.certificate_number,
            "issue_date": cert.issue_date.isoformat(),
            "expiry_date": cert.expiry_date.isoformat(),
            "issuing_authority": cert.issuing_authority,
            "verification_hash": cert.verification_hash,
            "instrument": {
                "name": cert.instrument.name,
                "serial_number": cert.instrument.serial_number,
                "category": cert.instrument.category.name,
                "manufacturer": cert.instrument.manufacturer,
                "model_number": cert.instrument.model_number,
                "capacity_range": cert.instrument.capacity_range,
                "accuracy_class": cert.instrument.accuracy_class,
                "owner": cert.instrument.owner.organization_name or cert.instrument.owner.display_name,
            },
            "detail_url": reverse("verification:verify_detail", args=[cert.certificate_number]),
        }
    )


@login_required
def dashboard_redirect(request):
    """Redirect authenticated user to their role-specific dashboard."""
    user = request.user
    if user.is_admin_role:
        return redirect("verification:admin_dashboard")
    if user.is_inspector_role:
        return redirect("verification:inspector_dashboard")
    return redirect("verification:applicant_dashboard")


@login_required
def certificate_print_view(request, cert_number):
    """Printable official certificate view accessible to owner, assigned inspector, or admin."""
    certificate = get_object_or_404(
        Certificate.objects.select_related(
            "instrument",
            "instrument__category",
            "instrument__owner",
            "application",
            "issued_by",
        ),
        certificate_number__iexact=cert_number,
    )
    user = request.user
    allowed = (
        user.is_admin_role
        or certificate.instrument.owner_id == user.id
        or certificate.application.assigned_inspector_id == user.id
    )
    if not allowed:
        messages.error(request, "You do not have permission to view that certificate.")
        return redirect("verification:dashboard_redirect")

    verify_url = request.build_absolute_uri(
        reverse("verification:verify_detail", args=[certificate.certificate_number])
    )
    qr_svg = render_qr_svg(verify_url, size_px=136)
    return render(
        request,
        "shared/certificate_print.html",
        {
            "certificate": certificate,
            "effective_status": certificate.effective_status,
            "qr_svg": qr_svg,
            "verify_url": verify_url,
        },
    )


@login_required
def mark_notification_read(request, pk):
    """Mark a single notification read and redirect to its link."""
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    if notification.link:
        return redirect(notification.link)
    return redirect("verification:dashboard_redirect")
