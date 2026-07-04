from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import (
    AIModelConfigViewSet, AITaskLogViewSet, AITestView,
    ProviderRegistryView, ProviderModelsView, TestConnectionView,
)

router = DefaultRouter()
router.register('models', AIModelConfigViewSet, basename='ai-model-config')
router.register('logs', AITaskLogViewSet, basename='ai-task-log')
router.register('test', AITestView, basename='ai-test')

urlpatterns = [
    path('providers/', ProviderRegistryView.as_view(), name='provider-registry'),
    path('providers/<str:provider_id>/models/', ProviderModelsView.as_view(), name='provider-models'),
    path('test-connection/', TestConnectionView.as_view(), name='test-connection'),
] + router.urls
