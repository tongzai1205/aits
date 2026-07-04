"""
Web/UI 测试模块视图层
提供：套件 CRUD、AI 生成 UI 测试代码、代码下载
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import HttpResponse
from django_filters.rest_framework import DjangoFilterBackend

from .models import WebTestSuite, WebTestCase, WebTestRun
from .serializers import (
    WebTestSuiteListSerializer, WebTestSuiteDetailSerializer,
    WebTestSuiteCreateSerializer, WebTestCaseSerializer,
    WebTestRunSerializer, AIGenerateWebTestSerializer,
)
from .services import generate_web_test_prompt, extract_code_from_response
from common.pagination import StandardResultsSetPagination
from common.permissions import IsProjectMember


class WebTestSuiteViewSet(viewsets.ModelViewSet):
    """Web/UI 测试套件 CRUD + AI 生成"""

    permission_classes = [permissions.IsAuthenticated, IsProjectMember]
    filter_backends = [DjangoFilterBackend]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        qs = WebTestSuite.objects.all()
        project_id = self.kwargs.get('project_pk')
        if project_id:
            qs = qs.filter(project_id=project_id)
        return qs.select_related('created_by', 'model_config')

    def get_serializer_class(self):
        if self.action == 'list':
            return WebTestSuiteListSerializer
        if self.action in ('create', 'update', 'partial_update'):
            return WebTestSuiteCreateSerializer
        return WebTestSuiteDetailSerializer

    # ==================== AI 生成 Web 测试代码 ====================

    @action(detail=False, methods=['post'], url_path='ai-generate')
    def ai_generate(self, request, project_pk=None):
        """使用 AI 生成 Web/UI 测试代码"""
        serializer = AIGenerateWebTestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        suite_id = data['suite_id']
        model_config_id = data['model_config_id']
        test_scenarios = data['test_scenarios']
        code_language = data['code_language']
        custom_prompt = data.get('custom_prompt', '')

        # 获取套件
        try:
            suite = WebTestSuite.objects.get(id=suite_id)
        except WebTestSuite.DoesNotExist:
            return Response(
                {'message': '测试套件不存在'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 获取 AI 配置
        from apps.ai_core.models import AIModelConfig
        try:
            config = AIModelConfig.objects.get(id=model_config_id, is_active=True)
        except AIModelConfig.DoesNotExist:
            return Response(
                {'message': 'AI配置不存在或未激活'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 构建提示词
        system_prompt, user_prompt = generate_web_test_prompt(suite)

        if custom_prompt:
            user_prompt += f"\n\n## 补充要求\n{custom_prompt}\n"

        # 调用 AI
        from apps.ai_core.services.adapter import get_adapter
        adapter = get_adapter(config)

        try:
            result = adapter.generate(user_prompt, system_prompt=system_prompt)
        except Exception as e:
            return Response(
                {'message': f'AI生成失败: {str(e)}'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # 提取代码
        code = extract_code_from_response(result)

        # 保存到套件
        suite.model_config = config
        suite.test_scenarios = test_scenarios
        suite.code_language = code_language
        suite.generated_code = code
        suite.ai_prompt = user_prompt
        suite.save()

        return Response({
            'message': 'AI 成功生成 Web/UI 测试代码',
            'code': code,
            'code_language': code_language,
            'token_estimate': len(code),
        })

    # ==================== 代码下载 ====================

    @action(detail=True, methods=['get'], url_path='download-code')
    def download_code(self, request, project_pk=None, pk=None):
        """下载生成的测试代码"""
        suite = self.get_object()
        if not suite.generated_code:
            return Response(
                {'message': '暂无生成的测试代码'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # 根据语言确定文件扩展名
        ext_map = {
            'python_playwright': '.py',
            'python_selenium': '.py',
            'javascript_playwright': '.spec.js',
            'javascript_cypress': '.cy.js',
        }
        ext = ext_map.get(suite.code_language, '.txt')
        filename = f"{suite.name}_web_test{ext}"

        response = HttpResponse(
            suite.generated_code,
            content_type='text/plain; charset=utf-8',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    # ==================== 测试用例管理 ====================

    @action(detail=True, methods=['get'], url_path='cases')
    def list_cases(self, request, project_pk=None, pk=None):
        """获取套件下的测试用例列表"""
        suite = self.get_object()
        cases = suite.test_cases.all()
        serializer = WebTestCaseSerializer(cases, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='cases')
    def create_case(self, request, project_pk=None, pk=None):
        """在套件下创建测试用例"""
        suite = self.get_object()
        serializer = WebTestCaseSerializer(data={**request.data, 'suite': suite.id})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class WebTestCaseViewSet(viewsets.ModelViewSet):
    """Web 测试用例 CRUD"""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = WebTestCaseSerializer

    def get_queryset(self):
        return WebTestCase.objects.filter(
            suite__project_id=self.kwargs.get('project_pk')
        ).select_related('suite')


class WebTestRunViewSet(viewsets.ReadOnlyModelViewSet):
    """Web 测试执行记录（只读）"""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = WebTestRunSerializer

    def get_queryset(self):
        return WebTestRun.objects.filter(
            case__suite__project_id=self.kwargs.get('project_pk')
        ).select_related('case', 'case__suite')
