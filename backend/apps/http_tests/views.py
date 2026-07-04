from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db import models
from django.db.models import Q

from common.pagination import StandardResultsSetPagination
from common.permissions import IsProjectMember
from common.response import success_response, error_response

from .models import (
    HttpCollection, HttpFolder, HttpRequest, HttpEnvironment,
    HttpTestSuite, HttpSuiteStep, HttpTestRun, HttpStepResult,
    HttpRequestHistory, HttpTestReport,
)
from .serializers import (
    HttpCollectionListSerializer, HttpCollectionCreateSerializer,
    HttpCollectionTreeSerializer,
    HttpFolderSerializer, HttpFolderTreeSerializer,
    HttpRequestSerializer, HttpRequestDetailSerializer, HttpRequestBriefSerializer,
    HttpEnvironmentSerializer,
    HttpTestSuiteListSerializer, HttpTestSuiteDetailSerializer,
    HttpTestSuiteCreateSerializer, HttpSuiteStepSerializer,
    HttpTestRunListSerializer, HttpTestRunDetailSerializer,
    HttpStepResultSerializer,
    HttpRequestHistorySerializer,
    HttpTestReportSerializer,
    ExecuteRequestSerializer, RunSuiteSerializer,
)
from .services import execute_single_request, execute_test_suite


class _ProjectScopedMixin:
    """项目作用域基类 — 从 URL 中提取 project_pk"""

    def get_project_pk(self):
        return self.kwargs.get('project_pk')


# ══════════════════════════════════════════════
#  Collection ViewSet
# ══════════════════════════════════════════════

