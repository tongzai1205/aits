"""
HTTP 请求执行引擎
- 变量替换: {{variable}} → 环境变量的值
- 请求构建: 根据请求定义构建 requests 调用
- 断言引擎: 状态码/JSON路径/响应时间/包含/正则 断言
- 结果记录: 保存到 HttpStepResult / HttpRequestHistory
"""

import re
import json
import time
import traceback
from datetime import datetime

import requests as http_requests

from django.utils import timezone


# ──────────────────────────────────────────────
#  变量替换
# ──────────────────────────────────────────────

VARIABLE_PATTERN = re.compile(r'\{\{(\w+)\}\}')


def resolve_variables(text, variables: dict) -> str:
    """将文本中的 {{key}} 替换为变量值"""
    if not text:
        return text

    def replacer(match):
        key = match.group(1)
        return str(variables.get(key, match.group(0)))  # 未找到则保留原样

    return VARIABLE_PATTERN.sub(replacer, str(text))


def resolve_dict(data: dict, variables: dict) -> dict:
    """递归替换字典中所有字符串值里的变量"""
    if not data:
        return data
    result = {}
    for k, v in data.items():
        if isinstance(v, str):
            result[k] = resolve_variables(v, variables)
        elif isinstance(v, dict):
            result[k] = resolve_dict(v, variables)
        elif isinstance(v, list):
            result[k] = [resolve_variables(i, variables) if isinstance(i, str) else i for i in v]
        else:
            result[k] = v
    return result


def collect_environment_variables(environment) -> dict:
    """从环境对象收集启用状态的变量，返回 {key: value} 字典"""
    if not environment or not environment.variables:
        return {}
    return {
        item['key']: item['value']
        for item in environment.variables
        if item.get('enabled', True) and item.get('key')
    }


# ──────────────────────────────────────────────
#  请求构建 & 发送
# ──────────────────────────────────────────────

