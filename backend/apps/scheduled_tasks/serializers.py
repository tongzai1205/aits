from rest_framework import serializers
from .models import ScheduledTask, CICDToken


class ScheduledTaskSerializer(serializers.ModelSerializer):
    """定时任务序列化器"""

    task_type_display = serializers.CharField(source='get_task_type_display', read_only=True)
    project_name = serializers.CharField(source='project.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)

    class Meta:
        model = ScheduledTask
        fields = [
            'id', 'project', 'project_name', 'name', 'task_type', 'task_type_display',
            'cron_expression', 'is_active', 'last_run', 'next_run', 'config',
            'created_by', 'created_by_name', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'last_run', 'next_run', 'created_by', 'created_at', 'updated_at']

    def validate_config(self, value):
        """验证任务配置"""
        if not value:
            raise serializers.ValidationError("任务配置不能为空")

        task_type = self.initial_data.get('task_type')
        if task_type == 'http_suite':
            if 'suite_id' not in value:
                raise serializers.ValidationError("HTTP测试套件任务必须指定 suite_id")
        return value


class ScheduledTaskCreateSerializer(serializers.ModelSerializer):
    """定时任务创建序列化器"""

    class Meta:
        model = ScheduledTask
        fields = ['name', 'task_type', 'cron_expression', 'is_active', 'config']

    def create(self, validated_data):
        # 计算下次执行时间
        from .tasks import calculate_next_run
        validated_data['next_run'] = calculate_next_run(validated_data['cron_expression'])
        return super().create(validated_data)


class CICDTokenSerializer(serializers.ModelSerializer):
    """CI/CD令牌序列化器"""

    project_name = serializers.CharField(source='project.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    token = serializers.CharField(write_only=True, required=False, help_text='创建时传入的原始token')

    class Meta:
        model = CICDToken
        fields = [
            'id', 'project_name', 'name', 'token_prefix', 'token',
            'is_active', 'expires_at', 'last_used_at', 'created_by', 'created_by_name',
            'created_at',
        ]
        read_only_fields = [
            'id', 'project', 'token_hash', 'token_prefix', 'last_used_at',
            'created_by', 'created_at',
        ]
