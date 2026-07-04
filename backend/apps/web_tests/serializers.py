"""
Web/UI 测试模块序列化器
"""

from rest_framework import serializers
from .models import WebTestSuite, WebTestCase, WebTestRun


class WebTestCaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebTestCase
        fields = [
            'id', 'suite', 'name', 'url', 'steps', 'selectors',
            'expected_result', 'assertions', 'browser', 'priority',
        ]
        read_only_fields = ['id']


class WebTestRunSerializer(serializers.ModelSerializer):
    case_name = serializers.CharField(source='case.name', read_only=True)

    class Meta:
        model = WebTestRun
        fields = [
            'id', 'case', 'case_name',
            'status', 'screenshots', 'duration', 'executed_at',
        ]
        read_only_fields = ['id', 'executed_at']


class WebTestSuiteListSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, default='')
    test_case_count = serializers.SerializerMethodField()

    class Meta:
        model = WebTestSuite
        fields = [
            'id', 'project', 'name', 'description',
            'page_url', 'code_language',
            'test_scenarios', 'created_by', 'created_by_name',
            'test_case_count', 'created_at', 'updated_at',
        ]

    def get_test_case_count(self, obj):
        return obj.test_cases.count()


class WebTestSuiteDetailSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, default='')
    test_cases = WebTestCaseSerializer(many=True, read_only=True)
    test_runs = serializers.SerializerMethodField()

    class Meta:
        model = WebTestSuite
        fields = [
            'id', 'project', 'name', 'description',
            'page_url', 'page_description',
            'model_config', 'test_scenarios', 'code_language',
            'generated_code', 'ai_prompt',
            'created_by', 'created_by_name',
            'test_cases', 'test_runs',
            'created_at', 'updated_at',
        ]

    def get_test_runs(self, obj):
        runs = WebTestRun.objects.filter(case__suite=obj).select_related('case')
        return WebTestRunSerializer(runs, many=True).data


class WebTestSuiteCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebTestSuite
        fields = [
            'project', 'name', 'description',
            'page_url', 'page_description',
            'model_config', 'test_scenarios', 'code_language',
            'generated_code', 'ai_prompt',
        ]

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class AIGenerateWebTestSerializer(serializers.Serializer):
    """AI 生成 Web/UI 测试代码请求"""
    suite_id = serializers.IntegerField(required=True, help_text='测试套件ID')
    model_config_id = serializers.IntegerField(required=True, help_text='AI模型配置ID')
    test_scenarios = serializers.ListField(
        child=serializers.ChoiceField(choices=['normal', 'exception', 'boundary']),
        default=['normal', 'exception'],
        help_text='测试场景: normal(正常流程), exception(异常处理), boundary(边界条件)',
    )
    code_language = serializers.ChoiceField(
        choices=['python_playwright', 'python_selenium', 'javascript_playwright', 'javascript_cypress'],
        default='python_playwright',
        help_text='生成代码的语言/框架',
    )
    custom_prompt = serializers.CharField(
        required=False, default='', allow_blank=True, max_length=2000,
        help_text='自定义补充提示词（可选）',
    )
