from rest_framework import viewsets, status, permissions
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from .models import Project, Environment, ProjectMember
from .serializers import (
    ProjectSerializer, ProjectListSerializer,
    EnvironmentSerializer, ProjectMemberSerializer,
)
from .filters import ProjectFilter, EnvironmentFilter
from common.permissions import IsProjectMember, IsProjectAdmin


class ProjectViewSet(viewsets.ModelViewSet):
    """CRUD for projects with filtering. Auto-adds creator as owner member."""

    queryset = Project.objects.all().order_by('-created_at')
    filterset_class = ProjectFilter
    filter_backends = [DjangoFilterBackend]
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == 'list':
            return ProjectListSerializer
        return ProjectSerializer

    def perform_create(self, serializer):
        project = serializer.save(owner=self.request.user)
        ProjectMember.objects.create(
            project=project,
            user=self.request.user,
            role='owner',
        )


class EnvironmentViewSet(viewsets.ModelViewSet):
    """Nested under project: CRUD for environments."""

    serializer_class = EnvironmentSerializer
    filterset_class = EnvironmentFilter
    filter_backends = [DjangoFilterBackend]
    permission_classes = [permissions.IsAuthenticated, IsProjectMember]

    def get_queryset(self):
        project_id = self.kwargs.get('project_pk')
        if project_id:
            return Environment.objects.filter(project_id=project_id)
        return Environment.objects.all()

    def perform_create(self, serializer):
        project_id = self.kwargs.get('project_pk')
        serializer.save(project_id=project_id)


class ProjectMemberViewSet(viewsets.ModelViewSet):
    """Manage project members."""

    serializer_class = ProjectMemberSerializer
    permission_classes = [permissions.IsAuthenticated, IsProjectMember]

    def get_queryset(self):
        project_id = self.kwargs.get('project_pk')
        if project_id:
            return ProjectMember.objects.filter(project_id=project_id)
        return ProjectMember.objects.all()

    def perform_create(self, serializer):
        project_id = self.kwargs.get('project_pk')
        serializer.save(project_id=project_id)

    def destroy(self, request, *args, **kwargs):
        member = self.get_object()
        if member.role == 'owner':
            return Response(
                {'message': '不能移除项目所有者'},
                status=status.HTTP_400_BAD_REQUEST
            )
        # Check that the requesting user is an admin/owner of the project
        project = member.project
        requester_member = ProjectMember.objects.filter(
            project=project, user=request.user
        ).first()
        if not requester_member or requester_member.role not in ('owner', 'admin'):
            return Response(
                {'message': '只有项目管理员才能移除成员'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)
