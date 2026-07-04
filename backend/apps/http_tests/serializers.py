from rest_framework import serializers
from .models import (
    HttpCollection, HttpFolder, HttpRequest, HttpEnvironment,
    HttpTestSuite, HttpSuiteStep, HttpTestRun, HttpStepResult,
    HttpRequestHistory, HttpTestReport,
)


# ──────────────────────────────────────────────
#  Collection / Folder / Request (树形结构)
# ──────────────────────────────────────────────

class HttpRequestBriefSerializer(serializers.ModelSerializer):
    """请求简要信息 — 用于树形列表中展示"""

    class Meta:
        model = HttpRequest
        fields = ['id', 'name', 'method', 'url', 'sort_order']


class HttpFolderTreeSerializer(serializers.ModelSerializer):
    """文件夹树形序列化 — 包含子文件夹和请求"""

    children = serializers.SerializerMethodField()
    requests = HttpRequestBriefSerializer(many=True, read_only=True)

    class Meta:
        model = HttpFolder
        fields = ['id', 'name', 'sort_order', 'children', 'requests']

    def get_children(self, obj):
        children = obj.children.all().order_by('sort_order', 'name')
        return HttpFolderTreeSerializer(children, many=True).data


class HttpCollectionTreeSerializer(serializers.ModelSerializer):
    """集合树形序列化 — 完整树结构"""

    folders = serializers.SerializerMethodField()
    requests = serializers.SerializerMethodField()
    request_count = serializers.SerializerMethodField()

    class Meta:
        model = HttpCollection
        fields = [
            'id', 'name', 'description', 'base_url',
            'folders', 'requests', 'request_count',
            'created_at', 'updated_at',
        ]

    def get_folders(self, obj):
        """只返回顶层文件夹(parent=None)"""
        top_folders = obj.folders.filter(parent=None).order_by('sort_order', 'name')
        return HttpFolderTreeSerializer(top_folders, many=True).data

    def get_requests(self, obj):
        """只返回直接属于集合(不在文件夹内)的请求"""
        reqs = obj.requests.filter(folder=None).order_by('sort_order', 'name')
        return HttpRequestBriefSerializer(reqs, many=True).data

    def get_request_count(self, obj):
        return obj.requests.count()


class HttpCollectionListSerializer(serializers.ModelSerializer):
    """集合列表序列化 — 简要信息"""

    request_count = serializers.SerializerMethodField()
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, default='')

    class Meta:
        model = HttpCollection
        fields = [
            'id', 'name', 'description', 'base_url',
            'request_count', 'created_by_name',
            'created_at', 'updated_at',
        ]

    def get_request_count(self, obj):
        return obj.requests.count()


class HttpCollectionCreateSerializer(serializers.ModelSerializer):
    """集合创建序列化器"""

    class Meta:
        model = HttpCollection
        fields = ['id', 'name', 'description', 'base_url']

    def create(self, validated_data):
        validated_data['project_id'] = self.context['project_pk']
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


# ──────────────────────────────────────────────
#  Folder CRUD
# ──────────────────────────────────────────────

class HttpFolderSerializer(serializers.ModelSerializer):

    class Meta:
        model = HttpFolder
        fields = ['id', 'collection', 'parent', 'name', 'sort_order', 'created_at', 'updated_at']

    def validate_parent(self, value):
        if value and value.collection_id != self.context.get('collection_pk'):
            raise serializers.ValidationError('父文件夹必须属于同一集合')
        return value


# ──────────────────────────────────────────────
#  HTTP Request CRUD
# ──────────────────────────────────────────────

class HttpRequestSerializer(serializers.ModelSerializer):
    """HTTP 请求完整序列化器"""

    class Meta:
        model = HttpRequest
        fields = [
            'id', 'collection', 'folder', 'name', 'method', 'url', 'description',
            'query_params', 'headers',
            'body_type', 'body_content', 'body_form_data',
            'auth_type', 'auth_config',
            'sort_order',
            'created_at', 'updated_at',
        ]

    def validate_folder(self, value):
        if value and value.collection_id != self.context.get('collection_pk'):
            raise serializers.ValidationError('文件夹必须属于同一集合')
        return value


