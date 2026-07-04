# Generated manually

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('projects', '0002_initial'),
        ('scheduled_tasks', '0002_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # Add created_at and updated_at to ScheduledTask
        migrations.AddField(
            model_name='scheduledtask',
            name='created_at',
            field=models.DateTimeField(auto_now_add=True, verbose_name='创建时间', default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='scheduledtask',
            name='updated_at',
            field=models.DateTimeField(auto_now=True, verbose_name='更新时间'),
        ),
        # Update task_type choices
        migrations.AlterField(
            model_name='scheduledtask',
            name='task_type',
            field=models.CharField(choices=[('http_suite', 'HTTP测试套件'), ('web_test', 'Web测试'), ('ai_task', 'AI任务')], max_length=20, verbose_name='任务类型'),
        ),
        # Create CICDToken model
        migrations.CreateModel(
            name='CICDToken',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200, verbose_name='令牌名称')),
                ('token_hash', models.CharField(max_length=64, unique=True, verbose_name='令牌哈希')),
                ('token_prefix', models.CharField(help_text='用于显示识别', max_length=8, verbose_name='令牌前缀')),
                ('is_active', models.BooleanField(default=True, verbose_name='是否启用')),
                ('expires_at', models.DateTimeField(blank=True, null=True, verbose_name='过期时间')),
                ('last_used_at', models.DateTimeField(blank=True, null=True, verbose_name='最后使用时间')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('project', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='cicd_tokens', to='projects.project', verbose_name='项目')),
                ('created_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='cicd_tokens', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'CI/CD令牌',
                'verbose_name_plural': 'CI/CD令牌',
                'db_table': 'cicd_tokens',
            },
        ),
    ]
