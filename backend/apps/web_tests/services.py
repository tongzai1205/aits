"""
Web/UI 测试 AI 生成服务 - 构建提示词并调用 AI 生成 UI 自动化测试代码

支持生成 Playwright / Selenium / Cypress 测试代码
"""


def generate_web_test_prompt(suite) -> tuple:
    """
    为 Web/UI 测试生成 AI 提示词。

    Args:
        suite: WebTestSuite 实例

    Returns:
        (system_prompt, user_prompt) 元组
    """
    # 测试场景描述
    scenario_labels = {
        'normal': '正常流程测试（页面正常加载、元素可见、交互正常、表单提交成功）',
        'exception': '异常处理测试（网络异常、元素不存在、表单验证失败、权限不足）',
        'boundary': '边界条件测试（空输入、超长文本、特殊字符、快速连续点击）',
    }
    scenario_desc = '\n'.join([f"- {scenario_labels.get(s, s)}" for s in suite.test_scenarios])

    # 代码语言描述
    lang_labels = {
        'python_playwright': 'Python + Playwright（异步 API，使用 async/await）',
        'python_selenium': 'Python + Selenium WebDriver',
        'javascript_playwright': 'JavaScript + Playwright（使用 @playwright/test）',
        'javascript_cypress': 'JavaScript + Cypress',
    }
    lang_desc = lang_labels.get(suite.code_language, suite.code_language)

    # 系统提示词
    system_prompt = (
        "你是一位资深 Web 自动化测试工程师，精通 Playwright、Selenium、Cypress 等主流框架。\n"
        "请根据提供的页面信息和测试需求，生成高质量的 UI 自动化测试代码。\n\n"
        "代码要求：\n"
        "1. 代码结构清晰，包含必要的注释和文档字符串\n"
        "2. 使用合理的元素定位策略（优先使用 data-testid、role、text，其次 CSS 选择器）\n"
        "3. 包含适当的等待策略（避免硬编码 sleep，使用自动等待或显式等待）\n"
        "4. 断言要全面：页面标题、URL、元素可见性、文本内容、状态变化\n"
        "5. 包含错误处理和测试隔离（每个测试独立，不依赖其他测试的状态）\n"
        "6. 使用 Page Object 模式或合理的代码组织方式\n"
        "7. 包含 setup/teardown 逻辑（如浏览器启动/关闭、测试数据清理）\n"
    )

    # 用户提示词
    page_info = f"页面URL: {suite.page_url or '请在代码中使用变量管理'}"
    if suite.page_description:
        page_info += f"\n\n页面描述/业务需求:\n{suite.page_description}"

    user_prompt = (
        f"请为以下 Web 页面生成 UI 自动化测试代码。\n\n"
        f"## 页面信息\n{page_info}\n\n"
        f"## 测试场景要求\n{scenario_desc}\n\n"
        f"## 代码语言/框架\n{lang_desc}\n\n"
        f"## 输出要求\n"
        f"- 直接输出完整可运行的代码，不要分段\n"
        f"- 不要输出代码块标记（```）以外的解释文字\n"
        f"- 每个测试函数/用例要有清晰的命名和文档字符串\n"
        f"- 测试命名格式: test_场景描述（如 test_login_success, test_form_validation_empty）\n"
    )

    return system_prompt, user_prompt


def extract_code_from_response(text: str) -> str:
    """从 AI 返回的文本中提取代码（去除 markdown 代码块标记）"""
    import re

    # 尝试从 markdown 代码块中提取
    match = re.search(r'```(?:\w+)?\s*\n([\s\S]*?)\n?```', text)
    if match:
        return match.group(1).strip()

    # 如果没有代码块标记，尝试提取看起来像代码的部分
    lines = text.strip().split('\n')
    code_lines = []
    in_code = False
    for line in lines:
        stripped = line.strip()
        # 检测代码开始
        if not in_code and stripped and any(
            stripped.startswith(kw) for kw in
            ['import ', 'from ', 'def ', 'class ', 'describe(', 'describe ', 'it(', 'it ',
             'test(', 'test ', '#', 'const ', 'let ', 'var ', 'async ', 'await ',
             'page.', 'browser.', 'context.', 'expect(', 'cy.', '@test']
        ):
            in_code = True
        if in_code:
            code_lines.append(line)

    if code_lines:
        return '\n'.join(code_lines).strip()

    return text.strip()
