from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta

from apps.projects.models import Project
from apps.ai_core.models import AIModelConfig, AITaskLog
from apps.ai_core.services.providers import get_provider
from apps.test_cases.models import TestCase
from apps.http_tests.models import (
    HttpCollection, HttpRequest, HttpTestRun, HttpRequestHistory,
)


class DashboardStatsView(APIView):
    """Dashboard statistics and system info."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # --- Stats (用户维度) ---
        project_count = Project.objects.filter(owner=user).count()
        test_case_count = TestCase.objects.filter(created_by=user).count()
        ai_config_count = AIModelConfig.objects.filter(is_active=True).count()
        ai_task_count = AITaskLog.objects.count()

        # HTTP 测试模块统计
        http_collection_count = HttpCollection.objects.filter(
            project__owner=user,
        ).count()
        http_request_count = HttpRequest.objects.filter(
            collection__project__owner=user,
        ).count()
        http_test_run_count = HttpTestRun.objects.filter(
            executed_by=user,
        ).count()

        # 测试执行总数 = HTTP 测试执行 + 请求历史记录数
        test_run_count = http_test_run_count + HttpRequestHistory.objects.filter(
            executed_by=user,
        ).count()

        # --- System Info ---
        active_models = AIModelConfig.objects.filter(is_active=True).values_list(
            'name', 'provider', 'model_name',
        )
        ai_model_display = '未配置'
        if active_models:
            names = [f"{name}" for name, _, _ in active_models]
            ai_model_display = ' / '.join(names)

        # Check service health
        services_ok = True
        try:
            from django.db import connection
            connection.ensure_connection()
        except Exception:
            services_ok = False

        # --- Recent Activities ---
        activities = []

        # Recent AI task logs
        recent_logs = AITaskLog.objects.select_related('model_config').order_by('-created_at')[:10]
        for log in recent_logs:
            type_label = log.get_task_type_display()
            status_label = log.get_status_display()
            status_type_map = {
                'completed': 'success',
                'failed': 'danger',
                'running': 'primary',
                'pending': 'info',
            }
            activities.append({
                'id': f'ai_{log.id}',
                'content': f'AI{type_label} - {status_label}' + (f' ({log.model_config.name})' if log.model_config else ''),
                'time': self._format_relative_time(log.created_at),
                'type': status_type_map.get(log.status, 'info'),
                'created_at': log.created_at.isoformat(),
            })

        # Recent projects
        recent_projects = Project.objects.filter(owner=user).order_by('-created_at')[:5]
        for proj in recent_projects:
            activities.append({
                'id': f'proj_{proj.id}',
                'content': f'创建项目「{proj.name}」',
                'time': self._format_relative_time(proj.created_at),
                'type': 'primary',
                'created_at': proj.created_at.isoformat(),
            })

        # Recent test cases (当前用户)
        recent_cases = TestCase.objects.filter(created_by=user).select_related('created_by').order_by('-created_at')[:5]
        for case in recent_cases:
            source_label = dict(TestCase._meta.get_field('source').choices).get(case.source, case.source)
            activities.append({
                'id': f'case_{case.id}',
                'content': f'{source_label}测试用例「{case.title}」',
                'time': self._format_relative_time(case.created_at),
                'type': 'success',
                'created_at': case.created_at.isoformat(),
            })

        # Recent HTTP test runs (当前用户)
        recent_runs = HttpTestRun.objects.filter(
            executed_by=user,
        ).select_related('suite__collection').order_by('-started_at')[:5]
        for run in recent_runs:
            status_label = run.get_status_display()
            status_type_map = {
                'passed': 'success',
                'failed': 'danger',
                'error': 'danger',
                'running': 'primary',
                'pending': 'info',
            }
            activities.append({
                'id': f'httprun_{run.id}',
                'content': f'执行测试套件「{run.suite.name}」- {status_label} ({run.passed_count}/{run.total_count}通过)',
                'time': self._format_relative_time(run.started_at or run.created_at if hasattr(run, 'created_at') else run.started_at),
                'type': status_type_map.get(run.status, 'info'),
                'created_at': (run.started_at or timezone.now()).isoformat(),
            })

        # Recent HTTP request history (当前用户)
        recent_history = HttpRequestHistory.objects.filter(
            executed_by=user,
        ).select_related('collection').order_by('-executed_at')[:5]
        for hist in recent_history:
            activities.append({
                'id': f'httphist_{hist.id}',
                'content': f'{hist.method} {hist.collection.name} - {hist.response_status_code or "无响应"}',
                'time': self._format_relative_time(hist.executed_at),
                'type': 'info',
                'created_at': hist.executed_at.isoformat(),
            })

        # Sort by created_at descending
        activities.sort(key=lambda x: x['created_at'], reverse=True)
        activities = activities[:10]  # Keep top 10

        return Response({
            'stats': {
                'projects': project_count,
                'testCases': test_case_count,
                'testRuns': test_run_count,
                'aiTasks': ai_task_count,
                'aiConfigs': ai_config_count,
                'httpCollections': http_collection_count,
                'httpRequests': http_request_count,
                'httpTestRuns': http_test_run_count,
            },
            'system_info': {
                'version': '0.1.0',
                'ai_models': ai_model_display,
                'status': '正常' if services_ok else '异常',
                'updated_at': timezone.now().isoformat(),
            },
            'recent_activities': activities,
        })

    def _format_relative_time(self, dt):
        """Format datetime as relative time string (Chinese)."""
        now = timezone.now()
        if timezone.is_naive(dt):
            dt = timezone.make_aware(dt)
        delta = now - dt
        seconds = int(delta.total_seconds())

        if seconds < 60:
            return '刚刚'
        minutes = seconds // 60
        if minutes < 60:
            return f'{minutes}分钟前'
        hours = minutes // 60
        if hours < 24:
            return f'{hours}小时前'
        days = hours // 24
        if days < 30:
            return f'{days}天前'
        return dt.strftime('%Y-%m-%d')
