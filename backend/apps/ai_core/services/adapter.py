"""
AI Model Adapter Layer - 多模型适配器

支持的适配器类型:
- OpenAICompatibleAdapter: 适用于所有 OpenAI 兼容 API (绝大多数国内外厂商)
- AnthropicAdapter: Anthropic Claude 原生 API
- GoogleAdapter: Google Gemini 原生 API

通过工厂函数 get_adapter() 根据 AIModelConfig 自动选择适配器。
"""

from abc import ABC, abstractmethod
from langchain_core.messages import HumanMessage, SystemMessage
from .providers import get_provider


class LLMAdapter(ABC):
    """Base class for all LLM adapters."""

    @abstractmethod
    def generate(self, prompt: str, system_prompt: str = None, **kwargs) -> str:
        """Generate a response from the LLM.

        Args:
            prompt: The user prompt.
            system_prompt: Optional system prompt.
            **kwargs: Additional parameters (e.g., messages for chat).

        Returns:
            Generated text response.
        """
        pass

    @abstractmethod
    def test_connection(self) -> dict:
        """Test the connection to the LLM provider.

        Returns:
            dict with 'success' (bool) and 'message' (str).
        """
        pass


class OpenAICompatibleAdapter(LLMAdapter):
    """
    Universal adapter for any OpenAI-compatible API.

    Works with: OpenAI, Azure OpenAI, 通义千问, DeepSeek, 智谱AI, Moonshot,
    百川, 零一万物, 豆包, 混元, MiniMax, 星火, Ollama, vLLM, and any
    other provider that implements the OpenAI chat completions API.
    """

    def __init__(self, model_name: str, api_key: str, api_base_url: str = None,
                 max_tokens: int = 4096, temperature: float = 0.7):
        from langchain_openai import ChatOpenAI

        kwargs = {
            'model': model_name,
            'api_key': api_key,
            'max_tokens': max_tokens,
            'temperature': temperature,
            'request_timeout': 120,
        }
        if api_base_url:
            kwargs['base_url'] = api_base_url

        self.client = ChatOpenAI(**kwargs)
        self.model_name = model_name

    def generate(self, prompt: str, system_prompt: str = None, **kwargs) -> str:
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        response = self.client.invoke(messages)
        return response.content

    def test_connection(self) -> dict:
        try:
            response = self.client.invoke([HumanMessage(content='Hi, respond with "ok" only.')])
            return {'success': True, 'message': f'连接成功，模型: {self.model_name}'}
        except Exception as e:
            return {'success': False, 'message': f'连接失败: {str(e)}'}


class AnthropicAdapter(LLMAdapter):
    """Adapter for Anthropic Claude models."""

    def __init__(self, model_name: str, api_key: str, api_base_url: str = None,
                 max_tokens: int = 4096, temperature: float = 0.7):
        from langchain_anthropic import ChatAnthropic

        kwargs = {
            'model': model_name,
            'api_key': api_key,
            'max_tokens': max_tokens,
            'temperature': temperature,
            'timeout': 120,
        }
        if api_base_url:
            kwargs['anthropic_api_url'] = api_base_url

        self.client = ChatAnthropic(**kwargs)
        self.model_name = model_name

    def generate(self, prompt: str, system_prompt: str = None, **kwargs) -> str:
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        response = self.client.invoke(messages)
        return response.content

    def test_connection(self) -> dict:
        try:
            response = self.client.invoke([HumanMessage(content='Hi, respond with "ok" only.')])
            return {'success': True, 'message': f'连接成功，模型: {self.model_name}'}
        except Exception as e:
            return {'success': False, 'message': f'连接失败: {str(e)}'}


class GoogleAdapter(LLMAdapter):
    """Adapter for Google Gemini models."""

    def __init__(self, model_name: str, api_key: str, api_base_url: str = None,
                 max_tokens: int = 4096, temperature: float = 0.7):
        from langchain_google_genai import ChatGoogleGenerativeAI

        kwargs = {
            'model': model_name,
            'google_api_key': api_key,
            'max_output_tokens': max_tokens,
            'temperature': temperature,
        }

        self.client = ChatGoogleGenerativeAI(**kwargs)
        self.model_name = model_name

    def generate(self, prompt: str, system_prompt: str = None, **kwargs) -> str:
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        response = self.client.invoke(messages)
        return response.content

    def test_connection(self) -> dict:
        try:
            response = self.client.invoke([HumanMessage(content='Hi, respond with "ok" only.')])
            return {'success': True, 'message': f'连接成功，模型: {self.model_name}'}
        except Exception as e:
            return {'success': False, 'message': f'连接失败: {str(e)}'}


# ==================== Adapter Factory ====================

ADAPTER_MAP = {
    'openai_compatible': OpenAICompatibleAdapter,
    'anthropic': AnthropicAdapter,
    'google': GoogleAdapter,
}


