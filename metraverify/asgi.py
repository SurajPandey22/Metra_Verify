"""ASGI config for MetraVerify."""
import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "metraverify.settings")
application = get_asgi_application()