class HttpRequestDetailSerializer(HttpRequestSerializer):
    """请求详情 — 额外包含集合名称"""

    collection_name = serializers.CharField(source='collection.name', read_only=True)
    folder_name = serializers.CharField(source='folder.name', read_only=True, default='')

    class Meta(HttpRequestSerializer.Meta):
        fields = HttpRequestSerializer.Meta.fields + ['collection_name', 'folder_name']


# ──────────────────────────────────────────────
#  Environment
# ──────────────────────────────────────────────

class HttpEnvironmentSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, default='')

    class Meta:
        model = HttpEnvironment
        fields = [
            'id', 'project', 'collection', 'name', 'scope',
            'variables', 'is_active', 'created_by_name',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['project']

    def create(self, validated_data):
        validated_data['project_id'] = self.context['project_pk']
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)

    def validate(self, attrs):
        # 激活环境唯一性检查
        if attrs.get('is_active'):
            scope = attrs.get('scope', 'global')
            collection = attrs.get('collection')
            qs = HttpEnvironment.objects.filter(
                project_id=self.context['project_pk'],
                scope=scope,
                is_active=True,
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if scope == 'collection' and collection:
                qs = qs.filter(collection=collection)
            elif scope == 'global':
                qs = qs.filter(collection=None)
            if qs.exists():
                raise serializers.ValidationError(
                    '同一范围下只能有一个激活的环境，请先取消其他环境的激活状态'
                )
        return attrs


# ──────────────────────────────────────────────
#  Test Suite
# ──────────────────────────────────────────────

class HttpSuiteStepSerializer(serializers.ModelSerializer):
    request_method = serializers.CharField(source='request.method', read_only=True)
    request_url = serializers.CharField(source='request.url', read_only=True)
    request_name = serializers.CharField(source='request.name', read_only=True)

    class Meta:
        model = HttpSuiteStep
        fields = [
            'id', 'suite', 'request', 'order', 'name',
            'assertions', 'enabled',
            'request_method', 'request_url', 'request_name',
        ]


class HttpTestSuiteListSerializer(serializers.ModelSerializer):
    step_count = serializers.SerializerMethodField()
    environment_name = serializers.CharField(source='environment.name', read_only=True, default='')
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, default='')

    class Meta:
        model = HttpTestSuite
        fields = [
            'id', 'collection', 'name', 'description',
            'environment', 'environment_name',
            'step_count', 'created_by_name',
            'created_at', 'updated_at',
        ]

    def get_step_count(self, obj):
        return obj.steps.filter(enabled=True).count()


class HttpTestSuiteDetailSerializer(serializers.ModelSerializer):
    steps = HttpSuiteStepSerializer(many=True, read_only=True)
    environment_name = serializers.CharField(source='environment.name', read_only=True, default='')
    collection_name = serializers.CharField(source='collection.name', read_only=True)

    class Meta:
        model = HttpTestSuite
        fields = [
            'id', 'collection', 'collection_name', 'name', 'description',
            'environment', 'environment_name',
            'steps',
            'created_at', 'updated_at',
        ]


class HttpTestSuiteCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = HttpTestSuite
        fields = ['id', 'collection', 'name', 'description', 'environment']

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


# ──────────────────────────────────────────────
#  Test Run / Step Result
# ──────────────────────────────────────────────

class HttpStepResultSerializer(serializers.ModelSerializer):
    step_name = serializers.SerializerMethodField()

    class Meta:
        model = HttpStepResult
        fields = [
            'id', 'order', 'status', 'step_name',
            'request_method', 'request_url',
            'request_headers', 'request_body',
            'response_status_code', 'response_headers',
            'response_body', 'response_time', 'response_size',
            'assertion_results', 'error_message', 'executed_at',
        ]

    def get_step_name(self, obj):
        if obj.step:
            return obj.step.name or obj.step.request.name
        return f'Request #{obj.order}'


