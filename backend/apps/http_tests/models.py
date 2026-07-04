from django.db import models
from django.conf import settings


class HttpCollection(models.Model):
    """API 集合 — Postman 风格的顶层分组，包含文件夹和请求的树形结构"""

    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='http_collections',
        verbose_name='项目',
    )
    name = models.CharField('集合名称', max_length=200)
    description = models.TextField('描述', blank=True, default='')
    base_url = models.CharField(
        '基础URL', max_length=500, blank=True, default='',
        help_text='集合默认基础地址，请求URL可相对此路径',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='http_collections',
        verbose_name='创建者',
    )
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'http_collections'
        verbose_name = 'HTTP集合'
        verbose_name_plural = verbose_name
        ordering = ['-updated_at']

    def __str__(self):
        return self.name


class HttpFolder(models.Model):
    """文件夹 — 支持无限层级嵌套"""

    collection = models.ForeignKey(
        HttpCollection,
        on_delete=models.CASCADE,
        related_name='folders',
        verbose_name='集合',
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='父文件夹',
    )
    name = models.CharField('文件夹名称', max_length=200)
    sort_order = models.IntegerField('排序', default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'http_folders'
        verbose_name = 'HTTP文件夹'
        verbose_name_plural = verbose_name
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name


class HttpRequest(models.Model):
    """HTTP 请求 — 单个 API 请求的完整定义"""

    METHOD_CHOICES = (
        ('GET', 'GET'),
        ('POST', 'POST'),
        ('PUT', 'PUT'),
        ('DELETE', 'DELETE'),
        ('PATCH', 'PATCH'),
        ('HEAD', 'HEAD'),
        ('OPTIONS', 'OPTIONS'),
    )

    BODY_TYPE_CHOICES = (
        ('none', '无'),
        ('form_data', 'form-data'),
        ('x_www_form_urlencoded', 'x-www-form-urlencoded'),
        ('json', 'JSON'),
        ('raw', 'Raw'),
        ('binary', 'Binary'),
    )

    AUTH_TYPE_CHOICES = (
        ('none', '无'),
        ('bearer', 'Bearer Token'),
        ('basic', 'Basic Auth'),
        ('api_key', 'API Key'),
    )

    collection = models.ForeignKey(
        HttpCollection,
        on_delete=models.CASCADE,
        related_name='requests',
        verbose_name='集合',
    )
    folder = models.ForeignKey(
        HttpFolder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='requests',
        verbose_name='文件夹',
    )
    name = models.CharField('请求名称', max_length=300)
    method = models.CharField('请求方法', max_length=10, choices=METHOD_CHOICES, default='GET')
    url = models.CharField('请求URL', max_length=2000)
    description = models.TextField('描述', blank=True, default='')

    # 请求参数
    query_params = models.JSONField('Query参数', default=list, blank=True,
                                     help_text='[{"key":"name","value":"val","enabled":true,"description":""}]')
    headers = models.JSONField('请求头', default=list, blank=True,
                                help_text='[{"key":"Content-Type","value":"application/json","enabled":true}]')

    # 请求体
    body_type = models.CharField('Body类型', max_length=30, choices=BODY_TYPE_CHOICES, default='none')
    body_content = models.TextField('Body内容', blank=True, default='',
                                     help_text='JSON/Raw 文本内容')
    body_form_data = models.JSONField('FormData', default=list, blank=True,
                                       help_text='[{"key":"file","value":"","type":"file","enabled":true}]')

    # 认证
    auth_type = models.CharField('认证类型', max_length=20, choices=AUTH_TYPE_CHOICES, default='none')
    auth_config = models.JSONField('认证配置', default=dict, blank=True,
                                    help_text='{"token":"xxx"} 或 {"username":"x","password":"y"} 或 {"key":"x","value":"y","in":"header"}')

    # 排序
    sort_order = models.IntegerField('排序', default=0)

    # 元数据
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='http_requests',
        verbose_name='创建者',
    )
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'http_requests'
        verbose_name = 'HTTP请求'
        verbose_name_plural = verbose_name
        ordering = ['sort_order', 'name']

    def __str__(self):
        return f'{self.method} {self.name}'