def build_and_send_request(request_data: dict, variables: dict, timeout: int = 30) -> dict:
    """
    根据请求定义构建并发送 HTTP 请求

    Args:
        request_data: 包含 method, url, headers, body_type, body_content 等字段
        variables: 变量字典
        timeout: 超时时间(秒)

    Returns:
        {
            'request': {method, url, headers, body},
            'response': {status_code, headers, body, time, size},
            'error': None or error_message,
        }
    """
    result = {
        'request': {},
        'response': {},
        'error': None,
    }

    # 变量替换
    method = request_data.get('method', 'GET').upper()
    url = resolve_variables(request_data.get('url', ''), variables)

    # 处理 Query 参数
    params = {}
    for p in request_data.get('query_params', []):
        if p.get('enabled', True) and p.get('key'):
            params[resolve_variables(p['key'], variables)] = resolve_variables(p.get('value', ''), variables)

    # 处理 Headers
    headers = {}
    for h in request_data.get('headers', []):
        if h.get('enabled', True) and h.get('key'):
            headers[resolve_variables(h['key'], variables)] = resolve_variables(h.get('value', ''), variables)

    # 处理认证
    auth_type = request_data.get('auth_type', 'none')
    auth_config = request_data.get('auth_config', {})
    auth = None

    if auth_type == 'bearer':
        token = resolve_variables(auth_config.get('token', ''), variables)
        headers['Authorization'] = f'Bearer {token}'
    elif auth_type == 'basic':
        username = resolve_variables(auth_config.get('username', ''), variables)
        password = resolve_variables(auth_config.get('password', ''), variables)
        auth = (username, password)
    elif auth_type == 'api_key':
        key = resolve_variables(auth_config.get('key', ''), variables)
        value = resolve_variables(auth_config.get('value', ''), variables)
        location = auth_config.get('in', 'header')
        if location == 'header':
            headers[key] = value
        elif location == 'query':
            params[key] = value

    # 处理 Body
    body = None
    files = None
    body_type = request_data.get('body_type', 'none')

    if body_type == 'json':
        body_content = resolve_variables(request_data.get('body_content', ''), variables)
        body = body_content
        if 'Content-Type' not in headers:
            headers['Content-Type'] = 'application/json'
    elif body_type == 'raw':
        body = resolve_variables(request_data.get('body_content', ''), variables)
    elif body_type == 'form_data':
        form_data = {}
        files_dict = {}
        for item in request_data.get('body_form_data', []):
            if not item.get('enabled', True) or not item.get('key'):
                continue
            k = resolve_variables(item['key'], variables)
            v = resolve_variables(item.get('value', ''), variables)
            if item.get('type') == 'file':
                files_dict[k] = v  # 文件路径，实际文件上传需要特殊处理
            else:
                form_data[k] = v
        if files_dict:
            files = files_dict
        if form_data:
            body = form_data
    elif body_type == 'x_www_form_urlencoded':
        form_data = {}
        for item in request_data.get('body_form_data', []):
            if not item.get('enabled', True) or not item.get('key'):
                continue
            k = resolve_variables(item['key'], variables)
            v = resolve_variables(item.get('value', ''), variables)
            form_data[k] = v
        body = form_data

    # 记录请求快照
    result['request'] = {
        'method': method,
        'url': url,
        'headers': headers,
        'body': body if isinstance(body, str) else json.dumps(body, ensure_ascii=False) if body else '',
    }

    # 发送请求
    start_time = time.time()
    try:
        resp = http_requests.request(
            method=method,
            url=url,
            params=params,
            headers=headers,
            data=body if body_type in ('form_data', 'x_www_form_urlencoded') else None,
            json=json.loads(body) if body_type == 'json' and body else None,
            auth=auth,
            files=files,
            timeout=timeout,
            allow_redirects=True,
            verify=True,
        )
        elapsed = time.time() - start_time

        # ─ 正确解码响应体，避免中文乱码 ──
        # 1. 优先从 Content-Type 响应头获取 charset
        # 2. 其次从 HTML <meta> 标签中检测
        # 3. 最后 fallback 到 UTF-8
        content_type = resp.headers.get('Content-Type', '')
        encoding = None

        # 从 Content-Type 提取 charset (e.g. "text/html; charset=utf-8")
        if 'charset=' in content_type.lower():
            for part in content_type.split(';'):
                part = part.strip().lower()
                if part.startswith('charset='):
                    encoding = part.split('=', 1)[1].strip().strip('"').strip("'")
                    break

        # 从 HTML meta 标签提取 charset (e.g. <meta charset="gbk"> 或 <meta ... charset=gb2312>)
        if not encoding:
            meta_match = re.search(
                rb'<meta[^>]+charset=["\']?([a-zA-Z0-9\-]+)',
                resp.content[:2000],
                re.IGNORECASE,
            )
            if meta_match:
                encoding = meta_match.group(1).decode('ascii', errors='ignore')

        # 用检测到的编码解码；如果失败则 fallback 到 UTF-8
        if encoding:
            try:
                response_body = resp.content.decode(encoding, errors='replace')
            except (LookupError, UnicodeDecodeError):
                response_body = resp.content.decode('utf-8', errors='replace')
        else:
            response_body = resp.content.decode('utf-8', errors='replace')

        # 尝试格式化 JSON 响应体
        try:
            parsed = json.loads(response_body)
            response_body = json.dumps(parsed, indent=2, ensure_ascii=False)
        except (ValueError, TypeError):
            pass

        result['response'] = {
            'status_code': resp.status_code,
            'headers': dict(resp.headers),
            'body': response_body,
            'time': round(elapsed, 3),
            'size': len(resp.content),
        }

    except http_requests.exceptions.Timeout:
        elapsed = time.time() - start_time
        result['error'] = f'请求超时 ({timeout}s)'
        result['response']['time'] = round(elapsed, 3)
    except http_requests.exceptions.ConnectionError as e:
        elapsed = time.time() - start_time
        result['error'] = f'连接失败: {str(e)[:200]}'
        result['response']['time'] = round(elapsed, 3)
    except Exception as e:
        elapsed = time.time() - start_time
        result['error'] = f'请求异常: {str(e)[:200]}'
        result['response']['time'] = round(elapsed, 3)

    return result


# ──────────────────────────────────────────────
#  断言引擎
# ──────────────────────────────────────────────

