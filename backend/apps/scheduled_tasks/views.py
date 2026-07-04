import hashlib
import secrets
from datetime import datetime

from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from common.pagination import StandardResultsSetPagination
from common.permissions import IsProjectMember
from common.response import success_response, error_response

from .models import ScheduledTask, CICDToken
from .serializers import ScheduledTaskSerializer, ScheduledTaskCreateSerializer, CICDTokenSerializer
from .authentication import CICDTokenAuthentication
from .services import generate_junit_xml, generate_allure_report


class ScheduledTaskViewSet(viewsets.ModelViewSet):
    """定时任务管理"""

    pagination_class = StandardResultsSetPagination
    permission_classes = [IsProjectMember]

    def get_queryset(self):
        project_pk = self.kwargs.get('project_pk')
        return ScheduledTask.objects.filter(project_id=project_pk)

    def get_serializer_class(self):
        if self.action == 'create':
            return ScheduledTaskCreateSerializer
        return ScheduledTaskSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project_pk = self.kwargs.get('project_pk')
        serializer.save(created_by=request.user, project_id=project_pk)
        return success_response(
            ScheduledTaskSerializer(serializer.instance).data,
            message='定时任务创建成功',
        )

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        # 如果cron表达式改变，重新计算下次执行时间
        if 'cron_expression' in request.data:
            from .tasks import calculate_next_run
            instance.next_run = calculate_next_run(serializer.validated_data.get(
                'cron_expression', instance.cron_expression
            ))

        serializer.save()
        return success_response(
            ScheduledTaskSerializer(instance).data,
            message='定时任务更新成功',
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return success_response(message='定时任务删除成功')

    @action(detail=True, methods=['post'])
    def execute(self, request, project_pk=None, pk=None):
        """手动触发定时任务"""
        task = self.get_object()

        if task.task_type != 'http_suite':
            return error_response('仅支持HTTP测试套件类型的定时任务')

        from .tasks import execute_scheduled_task
        execute_scheduled_task.delay(task.id)

        return success_response(message='任务已触发，正在执行中')

    @action(detail=True, methods=['get'])
    def history(self, request, project_pk=None, pk=None):
        """获取定时任务执行历史"""
        task = self.get_object()

        from apps.http_tests.models import HttpTestRun
        runs = HttpTestRun.objects.filter(
            suite_id=task.config.get('suite_id'),
            triggered_by='scheduled'
        ).order_by('-started_at')[:20]

        data = []
        for run in runs:
            data.append({
                'id': run.id,
                'status': run.status,
                'total_count': run.total_count,
                'passed_count': run.passed_count,
                'failed_count': run.failed_count,
                'error_count': run.error_count,
                'total_duration': run.total_duration,
                'started_at': run.started_at,
                'finished_at': run.finished_at,
            })

        return success_response(data)


class CICDTokenViewSet(viewsets.ModelViewSet):
    """CI/CD令牌管理"""

    pagination_class = StandardResultsSetPagination
    permission_classes = [IsProjectMember]
    serializer_class = CICDTokenSerializer

    def get_queryset(self):
        project_pk = self.kwargs.get('project_pk')
        return CICDToken.objects.filter(project_id=project_pk)

    def create(self, request, *args, **kwargs):
        # 生成token
        token = secrets.token_urlsafe(48)
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        token_prefix = token[:8]

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        project_pk = self.kwargs.get('project_pk')
        cicd_token = CICDToken.objects.create(
            project_id=project_pk,
            name=serializer.validated_data['name'],
            token_hash=token_hash,
            token_prefix=token_prefix,
            is_active=serializer.validated_data.get('is_active', True),
            expires_at=serializer.validated_data.get('expires_at'),
            created_by=request.user,
        )

        # 返回token（仅此一次）
        data = CICDTokenSerializer(cicd_token).data
        data['token'] = token  # 明文token仅在创建时返回一次

        return success_response(data, message='CI/CD令牌创建成功，请妥善保存token')

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return success_response(message='CI/CD令牌删除成功')


# ══════════════════════════════════════════════
# CI/CD API (供Jenkins等外部系统调用)
# ══════════════════════════════════════════════

@api_view(['POST'])
@authentication_classes([CICDTokenAuthentication])
def ci_trigger_run(request):
    """
    触发测试执行 (Jenkins调用)
    POST /api/v1/ci/run/
    Body: {"suite_id": 1, "environment_id": 1}
    """
    from apps.http_tests.models import HttpTestSuite, HttpEnvironment, HttpTestRun
    from .tasks import execute_scheduled_task

    suite_id = request.data.get('suite_id')
    environment_id = request.data.get('environment_id')

    if not suite_id:
        return error_response('缺少 suite_id 参数', status_code=400)

    try:
        suite = HttpTestSuite.objects.get(id=suite_id)
    except HttpTestSuite.DoesNotExist:
        return error_response('测试套件不存在', status_code=404)

    # 创建测试执行记录
    test_run = HttpTestRun.objects.create(
        suite=suite,
        environment_id=environment_id,
        status='pending',
        triggered_by='ci',
        executed_by=request.user,
    )

    # 异步执行
    from .tasks import execute_test_suite_task
    execute_test_suite_task.delay(test_run.id)

    return success_response({
        'run_id': test_run.id,
        'status': 'pending',
        'results_url': f'/api/v1/ci/run/{test_run.id}/results/',
    }, message='测试执行已触发', status_code=202)


@api_view(['GET'])
@authentication_classes([CICDTokenAuthentication])
def ci_get_results(request, run_id):
    """
    获取测试执行结果 (Jenkins轮询)
    GET /api/v1/ci/run/{run_id}/results/
    """
    from apps.http_tests.models import HttpTestRun

    try:
        test_run = HttpTestRun.objects.get(id=run_id)
    except HttpTestRun.DoesNotExist:
        return error_response('测试执行记录不存在', status_code=404)

    data = {
        'run_id': test_run.id,
        'status': test_run.status,
        'total_count': test_run.total_count,
        'passed_count': test_run.passed_count,
        'failed_count': test_run.failed_count,
        'error_count': test_run.error_count,
        'total_duration': test_run.total_duration,
        'started_at': test_run.started_at,
        'finished_at': test_run.finished_at,
        'junit_xml_url': f'/api/v1/ci/run/{run_id}/junit.xml',
    }

    return success_response(data)


@api_view(['GET'])
@authentication_classes([CICDTokenAuthentication])
def ci_download_junit(request, run_id):
    """
    下载JUnit XML报告 (Jenkins下载)
    GET /api/v1/ci/run/{run_id}/junit.xml
    """
    from apps.http_tests.models import HttpTestRun

    try:
        test_run = HttpTestRun.objects.get(id=run_id)
    except HttpTestRun.DoesNotExist:
        return error_response('测试执行记录不存在', status_code=404)

    if test_run.status not in ['passed', 'failed', 'error']:
        return error_response('测试执行尚未完成', status_code=400)

    xml_content = generate_junit_xml(test_run)

    response = Response(xml_content, content_type='application/xml')
    response['Content-Disposition'] = f'attachment; filename="test-run-{run_id}.xml"'

    return response


@api_view(['POST'])
@authentication_classes([CICDTokenAuthentication])
def ci_generate_allure(request, run_id):
    """
    生成Allure报告
    POST /api/v1/ci/run/{run_id}/allure/
    """
    from apps.http_tests.models import HttpTestRun

    try:
        test_run = HttpTestRun.objects.get(id=run_id)
    except HttpTestRun.DoesNotExist:
        return error_response('测试执行记录不存在', status_code=404)

    if test_run.status not in ['passed', 'failed', 'error']:
        return error_response('测试执行尚未完成', status_code=400)

    # 异步生成Allure报告
    from .tasks import generate_allure_report_task
    generate_allure_report_task.delay(test_run.id)

    return success_response(message='Allure报告生成任务已启动')
