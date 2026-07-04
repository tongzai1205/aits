from django.db import models
from django.conf import settings


class TestCase(models.Model):
    """测试用例 - 平台核心模型，支持功能/API/UI 三种类型，含评审工作流"""

    TYPE_CHOICES = (
        ('functional', '功能测试'),
        ('api', 'API测试'),
        ('ui', 'UI测试'),
        ('performance', '性能测试'),
        ('security', '安全测试'),
    )

    PRIORITY_CHOICES = (
        ('P0', 'P0-致命'),
        ('P1', 'P1-严重'),
        ('P2', 'P2-一般'),
        ('P3', 'P3-轻微'),
    )

    STATUS_CHOICES = (
        ('draft', '草稿'),
        ('pending_review', '待评审'),
        ('reviewed', '已评审'),
        ('rejected', '已驳回'),
    )

    # 基本信息
    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='test_cases',
        verbose_name='所属项目',
    )
    title = models.CharField('用例标题', max_length=300)
    case_id = models.CharField('用例编号', max_length=50, blank=True, default='')
    case_type = models.CharField('用例类型', max_length=20, choices=TYPE_CHOICES, default='functional')
    priority = models.CharField('优先级', max_length=5, choices=PRIORITY_CHOICES, default='P2')
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='draft')

    # 用例内容
    module = models.CharField('所属模块', max_length=100, blank=True, default='', help_text='如：登录模块、支付模块')
    precondition = models.TextField('前置条件', blank=True, default='')
    steps = models.TextField('测试步骤', blank=True, default='', help_text='每行一个步骤，格式：步骤序号. 操作描述')
    expected_result = models.TextField('预期结果', blank=True, default='')
    actual_result = models.TextField('实际结果', blank=True, default='')
    description = models.TextField('用例描述', blank=True, default='')

    # 标签与分类
    tags = models.JSONField('标签', default=list, blank=True, help_text='如: ["回归", "冒烟"]')

    # 来源追踪
    source = models.CharField(
        '来源', max_length=20, default='manual',
        choices=[('manual', '手动创建'), ('import', '导入'), ('ai', 'AI生成')],
    )
    ai_config = models.ForeignKey(
        'ai_core.AIModelConfig',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='generated_test_cases',
        verbose_name='AI生成配置',
    )

    # 评审信息
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='reviewed_test_cases',
        verbose_name='评审人',
    )
    review_comment = models.TextField('评审意见', blank=True, default='')
    reviewed_at = models.DateTimeField('评审时间', null=True, blank=True)

    # 关联人员
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_test_cases',
        verbose_name='创建人',
    )

    # 时间戳
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'test_cases'
        verbose_name = '测试用例'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['project', 'status']),
            models.Index(fields=['project', 'case_type']),
            models.Index(fields=['project', 'priority']),
        ]

    def __str__(self):
        return f'{self.case_id or self.title}'


class TestCaseReview(models.Model):
    """测试用例评审记录"""

    REVIEW_STATUS_CHOICES = (
        ('approved', '通过'),
        ('rejected', '驳回'),
        ('needs_revision', '需修改'),
    )

    test_case = models.ForeignKey(
        TestCase,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='测试用例',
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='test_case_reviews',
        verbose_name='评审人',
    )
    status = models.CharField('评审结果', max_length=20, choices=REVIEW_STATUS_CHOICES)
    comment = models.TextField('评审意见', blank=True, default='')
    created_at = models.DateTimeField('评审时间', auto_now_add=True)

    class Meta:
        db_table = 'test_case_reviews'
        verbose_name = '用例评审记录'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.test_case} - {self.get_status_display()} by {self.reviewer}'
