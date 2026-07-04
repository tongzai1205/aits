import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

app = Celery('aits')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

app.conf.update(
    timezone='Asia/Shanghai',
    broker_url=os.environ.get('CELERY_BROKER_URL', 'redis://redis:6379/0'),
    result_backend=os.environ.get('CELERY_RESULT_BACKEND', 'redis://redis:6379/0'),
)

# 定时任务调度配置
app.conf.beat_schedule = {
    'check-scheduled-tasks': {
        'task': 'apps.scheduled_tasks.tasks.check_scheduled_tasks',
        'schedule': 60.0,  # 每60秒检查一次
    },
}

@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
