from django.db import models
from django.conf import settings


class ScheduledTask(models.Model):
    """定时任务 — 支持HTTP测试套件定时执行"""

    TASK_TYPE_CHOICES = (
        ('http_suite', 'HTTP测试套件'),
        ('web_test', 'Web测试'),
        ('ai_task', 'AI任务'),
    )

    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='scheduled_tasks',
        verbose_name='项目',
    )
    name = models.CharField('任务名称', max_length=200)
    task_type = models.CharField('任务类型', max_length=20, choices=TASK_TYPE_CHOICES)
    cron_expression = models.CharField('Cron表达式', max_length=100)
    is_active = models.BooleanField('是否启用', default=True)
    last_run = models.DateTimeField('上次执行时间', null=True, blank=True)
    next_run = models.DateTimeField('下次执行时间', null=True, blank=True)
    config = models.JSONField('任务配置', default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='scheduled_tasks',
        verbose_name='创建者',
    )
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'scheduled_tasks'
        verbose_name = '定时任务'
        verbose_name_plural = verbose_name
        ordering = ['-is_active', '-updated_at']

    def __str__(self):
        return f'{self.name} ({self.get_task_type_display()})'


class CICDToken(models.Model):
    """CI/CD集成令牌 — 用于Jenkins等外部系统触发测试"""

    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='cicd_tokens',
        verbose_name='项目',
    )
    name = models.CharField('令牌名称', max_length=200)
    token_hash = models.CharField('令牌哈希', max_length=64, unique=True)
    token_prefix = models.CharField('令牌前缀', max_length=8, help_text='用于显示识别')
    is_active = models.BooleanField('是否启用', default=True)
    expires_at = models.DateTimeField('过期时间', null=True, blank=True)
    last_used_at = models.DateTimeField('最后使用时间', null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='cicd_tokens',
        verbose_name='创建者',
    )
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'cicd_tokens'
        verbose_name = 'CI/CD令牌'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} ({self.token_prefix}...)'
