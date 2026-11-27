from django import template
from django.urls import reverse

register = template.Library()


@register.simple_tag(takes_context=True)
def url_replace(context, **kwargs):
    """Preserve current GET query parameters while updating specific keys (e.g. page)."""
    query = context["request"].GET.copy()
    for key, val in kwargs.items():
        query[key] = val
    return query.urlencode()


@register.simple_tag(takes_context=True)
def get_sidebar_items(context, portal: str):
    """Return role-specific sidebar navigation items with active route highlighting."""
    request = context["request"]
    current = request.resolver_match.url_name if request.resolver_match else ""
    unread_count = context.get("unread_notifications_count", 0)

    if portal == "admin":
        items = [
            ("Dashboard", "layout-dashboard", "verification:admin_dashboard", {"admin_dashboard"}),
            ("Applicants", "users", "verification:admin_applicants", {"admin_applicants"}),
            ("Inspectors", "user-check", "verification:admin_inspectors", {"admin_inspectors"}),
            ("Instruments", "scale", "verification:admin_instruments", {"admin_instruments"}),
            (
                "Applications",
                "file-text",
                "verification:admin_applications",
                {"admin_applications", "admin_application_detail"},
            ),
            ("Inspections", "clipboard-check", "verification:admin_inspections", {"admin_inspections"}),
            ("Certificates", "award", "verification:admin_certificates", {"admin_certificates"}),
            ("Reports", "bar-chart-3", "verification:admin_reports", {"admin_reports"}),
            ("Audit Logs", "history", "verification:admin_audit_logs", {"admin_audit_logs"}),
            ("Settings", "settings", "verification:admin_settings", {"admin_settings"}),
        ]
    elif portal == "applicant":
        items = [
            ("Overview", "layout-dashboard", "verification:applicant_dashboard", {"applicant_dashboard"}),
            (
                "My Instruments",
                "scale",
                "verification:applicant_instruments",
                {"applicant_instruments", "applicant_instrument_edit"},
            ),
            (
                "Register Instrument",
                "plus-circle",
                "verification:applicant_instrument_register",
                {"applicant_instrument_register"},
            ),
            (
                "New Application",
                "file-plus-2",
                "verification:applicant_application_create",
                {"applicant_application_create"},
            ),
            (
                "My Applications",
                "files",
                "verification:applicant_applications",
                {"applicant_applications", "applicant_application_detail"},
            ),
            ("Inspection Schedule", "calendar-clock", "verification:applicant_schedule", {"applicant_schedule"}),
            ("My Certificates", "award", "verification:applicant_certificates", {"applicant_certificates"}),
            (
                "Notifications",
                "bell",
                "verification:applicant_notifications",
                {"applicant_notifications"},
                unread_count if unread_count > 0 else None,
            ),
            ("Profile", "user-cog", "verification:applicant_profile", {"applicant_profile"}),
        ]
    else:  # inspector
        items = [
            ("Overview", "layout-dashboard", "verification:inspector_dashboard", {"inspector_dashboard"}),
            (
                "Assigned Applications",
                "briefcase",
                "verification:inspector_assigned",
                {"inspector_assigned", "inspector_conduct"},
            ),
            ("Upcoming Inspections", "calendar-days", "verification:inspector_upcoming", {"inspector_upcoming"}),
            ("Inspection Reports", "clipboard-edit", "verification:inspector_reports", {"inspector_reports"}),
            ("Completed Inspections", "check-square", "verification:inspector_completed", {"inspector_completed"}),
            ("Profile", "user-cog", "verification:inspector_profile", {"inspector_profile"}),
        ]

    resolved = []
    for entry in items:
        label, icon, url_name, active_names = entry[:4]
        badge = entry[4] if len(entry) > 4 else None
        resolved.append(
            {
                "label": label,
                "icon": icon,
                "url": reverse(url_name),
                "active": current in active_names,
                "badge": badge,
            }
        )
    return resolved


@register.simple_tag(takes_context=True)
def get_page_heading(context):
    """Return a clean human-readable page title for the portal top navbar."""
    request = context["request"]
    current = request.resolver_match.url_name if request.resolver_match else ""
    titles = {
        "admin_dashboard": "Admin Dashboard",
        "admin_applicants": "Applicants Registry",
        "admin_inspectors": "Certified Inspectors",
        "admin_instruments": "Instrument Registry",
        "admin_applications": "Verification Applications",
        "admin_application_detail": "Application Review",
        "admin_inspections": "Field Inspection Reports",
        "admin_certificates": "Issued Certificates",
        "admin_reports": "Reports & Analytics",
        "admin_audit_logs": "System Audit Logs",
        "admin_settings": "Platform Settings",
        "applicant_dashboard": "Applicant Overview",
        "applicant_instruments": "My Instruments",
        "applicant_instrument_register": "Register Instrument",
        "applicant_instrument_edit": "Edit Instrument",
        "applicant_application_create": "New Verification Application",
        "applicant_applications": "My Applications",
        "applicant_application_detail": "Application Details",
        "applicant_schedule": "Inspection Schedule",
        "applicant_certificates": "My Certificates",
        "applicant_notifications": "Notifications",
        "applicant_profile": "Profile Settings",
        "inspector_dashboard": "Inspector Overview",
        "inspector_assigned": "Assigned Applications",
        "inspector_upcoming": "Upcoming Inspections",
        "inspector_reports": "Inspection Reports",
        "inspector_conduct": "Conduct Field Inspection",
        "inspector_completed": "Completed Inspections",
        "inspector_profile": "Inspector Profile",
    }
    return titles.get(current, "MetraVerify Portal")
