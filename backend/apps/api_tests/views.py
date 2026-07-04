"""
API 测试模块视图层
提供：套件 CRUD、API 文档解析、AI 生成测试代码、代码下载
"""

import json
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import HttpResponse
from django_filters.rest_framework import DjangoFilterBackend

from .models import APITestSuite, APITestCase, APITestRun
from .serializers import (
    APITestSuiteListSerializer, APITestSuiteDetailSerializer,
    APITestSuiteCreateSerializer, APITestCaseSerializer,
    APITestRunSerializer, APIDocParseSerializer,
    AIGenerateAPITestSerializer,
)
from .services import parse_api_document, generate_api_summary
from common.pagination import StandardResultsSetPagination
from common.permissions import IsProjectMember


class APITestSuiteViewSet(viewsets.ModelViewSet):
    """API 测试套件 CRUD + 文档解析 + AI 生成"""

    permission_classes = [permissions.IsAuthenticated, IsProjectMember]
    filter_backends = [DjangoFilterBackend]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        qs = APITestSuite.objects.all()
        project_id = self.kwargs.get('project_pk')
        if project_id:
            qs = qs.filter(project_id=project_id)
        return qs.select_related('created_by', 'model_config')

    def get_serializer_class(self):
        if self.action == 'list':
            return APITestSuiteListSerializer
        if self.action in ('create', 'update', 'partial_update'):
            return APITestSuiteCreateSerializer
        return APITestSuiteDetailSerializer

    # ==================== API 文档解析 ====================

    @action(detail=False, methods=['post'], url_path='parse-doc')
    def parse_doc(self, request, project_pk=None):
        """解析上传的 API 文档（OpenAPI/Swagger/Postman）"""
        serializer = APIDocParseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        doc_format = serializer.validated_data['doc_format']
        content = serializer.validated_data['content']

        try:
            result = parse_api_document(content, doc_format)
        except Exception as e:
            return Response(
                {'message': f'文档解析失败: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not result.get('endpoints'):
            return Response(
                {'message': '未能从文档中解析到 API 端点，请检查文档格式', 'data': result},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response({
            'message': f'成功解析 {len(result["endpoints"])} 个 API 端点',
            'data': result,
        })

    # ==================== AI 生成 API 测试代码 ====================

    @action(detail=False, methods=['post'], url_path='ai-generate')
    def ai_generate(self, request, project_pk=None):
        """使用 AI 生成 API 测试代码"""
        serializer = AIGenerateAPITestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        suite_id = data['suite_id']
        model_config_id = data['model_config_id']
        test_scenarios = data['test_scenarios']
        code_language = data['code_language']
        custom_prompt = data.get('custom_prompt', '')

        # 获取套件
        try:
            suite = APITestSuite.objects.get(id=suite_id)
        except APITestSuite.DoesNotExist:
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

        # 构建 API 文档摘要
        if suite.api_doc:
            parsed = parse_api_document(suite.api_doc, suite.doc_format)
            api_summary = generate_api_summary(parsed)
        else:
            api_summary = f"基础URL: {suite.base_url}\n\n(手动输入模式，无结构化文档)"

        # 构建提示词
        scenario_labels = {
            'normal': '正常流程测试（HTTP 200/201，正确参数，业务正常路径）',
            'exception': '异常处理测试（错误参数、鉴权失败、资源不存在、服务端错误）',
            'boundary': '边界条件测试（空值、超长字符串、特殊字符、极值）',
            'performance': '性能相关测试（大批量数据、并发场景提示）',
        }
        scenario_desc = '\n'.join([f"- {scenario_labels.get(s, s)}" for s in test_scenarios])

        lang_labels = {
            'python_pytest': 'Python + pytest + requests 库',
            'python_unittest': 'Python + unittest + requests 库',
            'javascript_jest': 'JavaScript + Jest + fetch/axios',
            'javascript_supertest': 'JavaScript + Supertest (Node.js)',
            'curl': 'cURL 命令',
        }
        lang_desc = lang_labels.get(code_language, code_language)

        system_prompt = (
            "你是一位资深 API 测试工程师，精通各种测试框架和最佳实践。\n"
            "请根据提供的 API 文档，生成高质量的自动化测试代码。\n\n"
            "代码要求：\n"
            "1. 代码结构清晰，包含必要的注释\n"
            "2. 包含 setup/teardown 逻辑（如需要）\n"
            "3. 断言要全面：状态码、响应体结构、关键业务字段\n"
            "4. 使用变量管理基础URL，方便切换环境\n"
            "5. 包含错误处理和超时设置\n"
        )

        user_prompt = (
            f"请为以下 API 生成测试代码。\n\n"
            f"## API 文档\n{api_summary}\n\n"
            f"## 基础URL\n{suite.base_url or '请在代码中使用变量管理'}\n\n"
            f"## 测试场景要求\n{scenario_desc}\n\n"
            f"## 代码语言/框架\n{lang_desc}\n\n"
            f"## 输出要求\n"
            f"- 直接输出完整可运行的代码，不要分段\n"
            f"- 不要输出代码块标记（```）以外的解释文字\n"
            f"- 每个测试函数/用例要有清晰的命名和文档字符串\n"
        )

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

        # 提取代码（去除 markdown 代码块标记）
        code = _extract_code(result)

        # 保存到套件
        suite.model_config = config
        suite.test_scenarios = test_scenarios
        suite.code_language = code_language
        suite.generated_code = code
        suite.ai_prompt = user_prompt
        suite.save()

        return Response({
            'message': 'AI 成功生成 API 测试代码',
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
            'python_pytest': '.py',
            'python_unittest': '.py',
            'javascript_jest': '.test.js',
            'javascript_supertest': '.test.js',
            'curl': '.sh',
        }
        ext = ext_map.get(suite.code_language, '.txt')
        filename = f"{suite.name}_api_test{ext}"

        response = HttpResponse(
            suite.generated_code,
            content_type='text/plain; charset=utf-8',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    # ==================== 测试用例管理（套件内） ====================

    @action(detail=True, methods=['get'], url_path='cases')
    def list_cases(self, request, project_pk=None, pk=None):
        """获取套件下的测试用例列表"""
        suite = self.get_object()
        cases = suite.test_cases.all()
        serializer = APITestCaseSerializer(cases, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='cases')
    def create_case(self, request, project_pk=None, pk=None):
        """在套件下创建测试用例"""
        suite = self.get_object()
        serializer = APITestCaseSerializer(data={**request.data, 'suite': suite.id})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class APITestCaseViewSet(viewsets.ModelViewSet):
    """API 测试用例 CRUD"""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = APITestCaseSerializer

    def get_queryset(self):
        return APITestCase.objects.filter(
            suite__project_id=self.kwargs.get('project_pk')
        ).select_related('suite')


class APITestRunViewSet(viewsets.ReadOnlyModelViewSet):
    """API 测试执行记录（只读）"""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = APITestRunSerializer

    def get_queryset(self):
        return APITestRun.objects.filter(
            case__suite__project_id=self.kwargs.get('project_pk')
        ).select_related('case', 'case__suite')


def _extract_code(text: str) -> str:
    """从 AI 返回的文本中提取代码（去除 markdown 代码块标记）"""
    import re

    # 尝试从 markdown 代码块中提取
    match = re.search(r'```(?:\w+)?\s*\n([\s\S]*?)\n?```', text)
    if match:
        return match.group(1).strip()

    # 如果没有代码块标记，尝试提取看起来像代码的部分
    lines = text.strip().split('\n')
    code_lines = []
    in_code = False
    for line in lines:
        stripped = line.strip()
        # 检测代码开始（import, from, def, class, describe, it, test 等）
        if not in_code and stripped and any(
            stripped.startswith(kw) for kw in
            ['import ', 'from ', 'def ', 'class ', 'describe(', 'describe ', 'it(', 'it ', 'test(', 'test ', '#', 'curl ']
        ):
            in_code = True
        if in_code:
            code_lines.append(line)

    if code_lines:
        return '\n'.join(code_lines).strip()

    return text.strip()
