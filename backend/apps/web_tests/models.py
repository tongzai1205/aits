from django.db import models
from django.conf import settings


class WebTestSuite(models.Model):
    """Web/UI 测试套件 - 支持 AI 自动生成 UI 测试代码"""

    CODE_LANGUAGE_CHOICES = (
        ('python_playwright', 'Python (Playwright)'),
        ('python_selenium', 'Python (Selenium)'),
        ('javascript_playwright', 'JavaScript (Playwright)'),
        ('javascript_cypress', 'JavaScript (Cypress)'),
    )

    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='web_test_suites',
        verbose_name='项目',
    )
    name = models.CharField('测试套件名称', max_length=200)
    description = models.TextField('描述', blank=True, null=True)

    # 页面信息
    page_url = models.URLField('页面URL', blank=True, null=True, help_text='待测试页面的完整URL')
    page_description = models.TextField(
        '页面描述/业务需求', blank=True, null=True,
        help_text='描述页面功能和需要测试的业务场景，如：测试用户注册完整流程',
    )

    # AI 生成相关
    model_config = models.ForeignKey(
        'ai_core.AIModelConfig',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='web_test_suites',
        verbose_name='AI模型',
    )
    test_scenarios = models.JSONField(
        '测试场景', default=list, blank=True,
        help_text='测试场景列表: normal(正常流程), exception(异常处理), boundary(边界条件)',
    )
    code_language = models.CharField(
        '代码语言', max_length=30, choices=CODE_LANGUAGE_CHOICES,
        default='python_playwright',
    )
    generated_code = models.TextField('生成的测试代码', blank=True, null=True)
    ai_prompt = models.TextField('AI提示词', blank=True, null=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='web_test_suites',
        verbose_name='创建者',
    )
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'web_test_suites'
        verbose_name = 'Web测试套件'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class WebTestCase(models.Model):
    BROWSER_CHOICES = (
        ('chrome', 'Chrome'),
        ('firefox', 'Firefox'),
    )

    PRIORITY_CHOICES = (
        ('P0', 'P0-阻塞'),
        ('P1', 'P1-严重'),
        ('P2', 'P2-一般'),
        ('P3', 'P3-轻微'),
    )

    suite = models.ForeignKey(
        WebTestSuite,
        on_delete=models.CASCADE,
        related_name='test_cases',
        verbose_name='测试套件',
    )
    name = models.CharField('测试用例名称', max_length=300)
    url = models.URLField('测试URL', blank=True, null=True)
    steps = models.JSONField('测试步骤', default=list)
    selectors = models.JSONField('元素定位器', default=dict, blank=True)
    expected_result = models.TextField('预期结果', blank=True, null=True)
    assertions = models.JSONField('断言列表', default=list, blank=True)
    browser = models.CharField('浏览器', max_length=20, choices=BROWSER_CHOICES, default='chrome')
    priority = models.CharField('优先级', max_length=5, choices=PRIORITY_CHOICES, default='P2')

    class Meta:
        db_table = 'web_test_cases'
        verbose_name = 'Web测试用例'
        verbose_name_plural = verbose_name
        ordering = ['priority', 'name']

    def __str__(self):
        return self.name


class WebTestRun(models.Model):
    STATUS_CHOICES = (
        ('pending', '等待中'),
        ('running', '运行中'),
        ('passed', '通过'),
        ('failed', '失败'),
        ('error', '错误'),
    )

    case = models.ForeignKey(
        WebTestCase,
        on_delete=models.CASCADE,
        related_name='test_runs',
        verbose_name='测试用例',
    )
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='pending')
    screenshots = models.JSONField('截图', default=list, blank=True)
    duration = models.FloatField('执行时长(秒)', null=True, blank=True)
    executed_at = models.DateTimeField('执行时间', auto_now_add=True)

    class Meta:
        db_table = 'web_test_runs'
        verbose_name = 'Web测试执行记录'
        verbose_name_plural = verbose_name
        ordering = ['-executed_at']

    def __str__(self):
        return f'{self.case.name} - {self.get_status_display()}'
