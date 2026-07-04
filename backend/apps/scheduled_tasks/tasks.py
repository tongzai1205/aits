import logging
from datetime import datetime

from celery import shared_task
from django.utils import timezone
from croniter import croniter

logger = logging.getLogger(__name__)


def calculate_next_run(cron_expression):
    """计算下次执行时间"""
    try:
        cron = croniter(cron_expression, timezone.now())
        return cron.get_next(datetime)
    except Exception as e:
        logger.error(f"计算下次执行时间失败: {e}")
        return None


@shared_task(bind=True, max_retries=3)
def execute_scheduled_task(self, task_id):
    """执行定时任务"""
    from .models import ScheduledTask
    from apps.http_tests.models import HttpTestSuite, HttpEnvironment, HttpTestRun
    from apps.http_tests.services import execute_test_suite

    try:
        task = ScheduledTask.objects.select_related('project', 'created_by').get(id=task_id)
    except ScheduledTask.DoesNotExist:
        logger.error(f"定时任务不存在: {task_id}")
        return

    if task.task_type != 'http_suite':
        logger.error(f"不支持的任务类型: {task.task_type}")
        return

    # 获取套件ID和环境ID
    suite_id = task.config.get('suite_id')
    environment_id = task.config.get('environment_id')

    if not suite_id:
        logger.error(f"定时任务缺少suite_id: {task_id}")
        return

    try:
        suite = HttpTestSuite.objects.get(id=suite_id)
    except HttpTestSuite.DoesNotExist:
        logger.error(f"测试套件不存在: {suite_id}")
        return

    environment = None
    if environment_id:
        try:
            environment = HttpEnvironment.objects.get(id=environment_id)
        except HttpEnvironment.DoesNotExist:
            logger.warning(f"环境变量不存在: {environment_id}，使用默认环境")

    # 更新任务状态
    task.last_run = timezone.now()
    task.next_run = calculate_next_run(task.cron_expression)
    task.save(update_fields=['last_run', 'next_run'])

    # 执行测试套件
    try:
        test_run = execute_test_suite(
            test_suite=suite,
            environment=environment,
            user=task.created_by,
            triggered_by='scheduled'
        )

        logger.info(f"定时任务执行完成: {task.name}, 测试执行ID: {test_run.id}")

        # 自动生成JUnit XML（供CI/CD使用）
        from .services import generate_junit_xml
        junit_xml = generate_junit_xml(test_run)
        logger.info(f"JUnit XML已生成，长度: {len(junit_xml)}")

        # 尝试生成Allure报告（如果allure命令可用）
        try:
            generate_allure_report_task.delay(test_run.id)
        except Exception as e:
            logger.warning(f"Allure报告生成任务启动失败: {e}")

    except Exception as e:
        logger.error(f"定时任务执行失败: {task.name}, 错误: {e}")
        raise self.retry(exc=e, countdown=60)


@shared_task(bind=True)
def generate_allure_report_task(self, test_run_id):
    """生成Allure报告"""
    from apps.http_tests.models import HttpTestRun, HttpTestReport
    from .services import generate_allure_report

    try:
        test_run = HttpTestRun.objects.get(id=test_run_id)
    except HttpTestRun.DoesNotExist:
        logger.error(f"测试执行记录不存在: {test_run_id}")
        return

    # 创建报告记录
    report = HttpTestReport.objects.create(
        test_run=test_run,
        title=f'{test_run.suite.name} - Allure报告',
        status='generating',
    )

    try:
        report_path = generate_allure_report(test_run)

        report.status = 'completed'
        report.report_path = report_path
        report.summary = {
            'total': test_run.total_count,
            'passed': test_run.passed_count,
            'failed': test_run.failed_count,
            'error': test_run.error_count,
            'duration': test_run.total_duration,
        }
        report.save()

        logger.info(f"Allure报告生成完成: {report_path}")

    except Exception as e:
        logger.error(f"Allure报告生成失败: {e}")
        report.status = 'failed'
        report.save()


@shared_task
def check_scheduled_tasks():
    """检查并执行到期的定时任务（由celery-beat定期调用）"""
    from .models import ScheduledTask

    now = timezone.now()
    due_tasks = ScheduledTask.objects.filter(
        is_active=True,
        next_run__lte=now,
    ).select_related('project', 'created_by')

    for task in due_tasks:
        logger.info(f"触发到期定时任务: {task.name}")
        execute_scheduled_task.delay(task.id)
