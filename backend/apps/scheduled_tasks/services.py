import json
import os
import shutil
import subprocess
import uuid
import logging
from xml.etree.ElementTree import Element, SubElement, tostring

from django.conf import settings

logger = logging.getLogger(__name__)


def generate_junit_xml(test_run):
    """
    生成JUnit XML格式测试报告
    用于Jenkins等CI/CD系统集成
    """
    # 根元素 testsuites
    testsuites = Element('testsuites')
    testsuites.set('name', test_run.suite.name)
    testsuites.set('tests', str(test_run.total_count))
    testsuites.set('failures', str(test_run.failed_count))
    testsuites.set('errors', str(test_run.error_count))
    testsuites.set('time', f"{test_run.total_duration:.3f}")

    # 获取步骤结果
    step_results = test_run.step_results.all().order_by('order')

    # 按请求分组（如果有多个请求）
    testsuite = SubElement(testsuites, 'testsuite')
    testsuite.set('name', test_run.suite.name)
    testsuite.set('tests', str(test_run.total_count))
    testsuite.set('failures', str(test_run.failed_count))
    testsuite.set('errors', str(test_run.error_count))
    testsuite.set('time', f"{test_run.total_duration:.3f}")

    for step_result in step_results:
        testcase = SubElement(testsuite, 'testcase')
        testcase.set('classname', f"{test_run.suite.name}.step{step_result.order}")
        testcase.set('name', f"{step_result.request_method} {step_result.request_url}")
        testcase.set('time', f"{step_result.response_time or 0:.3f}")

        # 失败用例
        if step_result.status == 'failed':
            failure = SubElement(testcase, 'failure')
            failure.set('message', f"断言失败")
            failure.set('type', 'AssertionError')

            # 构建失败详情
            details = []
            if step_result.assertion_results:
                for assertion in step_result.assertion_results:
                    if not assertion.get('passed', True):
                        details.append(f"期望: {assertion.get('expected')}, 实际: {assertion.get('actual')}")

            failure.text = '\n'.join(details) if details else '测试失败'

        # 错误用例
        elif step_result.status == 'error':
            error = SubElement(testcase, 'error')
            error.set('message', step_result.error_message or '执行错误')
            error.set('type', 'Error')
            error.text = step_result.error_message or 'Unknown error'

        # 跳过用例
        elif step_result.status == 'skipped':
            skipped = SubElement(testcase, 'skipped')
            skipped.set('message', '测试被跳过')

        # 添加系统输出（请求/响应详情）
        system_out = SubElement(testcase, 'system-out')
        system_out.text = f"Request: {step_result.request_method} {step_result.request_url}\n"
        if step_result.response_status_code:
            system_out.text += f"Response Status: {step_result.response_status_code}\n"
        if step_result.response_time:
            system_out.text += f"Response Time: {step_result.response_time:.3f}s\n"

    # 转换为XML字符串
    xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n'
    xml_str += tostring(testsuites, encoding='unicode')

    return xml_str


