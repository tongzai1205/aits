"""Web/UI 测试模块路由"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'', views.WebTestSuiteViewSet, basename='web-test-suite')

urlpatterns = [
    path('', include(router.urls)),
    path('cases/', views.WebTestCaseViewSet.as_view({
        'get': 'list',
        'post': 'create',
    }), name='web-test-case-list'),
    path('cases/<int:pk>/', views.WebTestCaseViewSet.as_view({
        'get': 'retrieve',
        'put': 'update',
        'patch': 'partial_update',
        'delete': 'destroy',
    }), name='web-test-case-detail'),
    path('runs/', views.WebTestRunViewSet.as_view({
        'get': 'list',
    }), name='web-test-run-list'),
    path('runs/<int:pk>/', views.WebTestRunViewSet.as_view({
        'get': 'retrieve',
    }), name='web-test-run-detail'),
]
