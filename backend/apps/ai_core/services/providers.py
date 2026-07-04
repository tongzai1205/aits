"""
AI Provider Registry - 所有支持的 LLM 供应商预设配置

每个供应商包含:
- id: 唯一标识
- name: 显示名称
- base_url: 默认 API 地址
- adapter_type: 使用的适配器类型 (openai_compatible / anthropic / google)
- models: 推荐模型列表 (id, name, max_tokens, description)
- docs_url: 官方文档链接
"""

PROVIDER_REGISTRY = [
    # ==================== 国际厂商 ====================
    {
        'id': 'openai',
        'name': 'OpenAI',
        'base_url': 'https://api.openai.com/v1',
        'adapter_type': 'openai_compatible',
        'models': [
            {'id': 'gpt-4o', 'name': 'GPT-4o', 'max_tokens': 16384, 'description': '最强多模态模型，推荐用于复杂任务'},
            {'id': 'gpt-4o-mini', 'name': 'GPT-4o Mini', 'max_tokens': 16384, 'description': '高性价比，日常任务首选'},
            {'id': 'gpt-4-turbo', 'name': 'GPT-4 Turbo', 'max_tokens': 4096, 'description': 'GPT-4 增强版'},
            {'id': 'o1', 'name': 'o1', 'max_tokens': 100000, 'description': '推理增强模型，适合复杂逻辑'},
            {'id': 'o1-mini', 'name': 'o1-mini', 'max_tokens': 65536, 'description': '轻量推理模型'},
            {'id': 'o3-mini', 'name': 'o3-mini', 'max_tokens': 100000, 'description': '最新推理模型'},
        ],
        'docs_url': 'https://platform.openai.com/docs/api-reference',
    },
    {
        'id': 'anthropic',
        'name': 'Anthropic (Claude)',
        'base_url': 'https://api.anthropic.com',
        'adapter_type': 'anthropic',
        'models': [
            {'id': 'claude-sonnet-4-20250514', 'name': 'Claude Sonnet 4', 'max_tokens': 8192, 'description': '最新旗舰模型'},
            {'id': 'claude-3-5-sonnet-20241022', 'name': 'Claude 3.5 Sonnet', 'max_tokens': 8192, 'description': '高性价比旗舰'},
            {'id': 'claude-3-opus-20240229', 'name': 'Claude 3 Opus', 'max_tokens': 4096, 'description': '最强推理能力'},
            {'id': 'claude-3-haiku-20240307', 'name': 'Claude 3 Haiku', 'max_tokens': 4096, 'description': '极速轻量模型'},
        ],
        'docs_url': 'https://docs.anthropic.com/en/api',
    },
    {
        'id': 'google',
        'name': 'Google (Gemini)',
        'base_url': '',
        'adapter_type': 'google',
        'models': [
            {'id': 'gemini-2.0-flash', 'name': 'Gemini 2.0 Flash', 'max_tokens': 8192, 'description': '最新快速模型'},
            {'id': 'gemini-1.5-pro', 'name': 'Gemini 1.5 Pro', 'max_tokens': 8192, 'description': '长上下文专业模型'},
            {'id': 'gemini-1.5-flash', 'name': 'Gemini 1.5 Flash', 'max_tokens': 8192, 'description': '高速高性价比'},
        ],
        'docs_url': 'https://ai.google.dev/api',
    },

    # ==================== 国内厂商 ====================
    {
        'id': 'qwen',
        'name': '通义千问 (阿里云)',
        'base_url': 'https://dashscope.aliyuncs.com/compatible-mode/v1',
        'adapter_type': 'openai_compatible',
        'models': [
            {'id': 'qwen-max', 'name': 'Qwen-Max', 'max_tokens': 8192, 'description': '旗舰模型，复杂任务首选'},
            {'id': 'qwen-plus', 'name': 'Qwen-Plus', 'max_tokens': 8192, 'description': '增强版，均衡性能'},
            {'id': 'qwen-turbo', 'name': 'Qwen-Turbo', 'max_tokens': 8192, 'description': '高速模型'},
            {'id': 'qwen-long', 'name': 'Qwen-Long', 'max_tokens': 8192, 'description': '长文本模型，支持100万token'},
            {'id': 'qwen-vl-max', 'name': 'Qwen-VL-Max', 'max_tokens': 8192, 'description': '视觉理解旗舰模型'},
            {'id': 'qwen-vl-plus', 'name': 'Qwen-VL-Plus', 'max_tokens': 8192, 'description': '视觉理解增强模型'},
            {'id': 'qwen-coder-plus', 'name': 'Qwen-Coder-Plus', 'max_tokens': 8192, 'description': '代码生成专用模型'},
        ],
        'docs_url': 'https://help.aliyun.com/zh/model-studio/developer-reference',
    },
    {
        'id': 'deepseek',
        'name': 'DeepSeek',
        'base_url': 'https://api.deepseek.com',
        'adapter_type': 'openai_compatible',
        'models': [
            {'id': 'deepseek-chat', 'name': 'DeepSeek-Chat (V3)', 'max_tokens': 8192, 'description': '对话模型，性价比极高'},
            {'id': 'deepseek-reasoner', 'name': 'DeepSeek-R1', 'max_tokens': 8192, 'description': '推理模型，思维链能力突出'},
        ],
        'docs_url': 'https://platform.deepseek.com/api-docs',
    },
    {
        'id': 'zhipu',
        'name': '智谱AI (GLM)',
        'base_url': 'https://open.bigmodel.cn/api/paas/v4',
        'adapter_type': 'openai_compatible',
        'models': [
            {'id': 'glm-4-plus', 'name': 'GLM-4-Plus', 'max_tokens': 4096, 'description': '旗舰模型'},
            {'id': 'glm-4-flash', 'name': 'GLM-4-Flash', 'max_tokens': 4096, 'description': '免费高速模型'},
            {'id': 'glm-4-long', 'name': 'GLM-4-Long', 'max_tokens': 4096, 'description': '长上下文模型'},
            {'id': 'glm-4v-plus', 'name': 'GLM-4V-Plus', 'max_tokens': 4096, 'description': '视觉理解模型'},
            {'id': 'codegeex-4', 'name': 'CodeGeeX-4', 'max_tokens': 4096, 'description': '代码生成专用'},
        ],
        'docs_url': 'https://open.bigmodel.cn/dev/api',
    },
    {
        'id': 'moonshot',
        'name': '月之暗面 (Kimi)',
        'base_url': 'https://api.moonshot.cn/v1',
        'adapter_type': 'openai_compatible',
        'models': [
            {'id': 'moonshot-v1-128k', 'name': 'Moonshot-v1-128k', 'max_tokens': 8192, 'description': '128K上下文，超长文本'},
            {'id': 'moonshot-v1-32k', 'name': 'Moonshot-v1-32k', 'max_tokens': 8192, 'description': '32K上下文'},
            {'id': 'moonshot-v1-8k', 'name': 'Moonshot-v1-8k', 'max_tokens': 8192, 'description': '8K上下文，快速响应'},
        ],
        'docs_url': 'https://platform.moonshot.cn/docs',
    },
    {
        'id': 'baichuan',
        'name': '百川智能',
        'base_url': 'https://api.baichuan-ai.com/v1',
        'adapter_type': 'openai_compatible',
        'models': [
            {'id': 'Baichuan4', 'name': 'Baichuan-4', 'max_tokens': 4096, 'description': '旗舰模型'},
            {'id': 'Baichuan3-Turbo', 'name': 'Baichuan-3-Turbo', 'max_tokens': 4096, 'description': '高速模型'},
            {'id': 'Baichuan3-Turbo-128k', 'name': 'Baichuan-3-Turbo-128k', 'max_tokens': 4096, 'description': '128K长上下文'},
        ],
        'docs_url': 'https://platform.baichuan-ai.com/docs/api',
    },
    {
        'id': 'yi',
        'name': '零一万物 (Yi)',
        'base_url': 'https://api.lingyiwanwu.com/v1',
        'adapter_type': 'openai_compatible',
        'models': [
            {'id': 'yi-lightning', 'name': 'Yi-Lightning', 'max_tokens': 4096, 'description': '最新旗舰模型'},
            {'id': 'yi-large', 'name': 'Yi-Large', 'max_tokens': 4096, 'description': '大参数旗舰'},
            {'id': 'yi-medium', 'name': 'Yi-Medium', 'max_tokens': 4096, 'description': '均衡性能'},
            {'id': 'yi-vision', 'name': 'Yi-Vision', 'max_tokens': 4096, 'description': '视觉理解模型'},
        ],
        'docs_url': 'https://platform.lingyiwanwu.com/docs',
    },
    {
        'id': 'doubao',
        'name': '字节豆包 (火山引擎)',
        'base_url': 'https://ark.cn-beijing.volces.com/api/v3',
        'adapter_type': 'openai_compatible',
        'models': [
            {'id': 'doubao-pro-32k', 'name': 'Doubao-Pro-32k', 'max_tokens': 4096, 'description': '专业版32K上下文'},
            {'id': 'doubao-pro-128k', 'name': 'Doubao-Pro-128k', 'max_tokens': 4096, 'description': '专业版128K上下文'},
            {'id': 'doubao-lite-32k', 'name': 'Doubao-Lite-32k', 'max_tokens': 4096, 'description': '轻量版高速模型'},
        ],
        'docs_url': 'https://www.volcengine.com/docs/82379',
    },
    {
        'id': 'hunyuan',
        'name': '腾讯混元',
        'base_url': 'https://api.hunyuan.cloud.tencent.com/v1',
        'adapter_type': 'openai_compatible',
        'models': [
            {'id': 'hunyuan-pro', 'name': 'Hunyuan-Pro', 'max_tokens': 4096, 'description': '旗舰模型'},
            {'id': 'hunyuan-standard', 'name': 'Hunyuan-Standard', 'max_tokens': 4096, 'description': '标准版'},
            {'id': 'hunyuan-lite', 'name': 'Hunyuan-Lite', 'max_tokens': 4096, 'description': '轻量高速版'},
        ],
        'docs_url': 'https://cloud.tencent.com/document/product/1729',
    },
    {
        'id': 'minimax',
        'name': 'MiniMax',
        'base_url': 'https://api.minimax.chat/v1',
        'adapter_type': 'openai_compatible',
        'models': [
            {'id': 'abab6.5s-chat', 'name': 'ABAB-6.5s', 'max_tokens': 4096, 'description': '最新旗舰模型'},
            {'id': 'abab6.5-chat', 'name': 'ABAB-6.5', 'max_tokens': 4096, 'description': '专业对话模型'},
            {'id': 'abab5.5-chat', 'name': 'ABAB-5.5', 'max_tokens': 4096, 'description': '经典模型'},
        ],
        'docs_url': 'https://www.minimaxi.com/document/guides',
    },
    {
        'id': 'spark',
        'name': '讯飞星火',
        'base_url': 'https://spark-api-open.xf-yun.com/v1',
        'adapter_type': 'openai_compatible',
        'models': [
            {'id': 'generalv3.5', 'name': 'Spark-3.5', 'max_tokens': 8192, 'description': '最新3.5版本'},
            {'id': 'generalv3', 'name': 'Spark-3.0', 'max_tokens': 8192, 'description': '3.0版本'},
            {'id': '4.0Ultra', 'name': 'Spark-4.0-Ultra', 'max_tokens': 8192, 'description': '旗舰Ultra版本'},
        ],
        'docs_url': 'https://www.xfyun.cn/doc/spark/Web.html',
    },

    # ==================== 本地/自部署 ====================
    {
        'id': 'ollama',
        'name': 'Ollama (本地部署)',
        'base_url': 'http://localhost:11434/v1',
        'adapter_type': 'openai_compatible',
        'models': [
            {'id': 'llama3.1', 'name': 'Llama 3.1', 'max_tokens': 4096, 'description': 'Meta开源模型'},
            {'id': 'qwen2.5', 'name': 'Qwen 2.5', 'max_tokens': 4096, 'description': '通义千问开源版'},
            {'id': 'deepseek-r1', 'name': 'DeepSeek-R1', 'max_tokens': 4096, 'description': 'DeepSeek推理开源版'},
            {'id': 'mistral', 'name': 'Mistral', 'max_tokens': 4096, 'description': 'Mistral开源模型'},
            {'id': 'codellama', 'name': 'Code Llama', 'max_tokens': 4096, 'description': '代码生成专用'},
        ],
        'docs_url': 'https://ollama.com/library',
    },
    {
        'id': 'vllm',
        'name': 'vLLM / 其他兼容',
        'base_url': 'http://localhost:8000/v1',
        'adapter_type': 'openai_compatible',
        'models': [],
        'docs_url': 'https://docs.vllm.ai',
    },
    {
        'id': 'custom',
        'name': '自定义 (OpenAI 兼容)',
        'base_url': '',
        'adapter_type': 'openai_compatible',
        'models': [],
        'docs_url': '',
    },
]


def get_provider(provider_id: str) -> dict | None:
    """Get provider config by ID."""
    for p in PROVIDER_REGISTRY:
        if p['id'] == provider_id:
            return p
    return None


def get_all_providers() -> list[dict]:
    """Get all providers (summary info)."""
    return [
        {
            'id': p['id'],
            'name': p['name'],
            'base_url': p['base_url'],
            'adapter_type': p['adapter_type'],
            'model_count': len(p['models']),
            'docs_url': p['docs_url'],
        }
        for p in PROVIDER_REGISTRY
    ]


def get_provider_choices() -> list[tuple]:
    """Get provider choices for Django model field."""
    return [(p['id'], p['name']) for p in PROVIDER_REGISTRY]


def get_provider_models(provider_id: str) -> list[dict]:
    """Get recommended models for a provider."""
    provider = get_provider(provider_id)
    if provider:
        return provider['models']
    return []