def generate_allure_report(test_run):
    """
    生成Allure格式测试报告
    返回报告路径
    """
    # 创建报告目录
    report_dir = os.path.join(settings.MEDIA_ROOT, 'allure-reports', f'test-run-{test_run.id}')
    results_dir = os.path.join(report_dir, 'allure-results')
    report_html_dir = os.path.join(report_dir, 'allure-report')

    # 清理旧目录
    if os.path.exists(report_dir):
        shutil.rmtree(report_dir)

    os.makedirs(results_dir, exist_ok=True)

    # 生成Allure结果JSON
    step_results = test_run.step_results.all().order_by('order')

    for step_result in step_results:
        # 生成测试结果JSON
        result_uuid = str(uuid.uuid4())
        result = {
            'uuid': result_uuid,
            'historyId': f"{test_run.id}-{step_result.order}",
            'name': f"{step_result.request_method} {step_result.request_url}",
            'fullName': f"{test_run.suite.name}.step{step_result.order}",
            'status': _map_allure_status(step_result.status),
            'stage': 'finished',
            'start': int(step_result.executed_at.timestamp() * 1000) if step_result.executed_at else 0,
            'stop': int((step_result.executed_at.timestamp() + (step_result.response_time or 0)) * 1000) if step_result.executed_at else 0,
            'steps': [],
            'attachments': [],
            'labels': [
                {'name': 'suite', 'value': test_run.suite.name},
                {'name': 'epic', 'value': test_run.suite.collection.name if hasattr(test_run.suite, 'collection') else 'Default'},
            ],
            'parameters': [
                {'name': 'Method', 'value': step_result.request_method},
                {'name': 'URL', 'value': step_result.request_url},
            ],
        }

        # 添加断言步骤
        if step_result.assertion_results:
            for assertion in step_result.assertion_results:
                assertion_step = {
                    'name': assertion.get('type', 'assertion'),
                    'status': 'passed' if assertion.get('passed', True) else 'failed',
                    'start': result['start'],
                    'stop': result['stop'],
                    'steps': [],
                    'attachments': [],
                }
                if not assertion.get('passed', True):
                    assertion_step['statusDetails'] = {
                        'message': f"期望: {assertion.get('expected')}, 实际: {assertion.get('actual')}"
                    }
                result['steps'].append(assertion_step)

        # 添加请求/响应附件
        request_content = f"Method: {step_result.request_method}\nURL: {step_result.request_url}\n"
        if step_result.request_headers:
            request_content += f"Headers: {json.dumps(step_result.request_headers, ensure_ascii=False, indent=2)}\n"
        if step_result.request_body:
            request_content += f"Body: {step_result.request_body}\n"

        request_attach = _write_attachment(results_dir, 'request', request_content, 'text/plain')
        result['attachments'].append(request_attach)

        if step_result.response_status_code:
            response_content = f"Status: {step_result.response_status_code}\n"
            if step_result.response_headers:
                response_content += f"Headers: {json.dumps(step_result.response_headers, ensure_ascii=False, indent=2)}\n"
            if step_result.response_body:
                response_content += f"Body: {step_result.response_body}\n"
            if step_result.response_time:
                response_content += f"Time: {step_result.response_time:.3f}s\n"

            response_attach = _write_attachment(results_dir, 'response', response_content, 'text/plain')
            result['attachments'].append(response_attach)

        # 添加状态详情
        if step_result.status == 'failed':
            result['statusDetails'] = {
                'message': '断言失败',
                'trace': '\n'.join([
                    f"期望: {a.get('expected')}, 实际: {a.get('actual')}"
                    for a in step_result.assertion_results
                    if not a.get('passed', True)
                ]) if step_result.assertion_results else '测试失败'
            }
        elif step_result.status == 'error':
            result['statusDetails'] = {
                'message': step_result.error_message or '执行错误',
            }

        # 写入结果JSON文件
        result_file = os.path.join(results_dir, f"{result_uuid}-result.json")
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

    # 生成Allure HTML报告
    try:
        subprocess.run(
            ['allure', 'generate', results_dir, '-o', report_html_dir, '--clean'],
            check=True,
            capture_output=True,
            timeout=60
        )
        logger.info(f"Allure报告生成成功: {report_html_dir}")
        return report_html_dir
    except FileNotFoundError:
        logger.warning("allure命令未找到，跳过HTML报告生成")
        return results_dir  # 返回结果目录
    except subprocess.CalledProcessError as e:
        logger.error(f"Allure报告生成失败: {e.stderr.decode()}")
        raise


def _map_allure_status(status):
    """映射内部状态到Allure状态"""
    mapping = {
        'passed': 'passed',
        'failed': 'failed',
        'error': 'broken',
        'skipped': 'skipped',
        'pending': 'pending',
        'running': 'pending',
    }
    return mapping.get(status, 'broken')


def _write_attachment(results_dir, name, content, mime_type):
    """写入附件文件并返回附件引用"""
    ext = {
        'text/plain': 'txt',
        'text/html': 'html',
        'application/json': 'json',
        'image/png': 'png',
    }.get(mime_type, 'txt')

    filename = f"{uuid.uuid4()}.{ext}"
    filepath = os.path.join(results_dir, filename)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

    return {
        'name': name,
        'type': mime_type,
        'source': filename,
    }
