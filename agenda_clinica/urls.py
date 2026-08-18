from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect
from django.conf import settings
from django.conf.urls.static import static
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/registro/', views.registro_view, name='registro'),
    path('accounts/', include('django.contrib.auth.urls')),
    path('app/', include('core.urls')),
    path('api/', include('core.api_urls')),
    path('', lambda request: redirect('app/', permanent=False)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
