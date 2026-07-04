from django.apps import AppConfig


class APITestsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.api_tests'
    verbose_name = 'API测试'
