from rest_framework import serializers
from .models import AIModelConfig, AITaskLog


class AIModelConfigSerializer(serializers.ModelSerializer):
    provider_display = serializers.SerializerMethodField()

    class Meta:
        model = AIModelConfig
        fields = [
            'id', 'name', 'provider', 'provider_display', 'model_name',
            'api_key', 'api_base_url', 'max_tokens', 'temperature', 'top_p',
            'is_active', 'description', 'created_at', 'updated_at',
        ]
        extra_kwargs = {
            'api_key': {'write_only': True, 'required': False, 'allow_blank': True},
            'created_at': {'read_only': True},
            'updated_at': {'read_only': True},
        }

    def get_provider_display(self, obj):
        from .services.providers import get_provider
        provider = get_provider(obj.provider)
        return provider['name'] if provider else obj.provider

    def validate(self, attrs):
        """On create, require api_key. On update, api_key is optional (keeps existing)."""
        if self.instance is None and not attrs.get('api_key'):
            raise serializers.ValidationError({'api_key': '创建配置时 API Key 为必填项'})
        return attrs

    def update(self, instance, validated_data):
        # If api_key not provided or is empty string on update, keep the existing one
        if not validated_data.get('api_key'):
            validated_data['api_key'] = instance.api_key
        return super().update(instance, validated_data)


class AIModelConfigListSerializer(serializers.ModelSerializer):
    provider_display = serializers.SerializerMethodField()

    class Meta:
        model = AIModelConfig
        fields = [
            'id', 'name', 'provider', 'provider_display', 'model_name',
            'max_tokens', 'temperature', 'is_active', 'description',
            'created_at',
        ]

    def get_provider_display(self, obj):
        from .services.providers import get_provider
        provider = get_provider(obj.provider)
        return provider['name'] if provider else obj.provider


class AITaskLogSerializer(serializers.ModelSerializer):
    model_config_name = serializers.CharField(
        source='model_config.name', read_only=True, default=None
    )

    class Meta:
        model = AITaskLog
        fields = [
            'id', 'model_config', 'model_config_name', 'task_type',
            'input_text', 'output_text', 'token_usage', 'status',
            'error_message', 'created_at', 'duration',
        ]
        read_only_fields = [
            'id', 'output_text', 'token_usage', 'status',
            'error_message', 'created_at', 'duration',
        ]


class AITestRequestSerializer(serializers.Serializer):
    model_config_id = serializers.IntegerField()
    prompt = serializers.CharField()
    task_type = serializers.ChoiceField(
        choices=AITaskLog.TASK_TYPE_CHOICES, default='custom'
    )
    async_mode = serializers.BooleanField(default=False)
