from django.apps import AppConfig


class HttpTestsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.http_tests'
    verbose_name = 'HTTP接口测试'
