"""Django settings for OTA Power Gym Management System."""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv(
    'DJANGO_SECRET_KEY',
    '7!W6GcTg8QhJ4gkY1R2nM0vP5xL9aC3sF8uD2eH6tK1bN4rQ7yZ5mV0pS3jL8cX',
)
DEBUG = os.getenv('DJANGO_DEBUG', '0').lower() in ('1', 'true', 'yes', 'on')
RUNNING_TESTS = 'test' in sys.argv
RUNNING_DEV_SERVER = 'runserver' in sys.argv
SECURE_MODE = not DEBUG and not RUNNING_TESTS and not RUNNING_DEV_SERVER
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv('DJANGO_ALLOWED_HOSTS', '127.0.0.1,localhost').split(',')
    if host.strip()
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'gym',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'ota_power_gym.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
            'builtins': [
                'gym.templatetags.i18n_helpers',
            ],
        },
    },
]

WSGI_APPLICATION = 'ota_power_gym.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'database' / 'gym.db',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en'
LANGUAGES = [
    ('en', 'English'),
    ('ar', 'Arabic'),
]
TIME_ZONE = 'Africa/Cairo'
USE_I18N = True
USE_TZ = True

LOCALE_PATHS = [
    BASE_DIR / 'locale',
]

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

AUTH_USER_MODEL = 'gym.User'
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'login'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

BACKUP_DIR = BASE_DIR / 'backups'
EXPIRING_SOON_DAYS = 3

# Security defaults for production mode (DJANGO_DEBUG=0).
# Note: Localhost never uses SSL redirect (no certificates), only remote deployments with nginx/reverse proxy
IS_LOCALHOST = all(host in ('127.0.0.1', 'localhost') for host in ALLOWED_HOSTS)
SECURE_SSL_REDIRECT = SECURE_MODE and not IS_LOCALHOST
SESSION_COOKIE_SECURE = SECURE_MODE and not IS_LOCALHOST
CSRF_COOKIE_SECURE = SECURE_MODE and not IS_LOCALHOST
SECURE_HSTS_SECONDS = 31536000 if (SECURE_MODE and not IS_LOCALHOST) else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = SECURE_MODE and not IS_LOCALHOST
SECURE_HSTS_PRELOAD = SECURE_MODE and not IS_LOCALHOST
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
