import time
from celery import shared_task
from .models import AIModelConfig, AITaskLog
from .services.adapter import get_adapter

# Errors that indicate permanent failure (should NOT retry)
PERMANENT_ERROR_KEYWORDS = [
    'api_key', 'api key', 'authentication', 'authorization', '401', '403',
    'invalid_api_key', 'incorrect api', 'permission denied',
    'model not found', 'does not exist', 'not available',
]


def _is_transient_error(error_msg: str) -> bool:
    """Check if an error is transient (worth retrying) or permanent."""
    error_lower = error_msg.lower()
    return not any(kw in error_lower for kw in PERMANENT_ERROR_KEYWORDS)


@shared_task(bind=True, max_retries=3)
def run_ai_task(self, task_log_id: int):
    """Load config, run adapter, update log with result."""
    start_time = None
    try:
        task_log = AITaskLog.objects.get(id=task_log_id)
    except AITaskLog.DoesNotExist:
        return {'error': f'Task log {task_log_id} not found'}

    try:
        model_config = task_log.model_config
        if not model_config or not model_config.is_active:
            task_log.status = 'failed'
            task_log.error_message = '模型配置不存在或未启用'
            task_log.save()
            return {'error': 'Model config not available'}

        task_log.status = 'running'
        task_log.save()

        start_time = time.time()
        adapter = get_adapter(model_config)
        result = adapter.generate(task_log.input_text)
        duration = time.time() - start_time

        task_log.output_text = result
        task_log.status = 'completed'
        task_log.duration = duration
        task_log.save()

        return {
            'task_log_id': task_log_id,
            'status': 'completed',
            'duration': duration,
        }

    except Exception as exc:
        duration = time.time() - start_time if start_time is not None else None
        error_msg = str(exc)

        task_log.status = 'failed'
        task_log.error_message = error_msg
        if duration is not None:
            task_log.duration = duration
        task_log.save()

        # Only retry on transient errors (network timeouts, rate limits, etc.)
        if _is_transient_error(error_msg) and self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=60)

        return {
            'task_log_id': task_log_id,
            'status': 'failed',
            'error': error_msg,
        }
