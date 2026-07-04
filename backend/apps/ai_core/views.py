import time
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import AIModelConfig, AITaskLog
from .serializers import (
    AIModelConfigSerializer, AIModelConfigListSerializer,
    AITaskLogSerializer, AITestRequestSerializer,
)
from .services.adapter import get_adapter, test_adapter_connection
from .services.providers import get_all_providers, get_provider_models, get_provider
from .tasks import run_ai_task


class ProviderRegistryView(APIView):
    """GET /api/v1/ai/providers/ - Return all supported providers and their presets."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        providers = get_all_providers()
        return Response({'data': providers})


class ProviderModelsView(APIView):
    """GET /api/v1/ai/providers/{provider_id}/models/ - Return recommended models for a provider."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, provider_id):
        models = get_provider_models(provider_id)
        provider = get_provider(provider_id)
        if not provider:
            return Response(
                {'message': f'供应商 {provider_id} 不存在'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response({
            'data': {
                'provider': provider['id'],
                'name': provider['name'],
                'base_url': provider['base_url'],
                'adapter_type': provider['adapter_type'],
                'models': models,
                'docs_url': provider['docs_url'],
            }
        })


class TestConnectionView(APIView):
    """POST /api/v1/ai/test-connection/ - Test LLM connection without saving config."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        provider = request.data.get('provider')
        model_name = request.data.get('model_name')
        api_key = request.data.get('api_key')
        api_base_url = request.data.get('api_base_url')

        if not all([provider, model_name, api_key]):
            return Response(
                {'message': 'provider, model_name, api_key 均为必填项'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = test_adapter_connection(
            provider=provider,
            model_name=model_name,
            api_key=api_key,
            api_base_url=api_base_url,
        )

        if result['success']:
            return Response({'message': result['message'], 'data': result})
        else:
            return Response(
                {'message': result['message'], 'data': result},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AIModelConfigViewSet(viewsets.ModelViewSet):
    """CRUD for AI model configurations."""

    queryset = AIModelConfig.objects.all()

    def get_serializer_class(self):
        if self.action == 'list':
            return AIModelConfigListSerializer
        return AIModelConfigSerializer


class AITaskLogViewSet(viewsets.ReadOnlyModelViewSet):
    """List/retrieve only (read-only logs)."""

    queryset = AITaskLog.objects.all()
    serializer_class = AITaskLogSerializer


class AITestView(viewsets.ViewSet):
    """POST endpoint that takes model_config_id + prompt, calls adapter, returns result."""

    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['post'], url_path='generate')
    def generate(self, request):
        serializer = AITestRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        model_config_id = serializer.validated_data['model_config_id']
        prompt = serializer.validated_data['prompt']
        task_type = serializer.validated_data['task_type']
        async_mode = serializer.validated_data.get('async_mode', False)

        try:
            model_config = AIModelConfig.objects.get(id=model_config_id, is_active=True)
        except AIModelConfig.DoesNotExist:
            return Response(
                {'message': '模型配置不存在或未启用'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Create task log
        task_log = AITaskLog.objects.create(
            model_config=model_config,
            task_type=task_type,
            input_text=prompt,
            status='pending',
        )

        if async_mode:
            # Dispatch to Celery for async execution
            run_ai_task.delay(task_log.id)
            return Response({
                'message': '任务已提交，请稍后查看结果',
                'data': {'task_log_id': task_log.id, 'status': 'pending'},
            }, status=status.HTTP_202_ACCEPTED)

        # Synchronous execution
        start_time = time.time()
        try:
            task_log.status = 'running'
            task_log.save()

            adapter = get_adapter(model_config)
            result = adapter.generate(prompt)

            duration = time.time() - start_time
            task_log.output_text = result
            task_log.status = 'completed'
            task_log.duration = duration
            task_log.save()

            return Response({
                'message': '生成成功',
                'data': AITaskLogSerializer(task_log).data,
            })
        except Exception as e:
            duration = time.time() - start_time
            task_log.status = 'failed'
            task_log.error_message = str(e)
            task_log.duration = duration
            task_log.save()

            return Response({
                'message': '生成失败',
                'data': AITaskLogSerializer(task_log).data,
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
