from django.db import models
from .services.providers import get_provider_choices


class AIModelConfig(models.Model):
    name = models.CharField('配置名称', max_length=200)
    provider = models.CharField(
        '提供商', max_length=50,
        help_text='选择AI服务提供商，支持18+主流供应商',
    )
    model_name = models.CharField('模型名称', max_length=200, help_text='如 gpt-4o, qwen-max, deepseek-chat')
    api_key = models.CharField('API密钥', max_length=500)
    api_base_url = models.URLField(
        'API基础URL', max_length=500, blank=True, null=True,
        help_text='留空使用供应商默认地址，自定义时必填',
    )
    max_tokens = models.IntegerField('最大Token数', default=4096)
    temperature = models.FloatField('Temperature', default=0.7, help_text='0-2，越低越确定，越高越有创造性')
    top_p = models.FloatField('Top P', default=1.0, help_text='核采样参数，0-1')
    is_active = models.BooleanField('是否启用', default=True)
    description = models.TextField('描述', blank=True, null=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'ai_model_configs'
        verbose_name = 'AI模型配置'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.name} ({self.provider}/{self.model_name})'


class AITaskLog(models.Model):
    TASK_TYPE_CHOICES = (
        ('test_generation', '测试用例生成'),
        ('code_analysis', '代码分析'),
        ('bug_analysis', '缺陷分析'),
        ('custom', '自定义'),
    )

    STATUS_CHOICES = (
        ('pending', '等待中'),
        ('running', '运行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    )

    model_config = models.ForeignKey(
        AIModelConfig,
        on_delete=models.SET_NULL,
        null=True,
        related_name='task_logs',
        verbose_name='模型配置',
    )
    task_type = models.CharField('任务类型', max_length=50, choices=TASK_TYPE_CHOICES)
    input_text = models.TextField('输入内容')
    output_text = models.TextField('输出内容', blank=True, null=True)
    token_usage = models.JSONField('Token用量', default=dict, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='pending')
    error_message = models.TextField('错误信息', blank=True, null=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    duration = models.FloatField('执行时长(秒)', null=True, blank=True)

    class Meta:
        db_table = 'ai_task_logs'
        verbose_name = 'AI任务日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_task_type_display()} - {self.get_status_display()}'
