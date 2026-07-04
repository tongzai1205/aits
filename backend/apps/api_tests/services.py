"""
API 文档解析服务 - 支持 OpenAPI/Swagger (JSON/YAML) 和 Postman Collection

从上传的 API 文档中提取：
- 基础 URL (servers / host + basePath / baseUrl)
- API 端点列表（路径、方法、描述、请求参数、请求体、响应）
- 自动识别测试场景（正常流程、异常处理、边界条件）
"""

import json
import re

try:
    import yaml
except ImportError:
    yaml = None


def parse_api_document(content: str, doc_format: str = 'openapi') -> dict:
    """
    解析 API 文档，返回结构化数据。

    Args:
        content: API 文档内容（JSON 或 YAML 字符串）
        doc_format: 文档格式 (openapi/openapi_yaml/postman/manual)

    Returns:
        dict with keys:
            - base_url: str - 提取的基础 URL
            - title: str - API 标题
            - description: str - API 描述
            - version: str - API 版本
            - endpoints: list[dict] - 端点列表
            - raw_data: dict - 解析后的原始数据
    """
    content = content.strip()
    if not content:
        return {'base_url': '', 'title': '', 'description': '', 'version': '', 'endpoints': [], 'raw_data': {}}

    # 解析为 Python 对象
    raw_data = _parse_content(content, doc_format)
    if not raw_data:
        return {'base_url': '', 'title': '', 'description': '', 'version': '', 'endpoints': [], 'raw_data': {}}

    # 根据格式分发解析
    if doc_format in ('openapi', 'openapi_yaml'):
        return _parse_openapi(raw_data)
    elif doc_format == 'postman':
        return _parse_postman(raw_data)
    else:
        return {'base_url': '', 'title': '', 'description': '', 'version': '', 'endpoints': [], 'raw_data': raw_data}


def _parse_content(content: str, doc_format: str) -> dict:
    """将字符串内容解析为 Python 对象"""
    # 尝试 JSON
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    # 尝试 YAML
    if yaml:
        try:
            result = yaml.safe_load(content)
            if isinstance(result, dict):
                return result
        except yaml.YAMLError:
            pass

    return {}


def _parse_openapi(data: dict) -> dict:
    """
    解析 OpenAPI 3.x / Swagger 2.0 文档。

    OpenAPI 3.x 结构:
    - openapi: "3.0.x"
    - info: { title, description, version }
    - servers: [{ url, description }]
    - paths: { /path: { method: { ... } } }

    Swagger 2.0 结构:
    - swagger: "2.0"
    - info: { title, description, version }
    - host, basePath, schemes
    - paths: { /path: { method: { ... } } }
    """
    is_swagger2 = 'swagger' in data and data['swagger'].startswith('2')

    # 提取基础信息
    info = data.get('info', {})
    title = info.get('title', '')
    description = info.get('description', '')
    version = info.get('version', '')

    # 提取基础 URL
    base_url = _extract_openapi_base_url(data, is_swagger2)

    # 提取端点
    endpoints = _extract_openapi_endpoints(data, is_swagger2)

    return {
        'base_url': base_url,
        'title': title,
        'description': description,
        'version': version,
        'endpoints': endpoints,
        'raw_data': data,
    }


def _extract_openapi_base_url(data: dict, is_swagger2: bool) -> str:
    """从 OpenAPI/Swagger 文档中提取基础 URL"""
    if is_swagger2:
        schemes = data.get('schemes', ['https'])
        host = data.get('host', '')
        base_path = data.get('basePath', '')
        if host:
            scheme = schemes[0] if schemes else 'https'
            return f"{scheme}://{host}{base_path}"
    else:
        # OpenAPI 3.x
        servers = data.get('servers', [])
        if servers:
            return servers[0].get('url', '')

    return ''


def _extract_openapi_endpoints(data: dict, is_swagger2: bool) -> list:
    """从 OpenAPI/Swagger 文档中提取端点列表"""
    paths = data.get('paths', {})
    endpoints = []
    http_methods = {'get', 'post', 'put', 'delete', 'patch', 'head', 'options'}

    for path, methods in paths.items():
        if not isinstance(methods, dict):
            continue
        for method, operation in methods.items():
            if method.lower() not in http_methods:
                continue
            if not isinstance(operation, dict):
                continue

            endpoint = {
                'path': path,
                'method': method.upper(),
                'summary': operation.get('summary', ''),
                'description': operation.get('description', ''),
                'operation_id': operation.get('operationId', ''),
                'tags': operation.get('tags', []),
                'parameters': [],
                'request_body': None,
                'responses': {},
            }

            # 提取参数
            for param in operation.get('parameters', []):
                if isinstance(param, dict):
                    endpoint['parameters'].append({
                        'name': param.get('name', ''),
                        'in': param.get('in', ''),
                        'required': param.get('required', False),
                        'description': param.get('description', ''),
                        'schema': param.get('schema', {}),
                    })

            # 提取请求体 (OpenAPI 3.x)
            request_body = operation.get('requestBody', {})
            if request_body and isinstance(request_body, dict):
                content = request_body.get('content', {})
                for media_type, media_obj in content.items():
                    if isinstance(media_obj, dict) and 'schema' in media_obj:
                        endpoint['request_body'] = {
                            'content_type': media_type,
                            'schema': media_obj['schema'],
                            'required': request_body.get('required', False),
                        }
                        break

            # 提取响应
            for status_code, response in operation.get('responses', {}).items():
                if isinstance(response, dict):
                    endpoint['responses'][str(status_code)] = {
                        'description': response.get('description', ''),
                    }

            endpoints.append(endpoint)

    return endpoints