class HttpTestRunListSerializer(serializers.ModelSerializer):
    suite_name = serializers.CharField(source='suite.name', read_only=True)
    environment_name = serializers.CharField(source='environment.name', read_only=True, default='')
    executed_by_name = serializers.CharField(source='executed_by.username', read_only=True, default='')
    pass_rate = serializers.SerializerMethodField()

    class Meta:
        model = HttpTestRun
        fields = [
            'id', 'suite', 'suite_name', 'environment_name',
            'status', 'total_count', 'passed_count', 'failed_count', 'error_count',
            'total_duration', 'triggered_by', 'executed_by_name',
            'pass_rate', 'started_at', 'finished_at',
        ]

    def get_pass_rate(self, obj):
        if obj.total_count == 0:
            return 0
        return round(obj.passed_count / obj.total_count * 100, 1)


class HttpTestRunDetailSerializer(serializers.ModelSerializer):
    suite_name = serializers.CharField(source='suite.name', read_only=True)
    environment_name = serializers.CharField(source='environment.name', read_only=True, default='')
    executed_by_name = serializers.CharField(source='executed_by.username', read_only=True, default='')
    step_results = HttpStepResultSerializer(many=True, read_only=True)
    pass_rate = serializers.SerializerMethodField()

    class Meta:
        model = HttpTestRun
        fields = [
            'id', 'suite', 'suite_name', 'environment_name',
            'status', 'total_count', 'passed_count', 'failed_count', 'error_count',
            'total_duration', 'triggered_by', 'executed_by_name',
            'pass_rate', 'started_at', 'finished_at',
            'step_results',
        ]

    def get_pass_rate(self, obj):
        if obj.total_count == 0:
            return 0
        return round(obj.passed_count / obj.total_count * 100, 1)


# ──────────────────────────────────────────────
#  Request History
# ──────────────────────────────────────────────

class HttpRequestHistorySerializer(serializers.ModelSerializer):
    executed_by_name = serializers.CharField(source='executed_by.username', read_only=True, default='')
    collection_name = serializers.CharField(source='collection.name', read_only=True)

    class Meta:
        model = HttpRequestHistory
        fields = [
            'id', 'request', 'collection', 'collection_name',
            'method', 'url',
            'request_headers', 'request_body',
            'response_status_code', 'response_headers',
            'response_body', 'response_time', 'response_size',
            'executed_by_name', 'executed_at',
        ]


# ──────────────────────────────────────────────
#  Test Report
# ──────────────────────────────────────────────

class HttpTestReportSerializer(serializers.ModelSerializer):
    test_run_status = serializers.CharField(source='test_run.status', read_only=True)
    suite_name = serializers.CharField(source='test_run.suite.name', read_only=True)

    class Meta:
        model = HttpTestReport
        fields = [
            'id', 'test_run', 'test_run_status', 'suite_name',
            'title', 'status', 'report_path', 'summary',
            'generated_at',
        ]


# ──────────────────────────────────────────────
#  Execute Request (发送请求)
# ──────────────────────────────────────────────

class ExecuteRequestSerializer(serializers.Serializer):
    """手动发送请求的输入序列化器"""

    method = serializers.ChoiceField(choices=HttpRequest.METHOD_CHOICES)
    url = serializers.CharField(max_length=2000)
    query_params = serializers.ListField(child=serializers.DictField(), required=False, default=list)
    headers = serializers.ListField(child=serializers.DictField(), required=False, default=list)
    body_type = serializers.ChoiceField(choices=HttpRequest.BODY_TYPE_CHOICES, default='none')
    body_content = serializers.CharField(required=False, default='', allow_blank=True)
    body_form_data = serializers.ListField(child=serializers.DictField(), required=False, default=list)
    auth_type = serializers.ChoiceField(choices=HttpRequest.AUTH_TYPE_CHOICES, default='none')
    auth_config = serializers.DictField(required=False, default=dict)
    environment_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    collection_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    request_id = serializers.IntegerField(required=False, allow_null=True, default=None)


class RunSuiteSerializer(serializers.Serializer):
    """执行测试套件的输入序列化器"""

    environment_id = serializers.IntegerField(required=False, allow_null=True, default=None)
