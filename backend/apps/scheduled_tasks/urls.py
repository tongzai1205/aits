from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
# tokens must be registered first to avoid pk pattern matching 'tokens' as a detail pk
router.register('tokens', views.CICDTokenViewSet, basename='cicd-token')
router.register('', views.ScheduledTaskViewSet, basename='scheduled-task')

urlpatterns = router.urls
