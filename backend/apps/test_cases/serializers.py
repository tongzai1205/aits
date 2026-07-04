from rest_framework import serializers
from .models import TestCase, TestCaseReview
from apps.users.serializers import UserSerializer


class TestCaseReviewSerializer(serializers.ModelSerializer):
    reviewer_detail = UserSerializer(source='reviewer', read_only=True)

    class Meta:
        model = TestCaseReview
        fields = [
            'id', 'test_case', 'reviewer', 'reviewer_detail',
            'status', 'comment', 'created_at',
        ]
        read_only_fields = ['id', 'reviewer', 'created_at']


class TestCaseListSerializer(serializers.ModelSerializer):
    """精简版，用于列表页"""
    created_by_detail = UserSerializer(source='created_by', read_only=True)
    reviewer_detail = UserSerializer(source='reviewer', read_only=True)

    class Meta:
        model = TestCase
        fields = [
            'id', 'case_id', 'title', 'case_type', 'priority', 'status',
            'module', 'tags', 'source',
            'created_by', 'created_by_detail',
            'reviewer', 'reviewer_detail',
            'reviewed_at', 'created_at', 'updated_at',
        ]


class TestCaseDetailSerializer(serializers.ModelSerializer):
    """完整版，用于详情页"""
    created_by_detail = UserSerializer(source='created_by', read_only=True)
    reviewer_detail = UserSerializer(source='reviewer', read_only=True)
    reviews = TestCaseReviewSerializer(many=True, read_only=True)

    class Meta:
        model = TestCase
        fields = [
            'id', 'case_id', 'title', 'case_type', 'priority', 'status',
            'module', 'precondition', 'steps', 'expected_result',
            'actual_result', 'description', 'tags', 'source',
            'ai_config', 'reviewer', 'reviewer_detail',
            'review_comment', 'reviewed_at',
            'created_by', 'created_by_detail',
            'reviews', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_by', 'reviewer', 'reviewed_at', 'created_at', 'updated_at']


class TestCaseCreateSerializer(serializers.ModelSerializer):
    """创建用"""

    class Meta:
        model = TestCase
        fields = [
            'project', 'title', 'case_id', 'case_type', 'priority',
            'module', 'precondition', 'steps', 'expected_result',
            'actual_result', 'description', 'tags',
        ]

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        validated_data['source'] = 'manual'
        return super().create(validated_data)


class TestCaseImportSerializer(serializers.Serializer):
    """导入测试用例"""
    project_id = serializers.IntegerField(required=True)
    file = serializers.FileField(required=True)
    file_type = serializers.ChoiceField(choices=['excel', 'markdown'], default='excel')

    def validate_file(self, value):
        ext = value.name.rsplit('.', 1)[-1].lower() if '.' in value.name else ''
        if ext not in ('xlsx', 'xls', 'md', 'markdown'):
            raise serializers.ValidationError('仅支持 .xlsx/.xls/.md 格式文件')
        if value.size > 10 * 1024 * 1024:
            raise serializers.ValidationError('文件大小不能超过10MB')
        return value


class AIGenerateSerializer(serializers.Serializer):
    """AI生成测试用例"""
    project_id = serializers.IntegerField(required=True)
    model_config_id = serializers.IntegerField(required=True)
    requirement = serializers.CharField(
        required=True, max_length=5000,
        help_text='需求描述或功能说明',
    )
    case_type = serializers.ChoiceField(
        choices=['functional', 'api', 'ui'],
        default='functional',
    )
    test_scenario = serializers.CharField(
        required=False, default='', allow_blank=True, max_length=2000,
        help_text='测试场景说明（可选）',
    )
    count = serializers.IntegerField(default=5, min_value=1, max_value=20)


class ReviewSerializer(serializers.Serializer):
    """评审操作"""
    action = serializers.ChoiceField(choices=['approve', 'reject', 'needs_revision'])
    comment = serializers.CharField(required=False, default='', allow_blank=True, max_length=1000)
