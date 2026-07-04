from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import ProjectViewSet, EnvironmentViewSet, ProjectMemberViewSet

router = DefaultRouter()
router.register('', ProjectViewSet, basename='projects')

urlpatterns = [
    path(
        '<int:project_pk>/environments/',
        EnvironmentViewSet.as_view({'get': 'list', 'post': 'create'}),
        name='project-environments-list',
    ),
    path(
        '<int:project_pk>/environments/<int:pk>/',
        EnvironmentViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}),
        name='project-environments-detail',
    ),
    path(
        '<int:project_pk>/members/',
        ProjectMemberViewSet.as_view({'get': 'list', 'post': 'create'}),
        name='project-members-list',
    ),
    path(
        '<int:project_pk>/members/<int:pk>/',
        ProjectMemberViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}),
        name='project-members-detail',
    ),
    path('', include(router.urls)),
]
