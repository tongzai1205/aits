"""
API 测试模块序列化器
"""

from rest_framework import serializers
from .models import APITestSuite, APITestCase, APITestRun


class APITestCaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = APITestCase
        fields = [
            'id', 'suite', 'name', 'method', 'url',
            'headers', 'body', 'expected_status',
            'assertions', 'priority',
        ]
        read_only_fields = ['id']


class APITestRunSerializer(serializers.ModelSerializer):
    case_name = serializers.CharField(source='case.name', read_only=True)
    case_method = serializers.CharField(source='case.method', read_only=True)

    class Meta:
        model = APITestRun
        fields = [
            'id', 'case', 'case_name', 'case_method',
            'status', 'response_code', 'response_body',
            'duration', 'executed_at',
        ]
        read_only_fields = ['id', 'executed_at']


class APITestSuiteListSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, default='')
    test_case_count = serializers.SerializerMethodField()

    class Meta:
        model = APITestSuite
        fields = [
            'id', 'project', 'name', 'description',
            'base_url', 'doc_format', 'code_language',
            'test_scenarios', 'created_by', 'created_by_name',
            'test_case_count', 'created_at', 'updated_at',
        ]

    def get_test_case_count(self, obj):
        return obj.test_cases.count()


class APITestSuiteDetailSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, default='')
    test_cases = APITestCaseSerializer(many=True, read_only=True)
    test_runs = serializers.SerializerMethodField()

    class Meta:
        model = APITestSuite
        fields = [
            'id', 'project', 'name', 'description',
            'base_url', 'api_doc', 'doc_format',
            'model_config', 'test_scenarios', 'code_language',
            'generated_code', 'ai_prompt',
            'created_by', 'created_by_name',
            'test_cases', 'test_runs',
            'created_at', 'updated_at',
        ]

    def get_test_runs(self, obj):
        runs = APITestRun.objects.filter(case__suite=obj).select_related('case')
        return APITestRunSerializer(runs, many=True).data


class APITestSuiteCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = APITestSuite
        fields = [
            'project', 'name', 'description',
            'base_url', 'api_doc', 'doc_format',
            'model_config', 'test_scenarios', 'code_language',
            'generated_code', 'ai_prompt',
        ]

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class APIDocParseSerializer(serializers.Serializer):
    """API 文档解析请求"""
    doc_format = serializers.ChoiceField(
        choices=['openapi', 'openapi_yaml', 'postman'],
        help_text='文档格式',
    )
    content = serializers.CharField(
        help_text='API 文档内容（JSON/YAML 字符串）',
    )


class AIGenerateAPITestSerializer(serializers.Serializer):
    """AI 生成 API 测试代码请求"""
    suite_id = serializers.IntegerField(required=True, help_text='测试套件ID')
    model_config_id = serializers.IntegerField(required=True, help_text='AI模型配置ID')
    test_scenarios = serializers.ListField(
        child=serializers.ChoiceField(choices=['normal', 'exception', 'boundary', 'performance']),
        default=['normal', 'exception'],
        help_text='测试场景: normal(正常流程), exception(异常处理), boundary(边界条件), performance(性能测试)',
    )
    code_language = serializers.ChoiceField(
        choices=['python_pytest', 'python_unittest', 'javascript_jest', 'javascript_supertest', 'curl'],
        default='python_pytest',
        help_text='生成代码的语言/框架',
    )
    custom_prompt = serializers.CharField(
        required=False, default='', allow_blank=True, max_length=2000,
        help_text='自定义补充提示词（可选）',
    )
