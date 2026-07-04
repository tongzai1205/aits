import django_filters
from .models import Project, Environment


class ProjectFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(lookup_expr='icontains')
    status = django_filters.ChoiceFilter(choices=Project.STATUS_CHOICES)
    owner = django_filters.NumberFilter(field_name='owner__id')

    class Meta:
        model = Project
        fields = ['name', 'status', 'owner']


class EnvironmentFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(lookup_expr='icontains')
    project = django_filters.NumberFilter(field_name='project__id')

    class Meta:
        model = Environment
        fields = ['name', 'project']
