"""
测试用例导入服务 - 支持 Excel 和 Markdown 格式
"""

import re
from openpyxl import load_workbook


def parse_excel_test_cases(file_obj, project_id, user):
    """
    解析 Excel 文件中的测试用例。

    期望的列顺序（第一行为表头）：
    用例编号 | 用例标题 | 用例类型 | 优先级 | 所属模块 | 前置条件 | 测试步骤 | 预期结果

    类型映射：functional/API/UI/performance/security
    优先级映射：P0/P1/P2/P3
    """
    wb = load_workbook(file_obj, read_only=True)
    ws = wb.active

    rows = list(ws.iter_rows(min_row=1, values_only=True))
    if not rows:
        return [], '文件为空'

    # 检测表头，找到列索引
    header = [str(c).strip() if c else '' for c in rows[0]]
    col_map = {}
    for i, h in enumerate(header):
        h_lower = h.lower()
        if '编号' in h or 'id' in h_lower or 'case_id' in h_lower:
            col_map['case_id'] = i
        elif '标题' in h or '名称' in h or 'title' in h_lower:
            col_map['title'] = i
        elif '类型' in h or 'type' in h_lower:
            col_map['case_type'] = i
        elif '优先级' in h or 'priority' in h_lower:
            col_map['priority'] = i
        elif '模块' in h or 'module' in h_lower:
            col_map['module'] = i
        elif '前置' in h or 'precondition' in h_lower:
            col_map['precondition'] = i
        elif '步骤' in h or 'step' in h_lower:
            col_map['steps'] = i
        elif '预期' in h or 'expected' in h_lower:
            col_map['expected_result'] = i
        elif '描述' in h or 'desc' in h_lower:
            col_map['description'] = i

    # 必须至少有标题列
    if 'title' not in col_map:
        return [], '未找到"用例标题"列，请检查表头'

    type_map = {
        '功能测试': 'functional', 'functional': 'functional', '功能': 'functional',
        'API测试': 'api', 'api': 'api', '接口': 'api',
        'UI测试': 'ui', 'ui': 'ui', '界面': 'ui',
        '性能测试': 'performance', 'performance': 'performance',
        '安全测试': 'security', 'security': 'security',
    }
    priority_map = {
        'P0': 'P0', 'p0': 'P0', '致命': 'P0',
        'P1': 'P1', 'p1': 'P1', '严重': 'P1',
        'P2': 'P2', 'p2': 'P2', '一般': 'P2',
        'P3': 'P3', 'p3': 'P3', '轻微': 'P3',
    }

    test_cases = []
    errors = []

    for row_idx, row in enumerate(rows[1:], start=2):
        if not row or all(c is None for c in row):
            continue

        def get_col(name):
            idx = col_map.get(name)
            if idx is not None and idx < len(row):
                val = row[idx]
                return str(val).strip() if val is not None else ''
            return ''

        title = get_col('title')
        if not title:
            errors.append(f'第{row_idx}行：用例标题为空，已跳过')
            continue

        case_type_raw = get_col('case_type')
        case_type = type_map.get(case_type_raw, 'functional')

        priority_raw = get_col('priority')
        priority = priority_map.get(priority_raw, 'P2')

        test_cases.append({
            'project_id': project_id,
            'case_id': get_col('case_id'),
            'title': title,
            'case_type': case_type,
            'priority': priority,
            'module': get_col('module'),
            'precondition': get_col('precondition'),
            'steps': get_col('steps'),
            'expected_result': get_col('expected_result'),
            'description': get_col('description'),
            'source': 'import',
            'created_by': user,
        })

    wb.close()
    return test_cases, errors


def parse_markdown_test_cases(content, project_id, user):
    """
    解析 Markdown 格式的测试用例。

    支持两种格式：

    格式一：表格格式
    | 用例编号 | 用例标题 | 类型 | 优先级 | 模块 | 前置条件 | 测试步骤 | 预期结果 |
    |---------|---------|------|--------|------|---------|---------|---------|
    | TC001   | 登录测试 | 功能  | P1     | 登录  | 已注册   | 1.输入账号 | 登录成功 |

    格式二：标题+列表格式
    ### TC001: 登录测试
    - **类型**: 功能测试
    - **优先级**: P1
    - **模块**: 登录
    - **前置条件**: 已注册用户
    - **测试步骤**:
      1. 打开登录页面
      2. 输入用户名和密码
      3. 点击登录按钮
    - **预期结果**: 登录成功，跳转到首页
    """
    type_map = {
        '功能测试': 'functional', 'functional': 'functional', '功能': 'functional',
        'API测试': 'api', 'api': 'api', '接口': 'api',
        'UI测试': 'ui', 'ui': 'ui', '界面': 'ui',
        '性能测试': 'performance', 'performance': 'performance',
        '安全测试': 'security', 'security': 'security',
    }
    priority_map = {
        'P0': 'P0', 'p0': 'P0', '致命': 'P0',
        'P1': 'P1', 'p1': 'P1', '严重': 'P1',
        'P2': 'P2', 'p2': 'P2', '一般': 'P2',
        'P3': 'P3', 'p3': 'P3', '轻微': 'P3',
    }

    test_cases = []

    # 尝试表格格式
    if '|' in content and re.search(r'\|.*\|.*\|', content):
        test_cases = _parse_markdown_table(content, project_id, user, type_map, priority_map)

    # 尝试标题+列表格式
    if not test_cases and re.search(r'#{2,3}\s+TC\d+|#{2,3}\s+\S+.*测试', content):
        test_cases = _parse_markdown_sections(content, project_id, user, type_map, priority_map)

    if not test_cases:
        # 最后尝试：按段落分割，每个 ### 标题下是一段用例
        test_cases = _parse_markdown_sections(content, project_id, user, type_map, priority_map)

    return test_cases


