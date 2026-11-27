"""URL routing for MetraVerify public and portal views."""

from django.urls import path

from . import views

app_name = "verification"

urlpatterns = [
    # Public routes
    path("", views.landing_view, name="landing"),
    path("verify/", views.verify_certificate_view, name="verify"),
    path("verify/<str:cert_number>/", views.verify_certificate_view, name="verify_detail"),
    path("api/verify/", views.verify_certificate_api, name="verify_api"),
    path("dashboard/", views.dashboard_redirect, name="dashboard_redirect"),
    path("certificates/<str:cert_number>/print/", views.certificate_print_view, name="certificate_print"),
    path("notifications/<int:pk>/read/", views.mark_notification_read, name="mark_notification_read"),

    # Admin Portal
    path("dashboard/admin/", views.admin_dashboard, name="admin_dashboard"),
    path("dashboard/admin/applicants/", views.admin_applicants, name="admin_applicants"),
    path("dashboard/admin/users/<int:user_id>/toggle/", views.admin_toggle_user_active, name="admin_toggle_user"),
    path("dashboard/admin/inspectors/", views.admin_inspectors, name="admin_inspectors"),
    path("dashboard/admin/instruments/", views.admin_instruments, name="admin_instruments"),
    path("dashboard/admin/applications/", views.admin_applications, name="admin_applications"),
    path("dashboard/admin/applications/<int:pk>/", views.admin_application_detail, name="admin_application_detail"),
    path("dashboard/admin/inspections/", views.admin_inspections, name="admin_inspections"),
    path("dashboard/admin/certificates/", views.admin_certificates, name="admin_certificates"),
    path("dashboard/admin/certificates/<int:pk>/revoke/", views.admin_revoke_certificate, name="admin_revoke_certificate"),
    path("dashboard/admin/reports/", views.admin_reports, name="admin_reports"),
    path("dashboard/admin/reports/export/", views.admin_reports_export, name="admin_reports_export"),
    path("dashboard/admin/audit-logs/", views.admin_audit_logs, name="admin_audit_logs"),
    path("dashboard/admin/settings/", views.admin_settings, name="admin_settings"),

    # Applicant Portal
    path("dashboard/applicant/", views.applicant_dashboard, name="applicant_dashboard"),
    path("dashboard/applicant/instruments/", views.applicant_instruments, name="applicant_instruments"),
    path("dashboard/applicant/instruments/register/", views.applicant_instrument_register, name="applicant_instrument_register"),
    path("dashboard/applicant/instruments/<int:pk>/edit/", views.applicant_instrument_edit, name="applicant_instrument_edit"),
    path("dashboard/applicant/instruments/<int:pk>/delete/", views.applicant_instrument_delete, name="applicant_instrument_delete"),
    path("dashboard/applicant/applications/new/", views.applicant_application_create, name="applicant_application_create"),
    path("dashboard/applicant/applications/", views.applicant_applications, name="applicant_applications"),
    path("dashboard/applicant/applications/<int:pk>/", views.applicant_application_detail, name="applicant_application_detail"),
    path("dashboard/applicant/schedule/", views.applicant_schedule, name="applicant_schedule"),
    path("dashboard/applicant/certificates/", views.applicant_certificates, name="applicant_certificates"),
    path("dashboard/applicant/notifications/", views.applicant_notifications, name="applicant_notifications"),
    path("dashboard/applicant/profile/", views.applicant_profile, name="applicant_profile"),

    # Inspector Portal
    path("dashboard/inspector/", views.inspector_dashboard, name="inspector_dashboard"),
    path("dashboard/inspector/assigned/", views.inspector_assigned, name="inspector_assigned"),
    path("dashboard/inspector/upcoming/", views.inspector_upcoming, name="inspector_upcoming"),
    path("dashboard/inspector/reports/", views.inspector_reports, name="inspector_reports"),
    path("dashboard/inspector/inspect/<int:app_id>/", views.inspector_conduct_inspection, name="inspector_conduct"),
    path("dashboard/inspector/completed/", views.inspector_completed, name="inspector_completed"),
    path("dashboard/inspector/profile/", views.inspector_profile, name="inspector_profile"),
]
