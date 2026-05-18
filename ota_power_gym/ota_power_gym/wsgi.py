"""WSGI config for OTA Power Gym."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ota_power_gym.settings')

application = get_wsgi_application()