def _parse_postman(data: dict) -> dict:
    """
    解析 Postman Collection v2.1 格式。

    Postman Collection 结构:
    - info: { name, description, _postman_id, schema }
    - item: [{ name, request: { method, url, header, body }, item: [...] }]
    """
    info = data.get('info', {})
    title = info.get('name', '')
    description = ''
    if isinstance(info.get('description'), str):
        description = info.get('description', '')

    # Postman 没有统一的基础 URL，从第一个请求中提取
    base_url = ''
    endpoints = []

    items = data.get('item', [])
    _flatten_postman_items(items, endpoints, base_url_ref=[base_url])

    # 从第一个端点尝试提取 base_url
    if endpoints:
        base_url = _extract_base_url_from_postman(endpoints[0])

    return {
        'base_url': base_url,
        'title': title,
        'description': description,
        'version': '',
        'endpoints': endpoints,
        'raw_data': data,
    }


def _flatten_postman_items(items: list, endpoints: list, base_url_ref: list):
    """递归展平 Postman 的嵌套 item 结构"""
    for item in items:
        if not isinstance(item, dict):
            continue

        # 文件夹（嵌套 item）
        if 'item' in item and isinstance(item['item'], list):
            _flatten_postman_items(item['item'], endpoints, base_url_ref)
            continue

        # 请求
        request = item.get('request', {})
        if not isinstance(request, dict):
            continue

        method = request.get('method', 'GET')
        if isinstance(method, dict):
            method = method.get('raw', 'GET')

        # 解析 URL
        url_raw = ''
        url_obj = request.get('url', {})
        if isinstance(url_obj, str):
            url_raw = url_obj
        elif isinstance(url_obj, dict):
            url_raw = url_obj.get('raw', '')

        # 解析 headers
        headers = {}
        for h in request.get('header', []):
            if isinstance(h, dict):
                headers[h.get('key', '')] = h.get('value', '')

        # 解析 body
        body = None
        body_obj = request.get('body', {})
        if isinstance(body_obj, dict):
            mode = body_obj.get('mode', '')
            if mode == 'raw':
                raw = body_obj.get('raw', '')
                try:
                    body = json.loads(raw)
                except json.JSONDecodeError:
                    body = raw
            elif mode == 'formdata':
                body = {}
                for fd in body_obj.get('formdata', []):
                    if isinstance(fd, dict):
                        body[fd.get('key', '')] = fd.get('value', '')
            elif mode == 'urlencoded':
                body = {}
                for ue in body_obj.get('urlencoded', []):
                    if isinstance(ue, dict):
                        body[ue.get('key', '')] = ue.get('value', '')

        endpoint = {
            'path': url_raw,
            'method': method.upper() if isinstance(method, str) else 'GET',
            'summary': item.get('name', ''),
            'description': item.get('description', '') if isinstance(item.get('description'), str) else '',
            'operation_id': '',
            'tags': [],
            'parameters': [],
            'request_body': body,
            'headers': headers,
            'responses': {},
        }
        endpoints.append(endpoint)


def _extract_base_url_from_postman(endpoint: dict) -> str:
    """从 Postman 端点 URL 中提取基础 URL"""
    url = endpoint.get('path', '')
    if not url:
        return ''

    # 尝试解析 URL
    match = re.match(r'(https?://[^/]+)', url)
    if match:
        return match.group(1)

    return ''


def generate_api_summary(parsed_data: dict) -> str:
    """
    将解析后的 API 文档生成简洁的文本摘要，用于 AI 提示词。

    Args:
        parsed_data: parse_api_document() 的返回值

    Returns:
        str - 格式化的 API 文档摘要
    """
    lines = []
    lines.append(f"API 名称: {parsed_data.get('title', '未命名')}")
    if parsed_data.get('version'):
        lines.append(f"版本: {parsed_data['version']}")
    if parsed_data.get('base_url'):
        lines.append(f"基础URL: {parsed_data['base_url']}")
    if parsed_data.get('description'):
        lines.append(f"描述: {parsed_data['description'][:200]}")

    endpoints = parsed_data.get('endpoints', [])
    lines.append(f"\n共 {len(endpoints)} 个 API 端点:\n")

    for ep in endpoints:
        method = ep.get('method', 'GET')
        path = ep.get('path', '')
        summary = ep.get('summary', '')
        lines.append(f"- [{method}] {path}")
        if summary:
            lines.append(f"  描述: {summary}")

        # 参数
        params = ep.get('parameters', [])
        required_params = [p for p in params if p.get('required')]
        if required_params:
            param_strs = [f"{p['name']}({p.get('in', '')})" for p in required_params]
            lines.append(f"  必填参数: {', '.join(param_strs)}")

        # 请求体
        rb = ep.get('request_body')
        if rb:
            if isinstance(rb, dict) and 'content_type' in rb:
                lines.append(f"  请求体: {rb['content_type']}")
            else:
                lines.append(f"  请求体: {json.dumps(rb, ensure_ascii=False)[:200]}")

        # 响应
        responses = ep.get('responses', {})
        if responses:
            status_codes = list(responses.keys())
            lines.append(f"  响应码: {', '.join(status_codes)}")

        lines.append("")

    return '\n'.join(lines)