class HttpCollectionViewSet(_ProjectScopedMixin, viewsets.ModelViewSet):
    """
    HTTP 集合管理

    list:   GET    /api/v1/projects/{project_pk}/http/collections/
    create: POST   /api/v1/projects/{project_pk}/http/collections/
    tree:   GET    /api/v1/projects/{project_pk}/http/collections/{id}/tree/
    """
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        return HttpCollection.objects.filter(project_id=self.get_project_pk())

    def get_serializer_class(self):
        if self.action == 'list':
            return HttpCollectionListSerializer
        if self.action == 'create':
            return HttpCollectionCreateSerializer
        return HttpCollectionListSerializer  # update 也用 list serializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['project_pk'] = self.get_project_pk()
        return ctx

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        return success_response(
            HttpCollectionListSerializer(instance).data,
            message='集合创建成功',
        )

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        for field in ('name', 'description', 'base_url'):
            if field in request.data:
                setattr(instance, field, request.data[field])
        instance.save()
        return success_response(
            HttpCollectionListSerializer(instance).data,
            message='集合更新成功',
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return success_response(message='集合已删除')

    @action(detail=True, methods=['get'])
    def tree(self, request, project_pk=None, pk=None):
        """获取集合的完整树形结构"""
        collection = self.get_object()
        data = HttpCollectionTreeSerializer(collection).data
        return success_response(data)


# ══════════════════════════════════════════════
#  Folder ViewSet
# ══════════════════════════════════════════════

class HttpFolderViewSet(_ProjectScopedMixin, viewsets.ModelViewSet):
    """
    文件夹管理 (嵌套在集合下)

    CRUD: /api/v1/projects/{project_pk}/http/collections/{collection_pk}/folders/
    """
    serializer_class = HttpFolderSerializer
    pagination_class = None  # 文件夹通常不多，不需要分页

    def get_queryset(self):
        return HttpFolder.objects.filter(
            collection_id=self.kwargs.get('collection_pk'),
            collection__project_id=self.get_project_pk(),
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['collection_pk'] = self.kwargs.get('collection_pk')
        return ctx

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        data['collection'] = self.kwargs.get('collection_pk')
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(serializer.data, message='文件夹创建成功')

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        for field in ('name', 'parent', 'sort_order'):
            if field in request.data:
                setattr(instance, field, request.data[field])
        instance.save()
        return success_response(
            HttpFolderSerializer(instance).data,
            message='文件夹更新成功',
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return success_response(message='文件夹已删除')


# ══════════════════════════════════════════════
#  HTTP Request ViewSet
# ══════════════════════════════════════════════

class HttpRequestViewSet(_ProjectScopedMixin, viewsets.ModelViewSet):
    """
    HTTP 请求管理 (嵌套在集合下)

    CRUD: /api/v1/projects/{project_pk}/http/collections/{collection_pk}/requests/
    """
    pagination_class = None  # 请求数量通常可控

    def get_queryset(self):
        qs = HttpRequest.objects.filter(
            collection_id=self.kwargs.get('collection_pk'),
            collection__project_id=self.get_project_pk(),
        )
        folder_id = self.request.query_params.get('folder')
        if folder_id is not None:
            if folder_id == 'null':
                qs = qs.filter(folder=None)
            else:
                qs = qs.filter(folder_id=folder_id)
        return qs

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return HttpRequestDetailSerializer
        return HttpRequestSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['collection_pk'] = self.kwargs.get('collection_pk')
        return ctx

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        data['collection'] = self.kwargs.get('collection_pk')
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save(created_by=request.user)
        return success_response(serializer.data, message='请求创建成功')

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(serializer.data, message='请求更新成功')

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return success_response(message='请求已删除')

    @action(detail=True, methods=['post'])
    def execute(self, request, project_pk=None, collection_pk=None, pk=None):
        """
        发送单个请求

        POST /api/v1/projects/{project_pk}/http/collections/{collection_pk}/requests/{id}/execute/
        """
        http_request = self.get_object()
        environment_id = request.data.get('environment_id')

        environment = None
        if environment_id:
            environment = get_object_or_404(
                HttpEnvironment,
                pk=environment_id,
                project_id=project_pk,
            )

        request_data = {
            'method': http_request.method,
            'url': http_request.url,
            'query_params': http_request.query_params,
            'headers': http_request.headers,
            'body_type': http_request.body_type,
            'body_content': http_request.body_content,
            'body_form_data': http_request.body_form_data,
            'auth_type': http_request.auth_type,
            'auth_config': http_request.auth_config,
        }

        result = execute_single_request(
            request_data=request_data,
            environment=environment,
            collection_id=collection_pk,
            request_id=http_request.id,
            user=request.user,
        )

        if result['error']:
            return success_response(result, message=f"请求完成(有错误): {result['error']}")
        return success_response(result, message='请求发送成功')


# ══════════════════════════════════════════════
#  直接发送请求 (不依赖已保存的请求定义)
# ══════════════════════════════════════════════

class HttpExecuteViewSet(_ProjectScopedMixin, viewsets.ViewSet):
    """
    直接发送 HTTP 请求 (类似 Postman 的 Send 按钮)

    POST /api/v1/projects/{project_pk}/http/execute/
    """

    def create(self, request, project_pk=None):
        serializer = ExecuteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        environment = None
        if data.get('environment_id'):
            environment = get_object_or_404(
                HttpEnvironment,
                pk=data['environment_id'],
                project_id=project_pk,
            )

        result = execute_single_request(
            request_data=data,
            environment=environment,
            collection_id=data.get('collection_id'),
            request_id=data.get('request_id'),
            user=request.user,
        )

        return success_response(result, message='请求执行完成')


# ══════════════════════════════════════════════
#  Environment ViewSet
# ══════════════════════════════════════════════

class HttpEnvironmentViewSet(_ProjectScopedMixin, viewsets.ModelViewSet):
    """
    环境变量管理

    CRUD: /api/v1/projects/{project_pk}/http/environments/
    """
    serializer_class = HttpEnvironmentSerializer
    pagination_class = None

    def get_queryset(self):
        qs = HttpEnvironment.objects.filter(project_id=self.get_project_pk())
        scope = self.request.query_params.get('scope')
        if scope:
            qs = qs.filter(scope=scope)
        collection_id = self.request.query_params.get('collection')
        if collection_id:
            qs = qs.filter(Q(collection_id=collection_id) | Q(scope='global'))
        return qs

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['project_pk'] = self.get_project_pk()
        return ctx

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(serializer.data, message='环境创建成功')

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(serializer.data, message='环境更新成功')

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return success_response(message='环境已删除')

    @action(detail=True, methods=['post'])
    def activate(self, request, project_pk=None, pk=None):
        """激活环境 — 同时取消同范围其他环境的激活状态"""
        env = self.get_object()

        # 取消同范围其他激活环境
        qs = HttpEnvironment.objects.filter(
            project_id=project_pk,
            scope=env.scope,
            is_active=True,
        ).exclude(pk=env.pk)

        if env.scope == 'collection' and env.collection:
            qs = qs.filter(collection=env.collection)
        elif env.scope == 'global':
            qs = qs.filter(collection=None)

        qs.update(is_active=False)

        env.is_active = True
        env.save()
        return success_response(message=f'环境 "{env.name}" 已激活')


# ══════════════════════════════════════════════
#  Test Suite ViewSet
# ══════════════════════════════════════════════

class HttpTestSuiteViewSet(_ProjectScopedMixin, viewsets.ModelViewSet):
    """
    测试套件管理

    CRUD: /api/v1/projects/{project_pk}/http/collections/{collection_pk}/suites/
    """
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        return HttpTestSuite.objects.filter(
            collection_id=self.kwargs.get('collection_pk'),
            collection__project_id=self.get_project_pk(),
        )

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return HttpTestSuiteDetailSerializer
        if self.action == 'create':
            return HttpTestSuiteCreateSerializer
        return HttpTestSuiteListSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['collection_pk'] = self.kwargs.get('collection_pk')
        return ctx

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        data['collection'] = self.kwargs.get('collection_pk')
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(
            HttpTestSuiteListSerializer(serializer.instance).data,
            message='测试套件创建成功',
        )

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        for field in ('name', 'description', 'environment'):
            if field in request.data:
                setattr(instance, field, request.data[field])
        instance.save()
        return success_response(
            HttpTestSuiteListSerializer(instance).data,
            message='测试套件更新成功',
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return success_response(message='测试套件已删除')

    # ── 步骤管理 ──

    @action(detail=True, methods=['post'], url_path='steps')
    def add_step(self, request, project_pk=None, collection_pk=None, pk=None):
        """添加步骤到套件"""
        suite = self.get_object()
        data = request.data.copy()
        data['suite'] = suite.pk

        # 自动设置顺序
        if 'order' not in data:
            max_order = suite.steps.aggregate(models.Max('order'))['order__max'] or 0
            data['order'] = max_order + 1

        serializer = HttpSuiteStepSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(serializer.data, message='步骤添加成功')

    @action(detail=True, methods=['put'], url_path='steps/(?P<step_pk>[0-9]+)')
    def update_step(self, request, project_pk=None, collection_pk=None, pk=None, step_pk=None):
        """更新套件步骤"""
        step = get_object_or_404(HttpSuiteStep, pk=step_pk, suite_id=pk)
        serializer = HttpSuiteStepSerializer(step, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(serializer.data, message='步骤更新成功')

    @action(detail=True, methods=['delete'], url_path='steps/(?P<step_pk>[0-9]+)/remove')
    def remove_step(self, request, project_pk=None, collection_pk=None, pk=None, step_pk=None):
        """从套件移除步骤"""
        step = get_object_or_404(HttpSuiteStep, pk=step_pk, suite_id=pk)
        step.delete()
        return success_response(message='步骤已移除')

    @action(detail=True, methods=['post'], url_path='reorder')
    def reorder_steps(self, request, project_pk=None, collection_pk=None, pk=None):
        """批量调整步骤顺序

        Body: {"order": [step_id_1, step_id_2, ...]}
        """
        suite = self.get_object()
        order_list = request.data.get('order', [])
        for idx, step_id in enumerate(order_list):
            suite.steps.filter(pk=step_id).update(order=idx + 1)
        return success_response(message='步骤顺序已更新')

    # ── 执行 ──

    @action(detail=True, methods=['post'], url_path='run')
    def run_suite(self, request, project_pk=None, collection_pk=None, pk=None):
        """执行测试套件"""
        suite = self.get_object()
        serializer = RunSuiteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        environment = None
        env_id = serializer.validated_data.get('environment_id')
        if env_id:
            environment = get_object_or_404(
                HttpEnvironment, pk=env_id, project_id=project_pk,
            )

        test_run = execute_test_suite(
            test_suite=suite,
            environment=environment,
            user=request.user,
            triggered_by='manual',
        )

        return success_response(
            HttpTestRunDetailSerializer(test_run).data,
            message='测试套件执行完成',
        )


# ══════════════════════════════════════════════
#  Test Run ViewSet (只读)
# ══════════════════════════════════════════════

class HttpTestRunViewSet(_ProjectScopedMixin, viewsets.ReadOnlyModelViewSet):
    """
    测试执行记录

    list:    GET /api/v1/projects/{project_pk}/http/test-runs/
    detail:  GET /api/v1/projects/{project_pk}/http/test-runs/{id}/
    """
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        qs = HttpTestRun.objects.filter(
            suite__collection__project_id=self.get_project_pk(),
        )
        suite_id = self.request.query_params.get('suite')
        if suite_id:
            qs = qs.filter(suite_id=suite_id)
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return HttpTestRunDetailSerializer
        return HttpTestRunListSerializer


# ══════════════════════════════════════════════
#  Request History ViewSet (只读)
# ══════════════════════════════════════════════

class HttpRequestHistoryViewSet(_ProjectScopedMixin, viewsets.ReadOnlyModelViewSet):
    """
    请求历史记录

    list:   GET /api/v1/projects/{project_pk}/http/history/
    detail: GET /api/v1/projects/{project_pk}/http/history/{id}/
    """
    serializer_class = HttpRequestHistorySerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        qs = HttpRequestHistory.objects.filter(
            collection__project_id=self.get_project_pk(),
        )
        collection_id = self.request.query_params.get('collection')
        if collection_id:
            qs = qs.filter(collection_id=collection_id)
        method = self.request.query_params.get('method')
        if method:
            qs = qs.filter(method=method)
        return qs


# ══════════════════════════════════════════════
#  Test Report ViewSet (只读)
# ══════════════════════════════════════════════

class HttpTestReportViewSet(_ProjectScopedMixin, viewsets.ReadOnlyModelViewSet):
    """
    测试报告

    list:   GET /api/v1/projects/{project_pk}/http/reports/
    detail: GET /api/v1/projects/{project_pk}/http/reports/{id}/
    """
    serializer_class = HttpTestReportSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        return HttpTestReport.objects.filter(
            test_run__suite__collection__project_id=self.get_project_pk(),
        )