def _parse_markdown_table(content, project_id, user, type_map, priority_map):
    """解析 Markdown 表格格式的测试用例"""
    lines = content.strip().split('\n')
    test_cases = []
    header_found = False
    col_map = {}

    for line in lines:
        line = line.strip()
        if not line.startswith('|'):
            continue

        cells = [c.strip() for c in line.split('|')[1:-1]]

        if not header_found:
            # 第一行是表头
            for i, h in enumerate(cells):
                h_lower = h.lower()
                if '编号' in h or 'id' in h_lower:
                    col_map['case_id'] = i
                elif '标题' in h or '名称' in h:
                    col_map['title'] = i
                elif '类型' in h:
                    col_map['case_type'] = i
                elif '优先级' in h:
                    col_map['priority'] = i
                elif '模块' in h:
                    col_map['module'] = i
                elif '前置' in h:
                    col_map['precondition'] = i
                elif '步骤' in h:
                    col_map['steps'] = i
                elif '预期' in h:
                    col_map['expected_result'] = i
                elif '描述' in h:
                    col_map['description'] = i
            header_found = True
            continue

        # 跳过分隔行 (|---|---|)
        if all(re.match(r'^[-:]+$', c) for c in cells):
            continue

        if 'title' not in col_map:
            continue

        def get_col(name):
            idx = col_map.get(name)
            if idx is not None and idx < len(cells):
                return cells[idx]
            return ''

        title = get_col('title')
        if not title:
            continue

        test_cases.append({
            'project_id': project_id,
            'case_id': get_col('case_id'),
            'title': title,
            'case_type': type_map.get(get_col('case_type'), 'functional'),
            'priority': priority_map.get(get_col('priority'), 'P2'),
            'module': get_col('module'),
            'precondition': get_col('precondition'),
            'steps': get_col('steps'),
            'expected_result': get_col('expected_result'),
            'description': get_col('description'),
            'source': 'import',
            'created_by': user,
        })

    return test_cases


def _parse_markdown_sections(content, project_id, user, type_map, priority_map):
    """解析 Markdown 标题+列表格式的测试用例"""
    # 按 ### 或 ## 标题分割
    sections = re.split(r'\n#{2,3}\s+', content)
    test_cases = []

    for section in sections:
        section = section.strip()
        if not section:
            continue

        # 第一行是标题（包含编号和名称）
        lines = section.split('\n')
        title_line = lines[0].strip()

        # 提取标题，去掉编号前缀
        title_match = re.match(r'(?:TC\d+[:\s]*\s*)?(.+)', title_line)
        title = title_match.group(1).strip() if title_match else title_line

        if not title:
            continue

        # 提取编号
        case_id_match = re.match(r'(TC\d+)', title_line)
        case_id = case_id_match.group(1) if case_id_match else ''

        # 解析列表项
        info = {}
        current_key = None
        current_value_lines = []

        for line in lines[1:]:
            line = line.strip()
            if not line:
                continue

            # 检查是否是键值对
            kv_match = re.match(r'^[-*]\s*\*\*(.+?)\*\*\s*[:：]?\s*(.*)', line)
            if kv_match:
                # 保存之前的键值
                if current_key:
                    info[current_key] = '\n'.join(current_value_lines).strip()
                current_key = kv_match.group(1).strip()
                current_value_lines = [kv_match.group(2).strip()] if kv_match.group(2) else []
            elif current_key:
                # 续行
                current_value_lines.append(line)

        if current_key:
            info[current_key] = '\n'.join(current_value_lines).strip()

        # 映射字段
        case_type = 'functional'
        for key in ['类型', 'type', '用例类型']:
            if key in info:
                case_type = type_map.get(info[key], 'functional')
                break

        priority = 'P2'
        for key in ['优先级', 'priority']:
            if key in info:
                priority = priority_map.get(info[key], 'P2')
                break

        module = ''
        for key in ['模块', 'module', '所属模块']:
            if key in info:
                module = info[key]
                break

        precondition = ''
        for key in ['前置条件', 'precondition', '前置']:
            if key in info:
                precondition = info[key]
                break

        steps = ''
        for key in ['测试步骤', '步骤', 'steps']:
            if key in info:
                steps = info[key]
                break

        expected_result = ''
        for key in ['预期结果', 'expected', '预期']:
            if key in info:
                expected_result = info[key]
                break

        description = ''
        for key in ['描述', 'description', '用例描述']:
            if key in info:
                description = info[key]
                break

        test_cases.append({
            'project_id': project_id,
            'case_id': case_id,
            'title': title,
            'case_type': case_type,
            'priority': priority,
            'module': module,
            'precondition': precondition,
            'steps': steps,
            'expected_result': expected_result,
            'description': description,
            'source': 'import',
            'created_by': user,
        })

    return test_cases