def run_assertions(assertions: list, response: dict) -> list:
    """
    执行断言规则，返回断言结果列表

    支持的断言类型:
    - status_code: 状态码等于
    - json_path: JSON路径值等于/包含/匹配
    - response_time: 响应时间小于/大于
    - body_contains: 响应体包含字符串
    - body_regex: 响应体匹配正则
    - header_exists: 响应头存在
    """
    results = []

    for assertion in assertions:
        if not assertion.get('enabled', True):
            continue

        assert_type = assertion.get('type', '')
        expected = assertion.get('expected', '')
        result = {
            'type': assert_type,
            'expected': expected,
            'actual': None,
            'passed': False,
            'message': '',
        }

        try:
            if assert_type == 'status_code':
                actual = response.get('status_code')
                result['actual'] = actual
                result['passed'] = actual == int(expected)
                result['message'] = f'期望状态码 {expected}, 实际 {actual}'

            elif assert_type == 'json_path':
                path = assertion.get('path', '')
                operator = assertion.get('operator', '==')
                body_text = response.get('body', '')
                try:
                    body_json = json.loads(body_text) if isinstance(body_text, str) else body_text
                except (ValueError, TypeError):
                    result['message'] = '响应体不是有效的JSON'
                    results.append(result)
                    continue

                actual = _extract_json_path(body_json, path)
                result['actual'] = actual
                result['passed'] = _compare(actual, expected, operator)
                result['message'] = f'JSON路径 {path} 的值 {actual} {operator} {expected}'

            elif assert_type == 'response_time':
                operator = assertion.get('operator', '<')
                actual = response.get('time', 0)
                result['actual'] = actual
                threshold = float(expected)
                if operator == '<':
                    result['passed'] = actual < threshold
                elif operator == '<=':
                    result['passed'] = actual <= threshold
                elif operator == '>':
                    result['passed'] = actual > threshold
                result['message'] = f'响应时间 {actual}s {operator} {threshold}s'

            elif assert_type == 'body_contains':
                body_text = response.get('body', '')
                result['actual'] = '...' if expected in body_text else '(未找到)'
                result['passed'] = str(expected) in body_text
                result['message'] = f'响应体{"包含" if result["passed"] else "不包含"} "{expected}"'

            elif assert_type == 'body_regex':
                body_text = response.get('body', '')
                pattern = str(expected)
                match = re.search(pattern, body_text)
                result['actual'] = match.group(0) if match else '(未匹配)'
                result['passed'] = match is not None
                result['message'] = f'正则 {pattern} {"匹配成功" if result["passed"] else "匹配失败"}'

            elif assert_type == 'header_exists':
                resp_headers = response.get('headers', {})
                header_name = str(expected).lower()
                result['actual'] = header_name in {k.lower(): v for k, v in resp_headers.items()}
                result['passed'] = bool(result['actual'])
                result['message'] = f'响应头 "{expected}" {"存在" if result["passed"] else "不存在"}'

            else:
                result['message'] = f'未知断言类型: {assert_type}'

        except Exception as e:
            result['message'] = f'断言执行异常: {str(e)[:100]}'
            result['passed'] = False

        results.append(result)

    return results


def _extract_json_path(data, path: str):
    """简单的 JSON 路径提取，支持 $.key.subkey 和 $.key[0] 格式"""
    if not path or path == '$':
        return data

    parts = path.lstrip('$').lstrip('.')
    current = data

    for part in re.split(r'\.', parts):
        if not part:
            continue
        # 处理数组索引 key[0]
        match = re.match(r'(\w+)\[(\d+)\]', part)
        if match:
            key, idx = match.group(1), int(match.group(2))
            if isinstance(current, dict):
                current = current.get(key)
            if isinstance(current, list) and idx < len(current):
                current = current[idx]
            else:
                return None
        elif isinstance(current, dict):
            current = current.get(part)
        else:
            return None

    return current


def _compare(actual, expected, operator: str) -> bool:
    """通用比较"""
    try:
        # 尝试类型转换
        if isinstance(expected, str) and isinstance(actual, (int, float)):
            expected = type(actual)(expected)
        elif isinstance(actual, str) and isinstance(expected, (int, float)):
            actual = type(expected)(actual)
    except (ValueError, TypeError):
        pass

    if operator == '==':
        return actual == expected
    elif operator == '!=':
        return actual != expected
    elif operator == '<':
        return actual < expected
    elif operator == '<=':
        return actual <= expected
    elif operator == '>':
        return actual > expected
    elif operator == '>=':
        return actual >= expected
    elif operator == 'contains':
        return str(expected) in str(actual)
    elif operator == 'regex':
        return bool(re.search(str(expected), str(actual)))
    return False


# ──────────────────────────────────────────────
#  执行单个请求 (带历史记录)
# ──────────────────────────────────────────────

