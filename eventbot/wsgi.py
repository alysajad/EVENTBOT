"""
WSGI config for eventbot project.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'eventbot.settings')

application = get_wsgi_application()