from rest_framework import permissions


class IsProjectMember(permissions.BasePermission):
    """Check if user is a member of the related project."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        project_id = view.kwargs.get('project_pk')
        if not project_id:
            return True
        from apps.projects.models import ProjectMember
        return ProjectMember.objects.filter(
            project_id=project_id, user=request.user
        ).exists()

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        project = getattr(obj, 'project', None)
        if not project:
            return True
        from apps.projects.models import ProjectMember
        return ProjectMember.objects.filter(
            project=project, user=request.user
        ).exists()


class IsProjectAdmin(permissions.BasePermission):
    """Check if user is admin/owner of the project."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        project_id = view.kwargs.get('project_pk')
        if not project_id:
            return True
        from apps.projects.models import ProjectMember
        return ProjectMember.objects.filter(
            project_id=project_id,
            user=request.user,
            role__in=['owner', 'admin'],
        ).exists()

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        project = getattr(obj, 'project', None)
        if not project:
            return True
        from apps.projects.models import ProjectMember
        return ProjectMember.objects.filter(
            project=project,
            user=request.user,
            role__in=['owner', 'admin'],
        ).exists()
