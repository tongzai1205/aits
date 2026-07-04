from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/auth/', include('apps.users.urls')),
    path('api/v1/users/', include('apps.users.urls_user')),
    path('api/v1/projects/<int:project_pk>/tasks/', include('apps.scheduled_tasks.urls')),
    path('api/v1/projects/<int:project_pk>/http/', include('apps.http_tests.urls')),
    path('api/v1/projects/', include('apps.projects.urls')),
    path('api/v1/ai/', include('apps.ai_core.urls')),
    path('api/v1/test-cases/', include('apps.test_cases.urls')),
    path('api/v1/api-tests/', include('apps.api_tests.urls')),
    path('api/v1/web-tests/', include('apps.web_tests.urls')),
    path('api/v1/dashboard/', include('apps.dashboard.urls')),
    path('api/v1/ci/', include('apps.scheduled_tasks.ci_urls')),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
