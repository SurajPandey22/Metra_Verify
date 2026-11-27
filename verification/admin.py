from django.contrib import admin

from .models import (
    Application,
    AuditLog,
    Certificate,
    Inspection,
    InspectionMeasurement,
    InspectionPhoto,
    Instrument,
    InstrumentCategory,
    Notification,
    PlatformSettings,
)

admin.site.register(InstrumentCategory)
admin.site.register(Instrument)
admin.site.register(Application)
admin.site.register(Inspection)
admin.site.register(InspectionMeasurement)
admin.site.register(InspectionPhoto)
admin.site.register(Certificate)
admin.site.register(Notification)
admin.site.register(AuditLog)
admin.site.register(PlatformSettings)
