# AITS - AI 驱动的智能测试平台

AITS（AI-driven Intelligent Testing System）是一个基于 Django + Vue 3 的全栈智能测试平台，集成 AI 能力，支持 HTTP 接口测试、Web UI 自动化测试、API 测试、定时任务调度以及 CI/CD 集成。

## 技术栈

**后端：** Django 5 + Django REST Framework + Celery + PostgreSQL + Redis

**前端：** Vue 3 + Vite + Element Plus + Pinia

**部署：** Docker Compose + Nginx

**AI 集成：** LangChain + LangGraph + ChromaDB，支持 OpenAI、Anthropic、通义千问、DeepSeek、智谱等国内外主流模型

## 功能模块

- **项目管理** — 多项目隔离，每个项目独立配置测试资源
- **测试用例管理** — 用例的创建、编辑、分组与标签管理
- **HTTP 测试** — 接口集合、测试套件、环境变量管理，支持一键执行
- **API 测试** — API 接口自动化测试
- **Web 测试** — Web UI 自动化测试
- **AI 配置** — 多模型接入配置，支持国际/国内厂商及本地部署模型
- **AI 知识库** — 基于 RAG 的智能问答与测试辅助
- **定时任务** — Cron 表达式调度，支持 Allure 报告生成与 Jenkins CI/CD 集成
- **仪表盘** — 项目概览与测试数据统计

## 快速开始

### 环境要求

- Docker & Docker Compose
- Git

### 安装部署

```bash
# 克隆项目
git clone https://github.com/<your-username>/aits.git
cd aits

# 复制环境变量配置
cp .env.example .env
# 编辑 .env 文件，修改数据库密码等配置

# 构建并启动所有服务
docker compose up -d --build

# 执行数据库迁移
docker compose exec backend python manage.py migrate

# 创建超级用户
docker compose exec backend python manage.py createsuperuser
```

启动完成后访问 `http://localhost:88` 即可使用。

### 服务端口

| 服务 | 端口 |
|------|------|
| Nginx（前端 + API 代理） | 88 |
| Django Backend | 8000 |
| PostgreSQL | 5432 |
| Redis | 6379 |

### 开发模式

```bash
# 后端开发
cd backend
pip install -r requirements.txt
python manage.py runserver 0.0.0.0:8000

# 前端开发
cd frontend
npm install
npm run dev
```

## CI/CD 集成

平台支持通过 CI/CD 令牌与 Jenkins 等外部系统集成：

1. 在「定时任务」页面点击「CI/CD 令牌」创建令牌
2. 在 Jenkins Pipeline 中使用令牌调用平台 API 触发测试执行
3. 测试完成后自动生成 Allure 报告

示例 Jenkins Pipeline 代码见平台令牌创建后的提示说明。

## 项目结构

```
aits/
├── backend/                # Django 后端
│   ├── apps/
│   │   ├── ai_core/        # AI 核心（模型管理、知识库、Agent）
│   │   ├── api_tests/      # API 测试
│   │   ├── dashboard/      # 仪表盘
│   │   ├── http_tests/     # HTTP 接口测试
│   │   ├── knowledge_base/ # 知识库
│   │   ├── projects/       # 项目管理
│   │   ├── scheduled_tasks/# 定时任务 & CI/CD
│   │   ├── test_cases/     # 测试用例
│   │   ├── users/          # 用户认证
│   │   ── web_tests/      # Web UI 测试
│   ├── common/             # 公共模块（分页、权限、响应封装）
│   ├── config/             # Django 配置
│   ├── requirements.txt
│   └── manage.py
├── frontend/               # Vue 3 前端
│   ├── src/
│   │   ├── api/            # API 请求封装
│   │   ├── components/     # 公共组件
│   │   ├── layouts/        # 布局组件
│   │   ├── router/         # 路由配置
│   │   ├── stores/         # Pinia 状态管理
│   │   ├── views/          # 页面组件
│   │   └── utils/          # 工具函数
│   └── package.json
├── nginx/                  # Nginx 配置
├── docker-compose.yml
└── .env.example
```

## 许可证

MIT License
