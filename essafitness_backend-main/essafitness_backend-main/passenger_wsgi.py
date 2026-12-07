"""WSGI entry point for Plesk's Python (Passenger) deployment.

Upload the backend_build.zip contents into the domain's document root and
point the Python app at this file.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
