from django.db import models
from django.conf import settings


class APITestSuite(models.Model):
    """API 测试套件 - 支持文档上传/手动输入 + AI 生成测试代码"""

    DOC_FORMAT_CHOICES = (
        ('openapi', 'OpenAPI/Swagger (JSON)'),
        ('openapi_yaml', 'OpenAPI/Swagger (YAML)'),
        ('postman', 'Postman Collection'),
        ('manual', '手动输入'),
    )

    CODE_LANG_CHOICES = (
        ('python_pytest', 'Python (pytest + requests)'),
        ('python_unittest', 'Python (unittest)'),
        ('javascript_jest', 'JavaScript (Jest)'),
        ('javascript_supertest', 'JavaScript (Supertest)'),
        ('curl', 'cURL'),
    )

    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='api_test_suites',
        verbose_name='项目',
    )
    name = models.CharField('测试套件名称', max_length=200)
    description = models.TextField('描述', blank=True, null=True)

    # API 文档信息
    base_url = models.CharField('基础URL', max_length=500, blank=True, default='',
                                help_text='API 基础地址，如 https://api.example.com')
    api_doc = models.TextField('API文档内容', blank=True, default='',
                               help_text='OpenAPI/Swagger/Postman 文档内容（JSON/YAML）')
    doc_format = models.CharField('文档格式', max_length=20, choices=DOC_FORMAT_CHOICES,
                                  default='manual')

    # AI 生成配置
    model_config = models.ForeignKey(
        'ai_core.AIModelConfig',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='api_test_suites',
        verbose_name='AI模型配置',
    )
    test_scenarios = models.JSONField('测试场景', default=list, blank=True,
                                      help_text='如: ["normal", "exception", "boundary"]')
    code_language = models.CharField('代码语言', max_length=30, choices=CODE_LANG_CHOICES,
                                     default='python_pytest')
    generated_code = models.TextField('生成的测试代码', blank=True, default='')
    ai_prompt = models.TextField('AI提示词', blank=True, default='',
                                 help_text='发送给AI的完整提示词（用于调试）')

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='api_test_suites',
        verbose_name='创建者',
    )
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'api_test_suites'
        verbose_name = 'API测试套件'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class APITestCase(models.Model):
    METHOD_CHOICES = (
        ('GET', 'GET'),
        ('POST', 'POST'),
        ('PUT', 'PUT'),
        ('DELETE', 'DELETE'),
        ('PATCH', 'PATCH'),
    )

    PRIORITY_CHOICES = (
        ('P0', 'P0-阻塞'),
        ('P1', 'P1-严重'),
        ('P2', 'P2-一般'),
        ('P3', 'P3-轻微'),
    )

    suite = models.ForeignKey(
        APITestSuite,
        on_delete=models.CASCADE,
        related_name='test_cases',
        verbose_name='测试套件',
    )
    name = models.CharField('测试用例名称', max_length=300)
    method = models.CharField('请求方法', max_length=10, choices=METHOD_CHOICES)
    url = models.CharField('请求URL', max_length=1000)
    headers = models.JSONField('请求头', default=dict, blank=True)
    body = models.JSONField('请求体', default=dict, blank=True)
    expected_status = models.IntegerField('预期状态码', default=200)
    assertions = models.JSONField('断言规则', default=list, blank=True)
    priority = models.CharField('优先级', max_length=5, choices=PRIORITY_CHOICES, default='P2')

    class Meta:
        db_table = 'api_test_cases'
        verbose_name = 'API测试用例'
        verbose_name_plural = verbose_name
        ordering = ['priority', 'name']

    def __str__(self):
        return f'{self.method} {self.name}'


class APITestRun(models.Model):
    STATUS_CHOICES = (
        ('pending', '等待中'),
        ('running', '运行中'),
        ('passed', '通过'),
        ('failed', '失败'),
        ('error', '错误'),
    )

    case = models.ForeignKey(
        APITestCase,
        on_delete=models.CASCADE,
        related_name='test_runs',
        verbose_name='测试用例',
    )
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='pending')
    response_code = models.IntegerField('响应状态码', null=True, blank=True)
    response_body = models.TextField('响应内容', blank=True, null=True)
    duration = models.FloatField('执行时长(秒)', null=True, blank=True)
    executed_at = models.DateTimeField('执行时间', auto_now_add=True)

    class Meta:
        db_table = 'api_test_runs'
        verbose_name = 'API测试执行记录'
        verbose_name_plural = verbose_name
        ordering = ['-executed_at']

    def __str__(self):
        return f'{self.case.name} - {self.get_status_display()}'
