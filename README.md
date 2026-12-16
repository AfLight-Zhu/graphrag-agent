# GraphRAG Studio

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009485?logo=fastapi&logoColor=white) ![LangGraph](https://img.shields.io/badge/LangGraph-0.2%2B-111827) ![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white) ![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

<p align="center">
  <strong>多模态 RAG 文档智能工作台 · Multimodal RAG Document Intelligence Workbench</strong>
</p>

<p align="center">
  <em>上传文档 → 自动解析 → 知识图谱构建 → Agentic 智能问答（含引文溯源）</em>
</p>

> **GraphRAG Studio** 是一款面向知识工作者的多模态 RAG 文档智能工作台。用户通过 Web 界面上传 PDF、Office、图片、HTML 等文档，系统自动完成文档解析 (MinerU)、知识图谱抽取 (LangExtract)、索引构建 (BridgePipeline)，并基于 LangGraph Agent 提供**可溯源、可验证**的智能问答能力。
>
> GraphRAG Studio is a multimodal RAG document intelligence workbench for knowledge workers. Upload documents (PDF, Office, images, HTML) via the web UI — the system automatically parses, extracts knowledge graphs, builds indexes, and provides agentic Q&A with citation traceability.

---

## 项目架构 · Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Frontend (React)                  │
│         ┌──────────┬────────────┬──────────┐         │
│         │ 文档库    │  上传与索引 │ 工作台    │         │
│         │ (P01)    │  (P02)     │ (P03)    │         │
│         └────┬─────┴─────┬──────┴────┬─────┘         │
│              │           │           │               │
├──────────────┴───────────┴───────────┴───────────────┤
│               Backend (FastAPI)                       │
│                                                      │
│   ┌─────────────────┐    ┌──────────────────────┐    │
│   │ Document Store   │    │   Job Store          │    │
│   │ (文件 JSON)      │    │   (文件 JSON + SSE)  │    │
│   └────────┬────────┘    └──────────┬───────────┘    │
│            │                        │                │
│   ┌────────┴────────────────────────┴───────────┐    │
│   │           Index Orchestrator (L0-L5)         │    │
│   └────────┬──────┬────────────┬──────┬─────────┘    │
│            │      │            │      │              │
│            ▼      ▼            ▼      ▼              │
│   ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐       │
│   │ MinerU │ │ Bridge │ │KG Build│ │KG Index│       │
│   │  Worker│ │ Worker │ │        │ │ Builder│       │
│   └────────┘ └────────┘ └────────┘ └────────┘       │
│            │                                          │
│   ┌────────┴────────────────────────────────────┐    │
│   │         Query Service (L6)                   │    │
│   │   LangGraph Agent + DeepSeek LLM             │    │
│   └─────────────────────────────────────────────┘    │
├──────────────────────────────────────────────────────┤
│               External Services                      │
│   ┌──────────────┐  ┌──────────────────────┐         │
│   │  MinerU Cloud│  │  DeepSeek / OpenAI   │         │
│   │  (文档解析)   │  │  (LLM)               │         │
│   └──────────────┘  └──────────────────────┘         │
└──────────────────────────────────────────────────────┘
```

### 流水线阶段 · Pipeline Stages

| 阶段 | 组件 | 描述 |
|------|------|------|
| **L0** | MinerU | 云端多格式文档解析（PDF / Office / 图片 / HTML） |
| **L1-L4** | BridgePipeline | MinerU 适配 → LangExtract 实体抽取 → KG 构建 |
| **L5** | KG Index | 知识图谱查询索引构建 |
| **L6** | Agentic-RAG | LangGraph Agent 驱动的可溯源智能问答 |

---

## 技术栈 · Tech Stack

| 层 | 技术 |
|----|------|
| **后端框架** | Python 3.12+, FastAPI, Uvicorn |
| **后端存储** | 文件 JSON（无数据库依赖） |
| **Agentic RAG** | LangChain ≥0.3.0, LangGraph ≥0.2.0, langchain-deepseek |
| **文档解析** | MinerU Cloud API |
| **实体抽取** | LangExtract (DeepSeek-chat LLM) |
| **前端框架** | React 18 + TypeScript |
| **前端构建** | Vite 5 |
| **路由** | React Router 7 |
| **数据获取** | TanStack Query v5 |
| **样式** | Tailwind CSS 3 |
| **图谱可视化** | vis-network 10 |
| **图标** | Lucide React |
| **包管理** | npm (前端) / uv (后端 Python) |
| **进程模型** | 三隔离 venv 子进程架构 |
| **异步通信** | Server-Sent Events (SSE) |

---

## 快速开始 · Quick Start

### 前置条件 · Prerequisites

- Python 3.12+
- Node.js 18+
- [uv](https://docs.astral.sh/uv/) 包管理器
- MinerU Cloud API Token
- DeepSeek API Key（或兼容 OpenAI API）

### 1. 后端 · Backend

```bash
# 进入后端目录
cd backend

# 使用 uv 创建虚拟环境
uv venv .venv

# Windows 激活
.venv\Scripts\activate

# 安装依赖
uv pip install -r requirements.txt

# 配置环境变量
copy .env.example .env
# 编辑 .env，填入 MINERU_API_TOKEN 和 DEEPSEEK_API_KEY

# 启动服务（默认 127.0.0.1:8780）
python -m uvicorn app.main:app --host 127.0.0.1 --port 8780 --reload

# 或使用启动脚本
python run.py
```

### 2. 前端 · Frontend

```bash
# 进入前端目录（另一终端）
cd frontend

# 安装依赖
npm install

# 启动开发服务器（默认 localhost:5173，API 代理至 8780）
npm run dev
```

### 3. 外部子进程环境（索引链路需要）

```bash
# MinerU 子环境
cd mineru-mvp
uv venv .venv
uv pip install -r requirements.txt

# LangExtract 子环境
cd ../langextract_src
uv venv .venv
uv pip install -r requirements.txt
```

启动成功后访问：

| 用途 | 地址 |
|------|------|
| 前端 Web | http://localhost:5173 |
| 后端健康检查 | http://127.0.0.1:8780/api/v1/health |
| Swagger API 文档 | http://127.0.0.1:8780/docs |

---

## 目录结构 · Directory Structure

```
graphrag-agent/
├── backend/                    # FastAPI 后端服务
│   ├── app/
│   │   ├── main.py            # FastAPI 入口
│   │   ├── config.py          # 环境变量配置
│   │   ├── api/v1/            # REST API 路由
│   │   │   ├── documents.py   # 文档 CRUD + KG 资源
│   │   │   ├── health.py      # 健康检查
│   │   │   ├── index_jobs.py  # 索引任务 + SSE
│   │   │   └── query.py       # Agentic 问答
│   │   ├── services/          # 业务服务层
│   │   │   ├── document_store.py
│   │   │   ├── index_orchestrator.py  # L0-L5 编排
│   │   │   ├── job_store.py
│   │   │   ├── kg_index_builder.py
│   │   │   ├── query_service.py       # Agentic-RAG
│   │   │   └── upload_service.py
│   │   ├── pipeline/          # 流水线模块
│   │   │   ├── mineru_adapter.py
│   │   │   ├── bridge_extract.py
│   │   │   └── kg_builder.py
│   │   └── workers/           # 子进程 Worker
│   │       ├── mineru_worker.py
│   │       └── bridge_worker.py
│   ├── config/
│   │   └── extraction_config.json  # LLM 抽取配置
│   ├── storage/               # 运行时数据 (gitignored)
│   ├── tests/
│   └── requirements.txt
│
├── frontend/                   # React + Vite 前端
│   ├── src/
│   │   ├── pages/             # 页面组件
│   │   │   ├── DocumentLibraryPage.tsx   # P01 文档库
│   │   │   ├── UploadPage.tsx            # P02 上传索引
│   │   │   ├── WorkspacePage.tsx         # P03 工作台
│   │   │   ├── SettingsPage.tsx          # P05 设置
│   │   │   └── NotFoundPage.tsx          # P06 错误页
│   │   ├── components/        # UI / 业务组件
│   │   │   ├── upload/       # 上传与索引组件
│   │   │   ├── workspace/    # 工作台组件（图谱/聊天/原文）
│   │   │   ├── layout/       # 布局组件
│   │   │   ├── documents/    # 文档卡片
│   │   │   └── ui/           # 通用 UI 组件
│   │   ├── api/              # REST 客户端
│   │   ├── hooks/            # 自定义 Hooks
│   │   ├── lib/              # 工具函数
│   │   ├── types/            # TypeScript 类型
│   │   └── context/          # React Context
│   ├── index.html
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   └── package.json
│
├── mineru-mvp/                 # MinerU 客户端 (隔离 venv)
├── langextract_src/            # LangExtract 环境 (隔离 venv)
│
├── bridge_src/                 # BridgePipeline 原型 (历史)
├── bridge_web_demo/            # Agentic-RAG 原型 (历史)
│
└── docs/                       # 所有规范文档
    ├── GraphRAG_Studio_PRD_1.0.md
    ├── multimodal-rag-backend-api-specification-v1.0.md
    ├── bridge-pipeline-specification-v1.0.md
    ├── agentic-rag-pipeline-specification-v1.0.md
    ├── mineru-pipeline-specification.md_v1.0.md
    ├── langextract_specification-v1.0.md
    └── design/
```

---

## 页面路由 · Pages

| 路由 | 页面 | 描述 |
|------|------|------|
| `/documents` | P01 文档库 | 文档管理主入口 |
| `/upload` | P02 上传与索引 | 多格式上传 + Indexing 实时可视化 |
| `/documents/:id` | P03 工作台 | 图谱 + 原文 + 问答三栏集成 |
| `/settings` | P05 系统设置 | API 配置 + 健康检查 |
| `*` | P06 错误页 | 404 友好提示 |

---

## 核心功能 · Key Features

### 📄 多模态上传
- 支持 PDF、Word、Excel、PPT、图片、HTML 六种格式
- 拖拽上传 + 前端校验（格式 / 大小）
- 高级选项：OCR、表格/公式识别

### 🔄 透明索引可视化
- 实时 SSE 事件驱动步骤条（5 步）
- 滚动日志面板（MinerU / LangExtract 输出）
- 流式实体卡片呈现
- 索引完成自动跳转工作台

### 🕸️ 知识图谱探索
- vis-network 力导向图可视化
- 节点类型色标（component / concept / configuration / format）
- 节点点击查看详情 + 原文溯源

### 💬 Agentic 智能问答
- LangGraph Agent 驱动的 KG 问答
- 强制引文溯源（citation chips）
- 引文跳转原文块高亮（bbox 坐标驱动）
- 检索轨迹可展开查看

### ⚙️ 系统健康监控
- 实时健康检查（MinerU Token / DeepSeek API / 存储 / 子进程）
- 全局健康状态指示器

---

## API 端点 · API Endpoints

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/v1/health` | 健康检查 |
| `POST` | `/api/v1/documents` | 上传文档并触发索引 |
| `GET` | `/api/v1/documents` | 文档列表 |
| `GET` | `/api/v1/documents/{id}` | 文档详情 |
| `GET` | `/api/v1/documents/{id}/kg/nodes` | 图谱节点 |
| `GET` | `/api/v1/documents/{id}/kg/edges` | 图谱边 |
| `GET` | `/api/v1/documents/{id}/extractions` | 抽取实体列表 |
| `GET` | `/api/v1/documents/{id}/blocks` | 原文块数据 |
| `GET` | `/api/v1/documents/{id}/content/markdown` | Markdown 原文 |
| `GET` | `/api/v1/documents/{id}/file` | 原文件下载 |
| `POST` | `/api/v1/documents/{id}/index` | 重新索引 |
| `GET` | `/api/v1/index/jobs/{id}` | 索引任务状态 |
| `GET` | `/api/v1/index/jobs/{id}/events` | SSE 索引进度 |
| `GET` | `/api/v1/index/jobs/{id}/result` | 索引结果 |
| `POST` | `/api/v1/query` | Agentic 问答 |

---

## 环境变量 · Environment Variables

见各目录 `.env.example`：

- [backend/.env.example](backend/.env.example) — 后端配置模板
- [mineru-mvp/.env.example](mineru-mvp/.env.example) — MinerU 配置
- [langextract_src/.env.example](langextract_src/.env.example) — LangExtract 配置

关键变量（`backend/.env`）：

| 变量 | 说明 | 必填 |
|------|------|------|
| `MINERU_API_TOKEN` | MinerU 云端 Token | ✅ |
| `DEEPSEEK_API_KEY` | DeepSeek LLM Key | ✅ |
| `API_HOST` / `API_PORT` | 监听地址（默认 127.0.0.1:8780） | ❌ |
| `MAX_UPLOAD_BYTES` | 上传限制 200MB | ❌ |

---

## 架构特色 · Architecture Highlights

- **三隔离 Python 环境**：MinerU、LangExtract、后端各使用独立 venv，通过子进程通信，依赖互不污染。
- **文件契约驱动**：流水线阶段通过 JSON 文件（manifest / extractions / nodes / edges）传递数据，无进程内耦合。
- **无数据库**：所有状态持久化为扁平 JSON 文件。
- **SSE 实时推送**：16 种索引进度事件 + 流式实体展现。
- **可扩展设计**：预留 Docker / 向量搜索 / 多轮对话 / 认证等 v1.1+ 能力。

---

## 开发 · Development

```bash
# 运行后端测试
cd backend && pytest tests/ -v

# 运行端到端联调检查（需先启动后端）
cd backend && python tests/live_api_check.py

# 前端构建
cd frontend && npm run build

# 前端预览
cd frontend && npm run preview
```

---

## 文档 · Documentation

项目规范文档位于 [docs/](./docs/) 目录：

| 文档 | 描述 |
|------|------|
| [PRD 1.0](docs/GraphRAG_Studio_PRD_1.0.md) | 产品需求文档 |
| [后端 API 规范](docs/multimodal-rag-backend-api-specification-v1.0.md) | REST + SSE API 完整规范 |
| [BridgePipeline 规范](docs/bridge-pipeline-specification-v1.0.md) | L1-L4 流水线规范 |
| [Agentic-RAG 规范](docs/agentic-rag-pipeline-specification-v1.0.md) | L6 智能问答规范 |
| [MinerU 规范](docs/mineru-pipeline-specification.md_v1.0.md) | 文档解析规范 |
| [LangExtract 规范](docs/langextract_specification-v1.0.md) | 实体抽取规范 |

---

## 版本规划 · Roadmap

| 版本 | 范围 | 状态 |
|------|------|------|
| **v1.0** | Web MVP：上传、SSE 索引、图谱、非流式问答、原文高亮 | ✅ 进行中 |
| v1.1 | 流式问答 SSE、PDF.js 预览、任务详情页、侧边栏搜索 | 📋 规划中 |
| v1.2 | 多轮对话 Thread、API Key 认证、图谱大图优化 | 📋 规划中 |

---

## 测试 · Testing

测试分为两层，均不需要真实业务数据：

| 层级 | 命令 | 说明 |
|------|------|------|
| 离线检查（推荐先跑） | `python -m pytest backend/tests/test_offline.py -q` | 纯标准库 `unittest` 用例，不导入需要 API Key 的模块；未安装 pytest 时可运行 `python -m unittest discover -s backend/tests -p "test_offline.py" -v` |
| API 集成测试 | `cd backend && pytest tests/test_api.py -v` | 依赖 FastAPI / httpx 等后端依赖，覆盖健康检查、文档 CRUD、索引任务与问答；真实索引链路仍需 MinerU / DeepSeek 配置 |

离线测试校验仓库结构、许可与文档章节、`.env.example` 仅含占位符，以及 `app/config.py` 中可安全执行的纯函数（`_is_placeholder_secret`、`resolve_model_version` 等）。CI 定义使用同一套离线检查，不依赖任何外部服务或密钥，详见 [ci/github-actions/ci.yml](ci/github-actions/ci.yml)（按文件内说明启用后生效）。

## 演示材料 · Demo

前端路由、可访问地址、健康检查 `curl` 示例与截图清单见 [docs/demo/README.md](docs/demo/README.md)。仓库不附带伪造截图；带真实数据的界面截图需在配置 MinerU / DeepSeek Key 后运行前端截取。

## 致谢 · Acknowledgements

项目依赖与许可证来源见 [ATTRIBUTIONS.md](ATTRIBUTIONS.md)。参与贡献请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)，变更记录见 [CHANGELOG.md](CHANGELOG.md)，安全议题的提交方式见 [SECURITY.md](SECURITY.md)。

## 许可 · License

本项目采用 MIT 许可证，详见 [LICENSE](LICENSE)。
