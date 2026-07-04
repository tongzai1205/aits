import django_filters
from .models import TestCase


class TestCaseFilter(django_filters.FilterSet):
    project = django_filters.NumberFilter(field_name='project_id')
    case_type = django_filters.CharFilter(field_name='case_type')
    priority = django_filters.CharFilter(field_name='priority')
    status = django_filters.CharFilter(field_name='status')
    module = django_filters.CharFilter(field_name='module', lookup_expr='icontains')
    title = django_filters.CharFilter(field_name='title', lookup_expr='icontains')
    tags = django_filters.CharFilter(method='filter_tags')
    source = django_filters.CharFilter(field_name='source')

    class Meta:
        model = TestCase
        fields = ['project', 'case_type', 'priority', 'status', 'module', 'source']

    def filter_tags(self, queryset, name, value):
        """Filter by tag (JSON field contains)"""
        if value:
            return queryset.filter(tags__contains=[value])
        return queryset
