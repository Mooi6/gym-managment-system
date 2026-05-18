"""Main URL configuration for OTA Power Gym."""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path('admin/', admin.site.urls),
    path('i18n/', include('django.conf.urls.i18n')),
    path('', include('gym.urls')),
]

if getattr(settings, 'RUNNING_DEV_SERVER', False):
    urlpatterns += [
        re_path(
            r'^static/(?P<path>.*)$',
            serve,
            {'document_root': settings.BASE_DIR / 'static'},
        )
    ]
