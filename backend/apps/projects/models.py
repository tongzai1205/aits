from django.db import models
from django.conf import settings


class Project(models.Model):
    STATUS_CHOICES = (
        ('active', '活跃'),
        ('archived', '已归档'),
    )

    name = models.CharField('项目名称', max_length=200)
    description = models.TextField('项目描述', blank=True, null=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='owned_projects',
        verbose_name='所有者',
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through='ProjectMember',
        related_name='joined_projects',
        verbose_name='成员',
    )
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'projects'
        verbose_name = '项目'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class Environment(models.Model):
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='environments',
        verbose_name='项目',
    )
    name = models.CharField('环境名称', max_length=50, help_text='如: dev/staging/prod')
    base_url = models.URLField('基础URL', max_length=500)
    variables = models.JSONField('环境变量', default=dict, blank=True)
    description = models.TextField('描述', blank=True, null=True)

    class Meta:
        db_table = 'environments'
        verbose_name = '环境配置'
        verbose_name_plural = verbose_name
        unique_together = ['project', 'name']

    def __str__(self):
        return f'{self.project.name} - {self.name}'


class ProjectMember(models.Model):
    ROLE_CHOICES = (
        ('owner', '所有者'),
        ('admin', '管理员'),
        ('member', '成员'),
        ('viewer', '查看者'),
    )

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='project_members',
        verbose_name='项目',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='project_memberships',
        verbose_name='用户',
    )
    role = models.CharField('角色', max_length=20, choices=ROLE_CHOICES, default='member')
    joined_at = models.DateTimeField('加入时间', auto_now_add=True)

    class Meta:
        db_table = 'project_members'
        verbose_name = '项目成员'
        verbose_name_plural = verbose_name
        unique_together = ['project', 'user']

    def __str__(self):
        return f'{self.project.name} - {self.user.username} ({self.role})'
