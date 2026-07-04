"""
测试用例管理 - 视图层
提供 CRUD、导入、AI生成、评审等完整功能
"""

import json
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone

from .models import TestCase, TestCaseReview
from .serializers import (
    TestCaseListSerializer, TestCaseDetailSerializer,
    TestCaseCreateSerializer, TestCaseImportSerializer,
    AIGenerateSerializer, ReviewSerializer,
    TestCaseReviewSerializer,
)
from .filters import TestCaseFilter
from .services import parse_excel_test_cases, parse_markdown_test_cases
from common.pagination import StandardResultsSetPagination
from common.permissions import IsProjectMember


class TestCaseViewSet(viewsets.ModelViewSet):
    """测试用例 CRUD + 导入 + AI生成 + 评审"""

    permission_classes = [permissions.IsAuthenticated, IsProjectMember]
    filter_backends = [DjangoFilterBackend]
    filterset_class = TestCaseFilter
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        qs = TestCase.objects.all()
        project_id = self.kwargs.get('project_pk')
        if project_id:
            qs = qs.filter(project_id=project_id)
        return qs.select_related('created_by', 'reviewer', 'ai_config')

    def get_serializer_class(self):
        if self.action == 'list':
            return TestCaseListSerializer
        if self.action in ('create', 'update', 'partial_update'):
            return TestCaseCreateSerializer
        return TestCaseDetailSerializer

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            source='manual',
        )

    # ==================== 导入测试用例 ====================

    @action(detail=False, methods=['post'], url_path='import')
    def import_cases(self, request, project_pk=None):
        """导入 Excel 或 Markdown 格式的测试用例"""
        serializer = TestCaseImportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        project_id = serializer.validated_data['project_id']
        uploaded_file = serializer.validated_data['file']
        file_type = serializer.validated_data['file_type']

        try:
            if file_type == 'excel':
                test_cases_data, errors = parse_excel_test_cases(
                    uploaded_file, project_id, request.user
                )
            else:
                content = uploaded_file.read().decode('utf-8')
                test_cases_data, errors = parse_markdown_test_cases(
                    content, project_id, request.user
                ), []
                # Markdown parser returns list directly, no errors tuple
                if isinstance(test_cases_data, tuple):
                    test_cases_data, errors = test_cases_data
                else:
                    errors = []
        except Exception as e:
            return Response(
                {'message': f'文件解析失败: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not test_cases_data:
            return Response(
                {'message': '未解析到有效测试用例', 'errors': errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 批量创建
        created_cases = []
        for data in test_cases_data:
            case = TestCase.objects.create(**data)
            created_cases.append(TestCaseListSerializer(case).data)

        return Response({
            'message': f'成功导入 {len(created_cases)} 条测试用例',
            'imported': len(created_cases),
            'errors': errors,
            'data': created_cases,
        })

    # ==================== AI 生成测试用例 ====================

    @action(detail=False, methods=['post'], url_path='ai-generate')
    def ai_generate(self, request, project_pk=None):
        """使用 AI 生成测试用例"""
        serializer = AIGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        project_id = data['project_id']
        model_config_id = data['model_config_id']
        requirement = data['requirement']
        case_type = data['case_type']
        test_scenario = data.get('test_scenario', '')
        count = data['count']

        # 获取 AI 配置
        from apps.ai_core.models import AIModelConfig
        try:
            config = AIModelConfig.objects.get(id=model_config_id, is_active=True)
        except AIModelConfig.DoesNotExist:
            return Response(
                {'message': 'AI配置不存在或未激活'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 调用 AI 生成
        from apps.ai_core.services.adapter import get_adapter
        adapter = get_adapter(config)

        type_label = dict(TestCase.TYPE_CHOICES).get(case_type, '功能测试')

        system_prompt = (
            "你是一位资深的软件测试工程师，擅长根据需求描述编写高质量的测试用例。"
            f"请生成{count}条{type_label}测试用例。"
            "每条用例必须包含：用例编号(TC开头)、用例标题、优先级(P0-P3)、所属模块、"
            "前置条件、测试步骤(编号列表)、预期结果。"
            "请严格按照以下JSON格式输出，不要输出其他内容：\n"
            "[{\"case_id\":\"TC001\",\"title\":\"...\",\"priority\":\"P1\","
            "\"module\":\"...\",\"precondition\":\"...\",\"steps\":\"1. xxx\\n2. xxx\","
            "\"expected_result\":\"...\"}]"
        )

        user_prompt = f"项目需求：\n{requirement}"
        if test_scenario:
            user_prompt += f"\n\n测试场景：\n{test_scenario}"

        try:
            result = adapter.generate(user_prompt, system_prompt=system_prompt)
        except Exception as e:
            return Response(
                {'message': f'AI生成失败: {str(e)}'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # 解析 AI 返回的 JSON
        try:
            # 尝试直接解析
            cases_data = json.loads(result)
        except json.JSONDecodeError:
            # 尝试从 markdown 代码块中提取
            import re
            match = re.search(r'```(?:json)?\s*\n?([\s\S]*?)\n?```', result)
            if match:
                try:
                    cases_data = json.loads(match.group(1))
                except json.JSONDecodeError:
                    cases_data = None
            else:
                cases_data = None

        if not cases_data or not isinstance(cases_data, list):
            return Response(
                {
                    'message': 'AI返回内容解析失败',
                    'raw_output': result[:2000],
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # 批量创建测试用例
        created_cases = []
        for item in cases_data:
            if not item.get('title'):
                continue
            case = TestCase.objects.create(
                project_id=project_id,
                case_id=item.get('case_id', ''),
                title=item['title'],
                case_type=case_type,
                priority=item.get('priority', 'P2'),
                module=item.get('module', ''),
                precondition=item.get('precondition', ''),
                steps=item.get('steps', ''),
                expected_result=item.get('expected_result', ''),
                source='ai',
                ai_config=config,
                created_by=request.user,
            )
            created_cases.append(TestCaseListSerializer(case).data)

        return Response({
            'message': f'AI成功生成 {len(created_cases)} 条测试用例',
            'generated': len(created_cases),
            'data': created_cases,
        })

    # ==================== 评审操作 ====================

    @action(detail=True, methods=['post'], url_path='review')
    def review(self, request, project_pk=None, pk=None):
        """提交评审（将用例状态改为待评审）"""
        case = self.get_object()
        if case.status not in ('draft', 'rejected'):
            return Response(
                {'message': '只有草稿或已驳回的用例才能提交评审'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        case.status = 'pending_review'
        case.save(update_fields=['status', 'updated_at'])
        return Response({
            'message': '已提交评审',
            'data': TestCaseDetailSerializer(case).data,
        })

    @action(detail=True, methods=['post'], url_path='approve')
    def approve(self, request, project_pk=None, pk=None):
        """评审通过"""
        case = self.get_object()
        if case.status != 'pending_review':
            return Response(
                {'message': '只有待评审的用例才能执行评审操作'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        action_type = serializer.validated_data['action']
        comment = serializer.validated_data.get('comment', '')

        # 创建评审记录
        TestCaseReview.objects.create(
            test_case=case,
            reviewer=request.user,
            status='approved' if action_type == 'approve' else (
                'rejected' if action_type == 'reject' else 'needs_revision'
            ),
            comment=comment,
        )

        # 更新用例状态
        if action_type == 'approve':
            case.status = 'reviewed'
        elif action_type == 'reject':
            case.status = 'rejected'
        else:
            case.status = 'draft'  # 需修改 -> 回到草稿

        case.reviewer = request.user
        case.review_comment = comment
        case.reviewed_at = timezone.now()
        case.save()

        status_label = {
            'approve': '评审通过',
            'reject': '评审驳回',
            'needs_revision': '需修改',
        }

        return Response({
            'message': status_label.get(action_type, '操作完成'),
            'data': TestCaseDetailSerializer(case).data,
        })

    # ==================== 批量操作 ====================

    @action(detail=False, methods=['post'], url_path='batch-update-status')
    def batch_update_status(self, request, project_pk=None):
        """批量更新用例状态"""
        case_ids = request.data.get('case_ids', [])
        new_status = request.data.get('status')

        if not case_ids or not new_status:
            return Response(
                {'message': '请提供用例ID列表和目标状态'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        valid_statuses = [s[0] for s in TestCase.STATUS_CHOICES]
        if new_status not in valid_statuses:
            return Response(
                {'message': f'无效状态，可选: {", ".join(valid_statuses)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        qs = self.get_queryset().filter(id__in=case_ids)
        count = qs.update(status=new_status, updated_at=timezone.now())

        return Response({
            'message': f'已更新 {count} 条用例状态为「{dict(TestCase.STATUS_CHOICES)[new_status]}」',
            'updated': count,
        })

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request, project_pk=None):
        """批量删除测试用例"""
        case_ids = request.data.get('case_ids', [])

        if not case_ids:
            return Response(
                {'message': '请提供要删除的用例ID列表'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        qs = self.get_queryset().filter(id__in=case_ids)
        count = qs.count()
        qs.delete()

        return Response({
            'message': f'已删除 {count} 条测试用例',
            'deleted': count,
        })
