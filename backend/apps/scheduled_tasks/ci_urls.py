from django.urls import path
from . import views

urlpatterns = [
    path('run/', views.ci_trigger_run, name='ci-trigger-run'),
    path('run/<int:run_id>/results/', views.ci_get_results, name='ci-get-results'),
    path('run/<int:run_id>/junit.xml', views.ci_download_junit, name='ci-download-junit'),
    path('run/<int:run_id>/allure/', views.ci_generate_allure, name='ci-generate-allure'),
]
