from django.urls import path, include
from rest_framework.routers import DefaultRouter

from . import views

# 项目级路由: /api/v1/projects/{project_pk}/http/...

# ── 集合级路由 (嵌套在 collection 下) ──
collection_router = DefaultRouter()
collection_router.register('folders', views.HttpFolderViewSet, basename='http-folder')
collection_router.register('requests', views.HttpRequestViewSet, basename='http-request')
collection_router.register('suites', views.HttpTestSuiteViewSet, basename='http-suite')

# ── 项目级路由 ──
project_router = DefaultRouter()
project_router.register('collections', views.HttpCollectionViewSet, basename='http-collection')
project_router.register('environments', views.HttpEnvironmentViewSet, basename='http-environment')
project_router.register('test-runs', views.HttpTestRunViewSet, basename='http-test-run')
project_router.register('history', views.HttpRequestHistoryViewSet, basename='http-history')
project_router.register('reports', views.HttpTestReportViewSet, basename='http-report')
project_router.register('execute', views.HttpExecuteViewSet, basename='http-execute')

urlpatterns = [
    # 项目级路由
    path('', include(project_router.urls)),
    # 集合级嵌套路由
    path('collections/<int:collection_pk>/', include(collection_router.urls)),
]