def get_adapter(config) -> LLMAdapter:
    """Factory: create the appropriate LLM adapter from an AIModelConfig instance.

    The adapter type is determined by looking up the provider in the registry,
    falling back to openai_compatible for unknown providers.

    Args:
        config: AIModelConfig instance with provider, model_name, api_key, etc.

    Returns:
        A configured LLMAdapter instance.
    """
    provider_info = get_provider(config.provider)

    # Determine adapter type from registry, default to openai_compatible
    if provider_info:
        adapter_type = provider_info.get('adapter_type', 'openai_compatible')
    else:
        adapter_type = 'openai_compatible'

    adapter_cls = ADAPTER_MAP.get(adapter_type, OpenAICompatibleAdapter)

    return adapter_cls(
        model_name=config.model_name,
        api_key=config.api_key,
        api_base_url=config.api_base_url,
        max_tokens=config.max_tokens,
        temperature=config.temperature,
    )


def test_adapter_connection(provider: str, model_name: str, api_key: str,
                            api_base_url: str = None, max_tokens: int = 100,
                            temperature: float = 0.1) -> dict:
    """Test connection without saving a config. Used by the "test connection" button.

    Args:
        provider: Provider ID from the registry.
        model_name: Model name to test.
        api_key: API key.
        api_base_url: Optional override for base URL.
        max_tokens: Low value for test to minimize cost.
        temperature: Low value for deterministic test.

    Returns:
        dict with 'success' (bool) and 'message' (str).
    """
    provider_info = get_provider(provider)

    if provider_info:
        adapter_type = provider_info.get('adapter_type', 'openai_compatible')
        if not api_base_url:
            api_base_url = provider_info.get('base_url')
    else:
        adapter_type = 'openai_compatible'

    adapter_cls = ADAPTER_MAP.get(adapter_type, OpenAICompatibleAdapter)

    try:
        adapter = adapter_cls(
            model_name=model_name,
            api_key=api_key,
            api_base_url=api_base_url,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return adapter.test_connection()
    except Exception as e:
        return {'success': False, 'message': f'初始化适配器失败: {str(e)}'}


# ==================== AI Orchestrator ====================

class AIOrchestrator:
    """Orchestrator for common AI testing tasks."""

    @staticmethod
    def generate_test_cases(api_spec: str, adapter: LLMAdapter) -> str:
        """Generate test cases from an API specification."""
        system_prompt = (
            "你是一位专业的软件测试工程师，擅长根据API规范设计全面的测试用例。"
            "请输出结构化的测试用例，每个用例包含：用例编号、用例名称、前置条件、"
            "请求方法、请求参数、预期状态码、预期响应内容。"
        )
        prompt = (
            "请根据以下API规范生成全面的测试用例。\n"
            "要求：\n"
            "1. 包含正常流程测试用例（至少3个）\n"
            "2. 包含边界条件测试用例（至少2个）\n"
            "3. 包含异常/错误场景测试用例（至少3个）\n"
            "4. 包含安全性相关测试用例（至少1个）\n\n"
            f"API规范：\n{api_spec}"
        )
        return adapter.generate(prompt, system_prompt=system_prompt)

    @staticmethod
    def analyze_code(code: str, adapter: LLMAdapter) -> str:
        """Analyze code for potential issues and suggest improvements."""
        system_prompt = (
            "你是一位资深的代码审查专家和测试工程师。"
            "请对代码进行全面分析，重点关注可测试性、潜在Bug和安全性。"
        )
        prompt = (
            "请分析以下代码，并给出详细的分析报告。\n"
            "分析维度：\n"
            "1. 代码质量（命名规范、代码结构、可维护性）\n"
            "2. 潜在Bug和边界问题\n"
            "3. 性能优化建议\n"
            "4. 安全性问题\n"
            "5. 可测试性评估和测试建议\n\n"
            f"代码：\n```{code}```"
        )
        return adapter.generate(prompt, system_prompt=system_prompt)

    @staticmethod
    def generate_web_test_steps(page_description: str, adapter: LLMAdapter) -> str:
        """Generate Playwright test steps from a page description."""
        system_prompt = (
            "你是一位专业的Web自动化测试工程师，精通Playwright框架。"
            "请根据页面描述生成可执行的Playwright测试步骤。"
        )
        prompt = (
            "请根据以下页面描述，生成完整的Playwright自动化测试步骤。\n"
            "要求：\n"
            "1. 生成Python代码格式的Playwright步骤\n"
            "2. 包含页面元素定位策略\n"
            "3. 包含操作和断言\n"
            "4. 包含等待策略和错误处理\n\n"
            f"页面描述：\n{page_description}"
        )
        return adapter.generate(prompt, system_prompt=system_prompt)
