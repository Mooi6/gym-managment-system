"""ASGI config for OTA Power Gym."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ota_power_gym.settings')

application = get_asgi_application()