class HttpEnvironment(models.Model):
    """环境变量 — 支持全局(项目级)和集合级两套变量体系"""

    SCOPE_CHOICES = (
        ('global', '全局变量'),
        ('collection', '集合变量'),
    )

    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='http_environments',
        verbose_name='项目',
    )
    collection = models.ForeignKey(
        HttpCollection,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='environments',
        verbose_name='集合',
        help_text='集合级变量需关联集合',
    )
    name = models.CharField('环境名称', max_length=100,
                            help_text='如: 开发环境、测试环境、生产环境')
    scope = models.CharField('变量范围', max_length=20, choices=SCOPE_CHOICES, default='global')
    variables = models.JSONField(
        '变量列表',
        default=list,
        blank=True,
        help_text='[{"key":"base_url","value":"http://localhost:8000","enabled":true,"description":""}]',
    )
    is_active = models.BooleanField('当前激活', default=False,
                                     help_text='同一scope+collection下只能有一个激活环境')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='http_environments',
        verbose_name='创建者',
    )
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'http_environments'
        verbose_name = 'HTTP环境变量'
        verbose_name_plural = verbose_name
        ordering = ['-is_active', 'name']

    def __str__(self):
        scope_label = self.get_scope_display()
        return f'{self.name} ({scope_label})'


class HttpTestSuite(models.Model):
    """测试套件 — 编排多个请求的批量执行"""

    collection = models.ForeignKey(
        HttpCollection,
        on_delete=models.CASCADE,
        related_name='test_suites',
        verbose_name='集合',
    )
    name = models.CharField('套件名称', max_length=200)
    description = models.TextField('描述', blank=True, default='')
    environment = models.ForeignKey(
        HttpEnvironment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='test_suites',
        verbose_name='执行环境',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='http_test_suites',
        verbose_name='创建者',
    )
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'http_test_suites'
        verbose_name = 'HTTP测试套件'
        verbose_name_plural = verbose_name
        ordering = ['-updated_at']

    def __str__(self):
        return self.name


class HttpSuiteStep(models.Model):
    """套件步骤 — 测试套件中的单个执行步骤"""

    STATUS_CHOICES = (
        ('pending', '等待'),
        ('running', '运行中'),
        ('passed', '通过'),
        ('failed', '失败'),
        ('skipped', '跳过'),
    )

    suite = models.ForeignKey(
        HttpTestSuite,
        on_delete=models.CASCADE,
        related_name='steps',
        verbose_name='测试套件',
    )
    request = models.ForeignKey(
        HttpRequest,
        on_delete=models.CASCADE,
        related_name='suite_steps',
        verbose_name='关联请求',
    )
    order = models.IntegerField('执行顺序', default=0)
    name = models.CharField('步骤名称', max_length=300, blank=True, default='',
                             help_text='留空则使用请求名称')
    assertions = models.JSONField(
        '断言规则',
        default=list,
        blank=True,
        help_text='[{"type":"status_code","expected":200},{"type":"json_path","path":"$.code","expected":0},{"type":"response_time","operator":"<","value":1000}]',
    )
    enabled = models.BooleanField('启用', default=True)

    class Meta:
        db_table = 'http_suite_steps'
        verbose_name = '套件步骤'
        verbose_name_plural = verbose_name
        ordering = ['order']

    def __str__(self):
        return f'#{self.order} {self.name or self.request.name}'


class HttpTestRun(models.Model):
    """测试执行 — 一次套件批量执行的整体记录"""

    STATUS_CHOICES = (
        ('pending', '等待中'),
        ('running', '运行中'),
        ('passed', '全部通过'),
        ('failed', '存在失败'),
        ('error', '执行错误'),
    )

    suite = models.ForeignKey(
        HttpTestSuite,
        on_delete=models.CASCADE,
        related_name='test_runs',
        verbose_name='测试套件',
    )
    environment = models.ForeignKey(
        HttpEnvironment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='test_runs',
        verbose_name='执行环境',
    )
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='pending')
    total_count = models.IntegerField('总请求数', default=0)
    passed_count = models.IntegerField('通过数', default=0)
    failed_count = models.IntegerField('失败数', default=0)
    error_count = models.IntegerField('错误数', default=0)
    total_duration = models.FloatField('总耗时(秒)', default=0)
    triggered_by = models.CharField('触发方式', max_length=20, default='manual',
                                      help_text='manual / scheduled')
    executed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='http_test_runs',
        verbose_name='执行人',
    )
    started_at = models.DateTimeField('开始时间', null=True, blank=True)
    finished_at = models.DateTimeField('结束时间', null=True, blank=True)

    class Meta:
        db_table = 'http_test_runs'
        verbose_name = 'HTTP测试执行'
        verbose_name_plural = verbose_name
        ordering = ['-started_at']

    def __str__(self):
        return f'{self.suite.name} - {self.get_status_display()}'


