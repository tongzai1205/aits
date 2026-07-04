from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', '管理员'),
        ('tester', '测试工程师'),
        ('developer', '开发工程师'),
        ('viewer', '查看者'),
    )

    phone = models.CharField('手机号', max_length=20, blank=True, null=True)
    avatar = models.ImageField('头像', upload_to='avatars/', blank=True, null=True)
    role = models.CharField('角色', max_length=20, choices=ROLE_CHOICES, default='tester')
    department = models.CharField('部门', max_length=100, blank=True, null=True)
    bio = models.TextField('个人简介', blank=True, null=True)

    class Meta:
        db_table = 'users'
        verbose_name = '用户'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.username
