"""API 测试模块路由"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'', views.APITestSuiteViewSet, basename='api-test-suite')

urlpatterns = [
    path('', include(router.urls)),
    path('cases/', views.APITestCaseViewSet.as_view({
        'get': 'list',
        'post': 'create',
    }), name='api-test-case-list'),
    path('cases/<int:pk>/', views.APITestCaseViewSet.as_view({
        'get': 'retrieve',
        'put': 'update',
        'patch': 'partial_update',
        'delete': 'destroy',
    }), name='api-test-case-detail'),
    path('runs/', views.APITestRunViewSet.as_view({
        'get': 'list',
    }), name='api-test-run-list'),
    path('runs/<int:pk>/', views.APITestRunViewSet.as_view({
        'get': 'retrieve',
    }), name='api-test-run-detail'),
]