class HttpStepResult(models.Model):
    """步骤结果 — 套件执行中单个请求的结果"""

    STATUS_CHOICES = (
        ('pending', '等待'),
        ('running', '运行中'),
        ('passed', '通过'),
        ('failed', '失败'),
        ('error', '错误'),
        ('skipped', '跳过'),
    )

    test_run = models.ForeignKey(
        HttpTestRun,
        on_delete=models.CASCADE,
        related_name='step_results',
        verbose_name='测试执行',
    )
    step = models.ForeignKey(
        HttpSuiteStep,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='results',
        verbose_name='套件步骤',
    )
    request = models.ForeignKey(
        HttpRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='step_results',
        verbose_name='HTTP请求',
    )
    order = models.IntegerField('执行顺序', default=0)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='pending')

    # 请求快照
    request_method = models.CharField('请求方法', max_length=10, blank=True, default='')
    request_url = models.CharField('请求URL', max_length=2000, blank=True, default='')
    request_headers = models.JSONField('请求头', default=dict, blank=True)
    request_body = models.TextField('请求体', blank=True, default='')

    # 响应
    response_status_code = models.IntegerField('响应状态码', null=True, blank=True)
    response_headers = models.JSONField('响应头', default=dict, blank=True)
    response_body = models.TextField('响应体', blank=True, default='')
    response_time = models.FloatField('响应时间(秒)', null=True, blank=True)
    response_size = models.IntegerField('响应大小(字节)', null=True, blank=True)

    # 断言结果
    assertion_results = models.JSONField(
        '断言结果',
        default=list,
        blank=True,
        help_text='[{"type":"status_code","expected":200,"actual":200,"passed":true}]',
    )
    error_message = models.TextField('错误信息', blank=True, default='')
    executed_at = models.DateTimeField('执行时间', auto_now_add=True)

    class Meta:
        db_table = 'http_step_results'
        verbose_name = 'HTTP步骤结果'
        verbose_name_plural = verbose_name
        ordering = ['order']

    def __str__(self):
        return f'#{self.order} {self.get_status_display()}'


class HttpRequestHistory(models.Model):
    """请求历史 — 记录每次手动发送请求的完整快照"""

    request = models.ForeignKey(
        HttpRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='history',
        verbose_name='关联请求',
    )
    collection = models.ForeignKey(
        HttpCollection,
        on_delete=models.CASCADE,
        related_name='request_history',
        verbose_name='集合',
    )
    method = models.CharField('请求方法', max_length=10)
    url = models.CharField('请求URL', max_length=2000)
    request_headers = models.JSONField('请求头', default=dict, blank=True)
    request_body = models.TextField('请求体', blank=True, default='')
    response_status_code = models.IntegerField('响应状态码', null=True, blank=True)
    response_headers = models.JSONField('响应头', default=dict, blank=True)
    response_body = models.TextField('响应体', blank=True, default='')
    response_time = models.FloatField('响应时间(秒)', null=True, blank=True)
    response_size = models.IntegerField('响应大小(字节)', null=True, blank=True)
    executed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='http_request_history',
        verbose_name='执行人',
    )
    executed_at = models.DateTimeField('执行时间', auto_now_add=True)

    class Meta:
        db_table = 'http_request_history'
        verbose_name = 'HTTP请求历史'
        verbose_name_plural = verbose_name
        ordering = ['-executed_at']

    def __str__(self):
        return f'{self.method} {self.url} - {self.response_status_code}'


class HttpTestReport(models.Model):
    """测试报告 — Allure 格式测试报告记录"""

    STATUS_CHOICES = (
        ('generating', '生成中'),
        ('completed', '已完成'),
        ('failed', '生成失败'),
    )

    test_run = models.OneToOneField(
        HttpTestRun,
        on_delete=models.CASCADE,
        related_name='report',
        verbose_name='测试执行',
    )
    title = models.CharField('报告标题', max_length=300)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='generating')
    report_path = models.CharField('报告路径', max_length=500, blank=True, default='')
    summary = models.JSONField('报告摘要', default=dict, blank=True)
    generated_at = models.DateTimeField('生成时间', auto_now_add=True)

    class Meta:
        db_table = 'http_test_reports'
        verbose_name = 'HTTP测试报告'
        verbose_name_plural = verbose_name
        ordering = ['-generated_at']

    def __str__(self):
        return self.title