def execute_single_request(request_data: dict, environment=None,
                           collection_id=None, request_id=None, user=None):
    """
    执行单个 HTTP 请求并记录历史

    Args:
        request_data: 请求定义字典
        environment: HttpEnvironment 实例 (可选)
        collection_id: 集合ID (用于记录历史)
        request_id: 请求ID (用于记录历史)
        user: 执行用户

    Returns:
        build_and_send_request 的结果
    """
    from .models import HttpRequestHistory

    variables = collect_environment_variables(environment)
    result = build_and_send_request(request_data, variables)

    # 记录历史
    if collection_id:
        HttpRequestHistory.objects.create(
            request_id=request_id,
            collection_id=collection_id,
            method=result['request'].get('method', request_data.get('method', 'GET')),
            url=result['request'].get('url', request_data.get('url', '')),
            request_headers=result['request'].get('headers', {}),
            request_body=result['request'].get('body', ''),
            response_status_code=result['response'].get('status_code'),
            response_headers=result['response'].get('headers', {}),
            response_body=result['response'].get('body', '')[:50000],  # 限制存储大小
            response_time=result['response'].get('time'),
            response_size=result['response'].get('size'),
            executed_by=user,
        )

    return result


# ──────────────────────────────────────────────
#  执行测试套件
# ──────────────────────────────────────────────

def execute_test_suite(test_suite, environment=None, user=None, triggered_by='manual'):
    """
    批量执行测试套件中的所有启用步骤

    Args:
        test_suite: HttpTestSuite 实例
        environment: HttpEnvironment 实例 (可选，优先使用套件自带环境)
        user: 执行人
        triggered_by: 'manual' 或 'scheduled'

    Returns:
        HttpTestRun 实例
    """
    from .models import HttpTestRun, HttpStepResult

    env = environment or test_suite.environment
    variables = collect_environment_variables(env)

    steps = test_suite.steps.filter(enabled=True).order_by('order')
    total = steps.count()

    # 创建执行记录
    test_run = HttpTestRun.objects.create(
        suite=test_suite,
        environment=env,
        status='running',
        total_count=total,
        triggered_by=triggered_by,
        executed_by=user,
        started_at=timezone.now(),
    )

    passed = 0
    failed = 0
    errors = 0
    total_time = 0

    for step in steps:
        req = step.request
        step_result = HttpStepResult.objects.create(
            test_run=test_run,
            step=step,
            request=req,
            order=step.order,
            status='running',
            request_method=req.method,
            request_url=resolve_variables(req.url, variables),
        )

        try:
            # 构建请求数据
            request_data = {
                'method': req.method,
                'url': req.url,
                'query_params': req.query_params,
                'headers': req.headers,
                'body_type': req.body_type,
                'body_content': req.body_content,
                'body_form_data': req.body_form_data,
                'auth_type': req.auth_type,
                'auth_config': req.auth_config,
            }

            result = build_and_send_request(request_data, variables)

            if result['error']:
                step_result.status = 'error'
                step_result.error_message = result['error']
                errors += 1
            else:
                # 运行断言
                assertion_results = run_assertions(step.assertions, result['response'])
                all_passed = all(a['passed'] for a in assertion_results) if assertion_results else True

                step_result.status = 'passed' if all_passed else 'failed'
                step_result.response_status_code = result['response'].get('status_code')
                step_result.response_headers = result['response'].get('headers', {})
                step_result.response_body = result['response'].get('body', '')[:50000]
                step_result.response_time = result['response'].get('time')
                step_result.response_size = result['response'].get('size')
                step_result.assertion_results = assertion_results

                if all_passed:
                    passed += 1
                else:
                    failed += 1
                    failed_assertions = [a for a in assertion_results if not a['passed']]
                    step_result.error_message = '; '.join(
                        a.get('message', '断言失败') for a in failed_assertions
                    )

            total_time += result['response'].get('time', 0) or 0

        except Exception as e:
            step_result.status = 'error'
            step_result.error_message = f'执行异常: {str(e)[:200]}'
            errors += 1

        step_result.save()

    # 更新执行记录
    final_status = 'passed'
    if failed > 0:
        final_status = 'failed'
    if errors > 0 and passed == 0:
        final_status = 'error'

    test_run.status = final_status
    test_run.passed_count = passed
    test_run.failed_count = failed
    test_run.error_count = errors
    test_run.total_duration = round(total_time, 3)
    test_run.finished_at = timezone.now()
    test_run.save()

    return test_run
