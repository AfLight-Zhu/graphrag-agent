# GraphRAG Studio 项目总结

| 属性 | 内容 |
|------|------|
| **项目名称** | GraphRAG Studio |
| **版本** | v1.0 |
| **完成日期** | 2026-07-10 |
| **文档类型** | 项目交付总结 |

---

## 目录

1. [项目背景](#1-项目背景)
2. [项目目的](#2-项目目的)
3. [项目难点](#3-项目难点)
4. [解决方案](#4-解决方案)
5. [技术栈](#5-技术栈)
6. [用到工具](#6-用到工具)
7. [开发步骤](#7-开发步骤)
8. [测试](#8-测试)
9. [验收标准](#9-验收标准)

---

## 1. 项目背景

在企业知识管理与智能问答场景中，传统 RAG（检索增强生成）系统普遍存在以下问题：

- **文档格式碎片化**：大量技术文档以 PDF、Word、图片、HTML 等多种形式存在，单一格式解析方案难以覆盖。
- **索引过程黑盒化**：用户上传文档后无法感知解析、抽取、建图等中间步骤，失败时难以定位原因。
- **问答答案不可信**：通用 Chat 模型容易产生幻觉，缺乏可引证、可回溯的原文依据。
- **结构化知识难以探索**：纯文本 Chunk RAG 缺乏全局视图，用户难以理解文档中的实体关系。
- **工程化程度不足**：早期 MVP 以 CLI 脚本为主（MinerU、Bridge、LangExtract 各自独立），缺乏统一的 Web 工作台与 API 契约。

**GraphRAG Studio** 正是在上述背景下，将 GraphRAG-Agent 项目中已验证的多模态 RAG Pipeline（MinerU → BridgePipeline → Agentic-RAG）工程化为一套完整的 **Web 端文档智能工作台**，面向知识工程师、业务分析师等用户群体，提供从文档上传、透明索引、知识图谱探索到可信 Agent 问答的端到端闭环体验。

---

## 2. 项目目的

### 2.1 核心目标

| 编号 | 目标 | 可衡量结果 |
|------|------|------------|
| G1 | 实现多模态文档一站式摄入 | 支持 PDF、Word、图片、HTML 等 ≥6 类格式；合法文件上传成功率 ≥99% |
| G2 | 提供透明可观测的 Indexing 体验 | SSE 实时推送步骤条、日志与实体流；用户可全程跟踪处理进度 |
| G3 | 构建可探索的知识图谱视图 | 索引完成后展示 nodes/edges；节点可点击查看属性与溯源信息 |
| G4 | 交付可信 Agentic 问答 | 答案符合 `rag_response` Schema；引文可跳转原文并高亮对应 block |
| G5 | 前后端 API 契约统一 | 全部 P0 功能对接 `/api/v1/*` REST/SSE 接口；错误码统一处理 |

### 2.2 产品定位

GraphRAG Studio 是一款面向知识工作者的 **多模态 RAG 文档智能工作台**。用户通过 Web 界面上传文档，系统自动完成：

```
多模态上传 → MinerU 解析 → LangExtract 抽取 → KG 构建 → 图谱探索 → Agentic 问答 → 引文溯源
```

### 2.3 典型使用场景

- **技术文档入库与图谱质检**：知识工程师上传 PDF/Word 规范，检查抽取实体与图谱结构。
- **业务文档智能问答**：业务分析师对已入库报告提问，通过引文核对原文。
- **扫描件/图片处理**：开启 OCR 选项后，MinerU 解析扫描 PDF 或图片类文档。
- **索引失败排查**：研发/运维通过 SSE 日志定位失败阶段，结合健康检查排查环境。

---

## 3. 项目难点

### 3.1 多组件 Pipeline 编排

GraphRAG 全链路涉及 **L0–L6 七个层级**（MinerU 解析 → Bridge 适配 → LangExtract 抽取 → KG 构建 → KG 查询索引 → Agentic-RAG 问答），各组件依赖不同的 Python 虚拟环境与外部 API（MinerU 云端、DeepSeek），如何在单一后端服务中可靠编排并隔离故障是首要难点。

### 3.2 三环境隔离与子进程调用

MinerU、LangExtract、Bridge 三个子系统各自维护独立 `.venv`，无法在同一 Python 进程内直接 import。需要通过 **子进程 Worker** 跨环境调用，并保证文件契约（JSON/JSONL）在目录间正确传递。

### 3.3 实时进度可视化

Indexing 过程耗时较长（典型 PDF 约 15–30 秒），用户需要实时感知当前阶段（MinerU 解析中、LangExtract 抽取中、KG 构建中等）。后端需通过 **SSE（Server-Sent Events）** 推送事件，前端需正确映射事件类型到步骤条、日志面板与实体流组件。

### 3.4 版面级引文溯源

问答引文不能仅提供文本片段，还需对应 MinerU 解析出的 **版面位置（bbox_norm）**，使用户点击引文 `[1]` 后能在原文 Tab 中高亮对应 block。这要求从 MinerU → Bridge manifest → KG provenance → citations 全链路保留布局侧车信息。

### 3.5 前后端契约对齐

项目从 CLI MVP 演进为 Web 产品，需制定统一的 REST API 规范（`multimodal-rag-backend-api-specification-v1.0.md`），涵盖文档 CRUD、Job 状态、SSE 事件、问答响应 Schema 等，前后端 TypeScript/Python 类型需与规范同步。

### 3.6 Agentic-RAG 无 Embedding MVP

v1.0 不接入向量数据库，Agent 采用 **KG 关键词 Hybrid RAG**（实体 + 块双通道检索），LangGraph 需实现自主检索、相关性评分、问题改写与带 provenance 引文的答案生成，对 LangChain/LangGraph 编排能力要求较高。

---

## 4. 解决方案

### 4.1 分层架构与 IndexOrchestrator 编排

后端采用 **FastAPI + 服务层 + Worker 层** 架构，`IndexOrchestrator` 在后台线程中顺序驱动 L0–L5 全链路：

```
上传文件 → run_mineru_stage() → run_bridge_stages() → build_kg_index() → 更新文档状态
```

每个阶段通过 `emit(event_type, data)` 回调向 JobStore 写入 SSE 事件，前端订阅 `/api/v1/index/jobs/{id}/events` 实时渲染。

### 4.2 子进程 Worker 隔离

| Worker | 职责 | 实现方式 |
|--------|------|----------|
| `mineru_worker.py` | 调用 MinerU 云端 API v4 解析文档 | 独立脚本 + API Token |
| `bridge_worker.py` | Bridge 适配 → LangExtract 子进程 → KG 构建 | 调用 `bridge_src` / `langextract_src` 虚拟环境 Python |

文件通过约定目录结构传递（`storage/jobs/{job_id}/mineru/` → `bridge/` → `kg_index/`），不共享 Python 进程，避免依赖冲突。

### 4.3 SSE 事件驱动的前端 Indexing UI

前端上传页（`UploadPage`）与任务详情页（`JobDetailPage`）通过 EventSource 订阅 SSE，将事件映射为：

- **步骤条**（`IndexStepIndicator`）：MinerU → LangExtract → KG Build → Complete
- **日志面板**（`ExtractionStream`）：逐条展示 stage/log 事件
- **实体流**：`entity_extracted` 事件实时追加抽取实体

### 4.4 Provenance 全链路保留

MinerU 输出的 `bbox` / `page_idx` 经 Bridge `manifest.json` 写入 KG 节点 `provenance.block`，Agentic-RAG 返回的 `citations[].block.bbox_norm` 驱动工作台原文 Tab 的 block 高亮，实现 **版面级引文溯源**。

### 4.5 统一 API 契约

所有 P0 接口收敛至 `/api/v1/*`：

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/health` | 健康检查 |
| POST | `/api/v1/documents` | 上传并索引 |
| GET | `/api/v1/documents` | 文档列表 |
| GET | `/api/v1/documents/{id}` | 文档详情 |
| GET | `/api/v1/index/jobs/{id}/events` | SSE 索引进度 |
| POST | `/api/v1/query` | Agentic 问答 |
| GET | `/api/v1/documents/{id}/kg/nodes` | 图谱节点 |

统一错误响应格式（`error.code` + `error.message`），前端 Toast 与 TopBar 健康指示器据此展示。

### 4.6 LangGraph Agentic-RAG

查询服务（`query_service.py`）基于 LangGraph `StateGraph` 实现：

- KG 关键词检索（实体 + block 双通道）
- 文档相关性评分与问题改写
- DeepSeek `deepseek-chat` 生成带 `citations[]` 的答案
- 可选 `include_trace` 返回检索轨迹

---

## 5. 技术栈

### 5.1 前端

| 层级 | 技术选型 | 说明 |
|------|----------|------|
| 框架 | React 18 + TypeScript | 组件化 SPA |
| 构建 | Vite 5 | 开发服务器 + 生产构建 |
| 路由 | React Router 7 | 页面路由（文档库、上传、工作台、设置） |
| 数据层 | TanStack Query v5 | 服务端状态缓存与请求管理 |
| 样式 | Tailwind CSS 3 | 原子化 CSS + CSS Variables |
| 图谱 | vis-network 10 | 知识图谱 force-directed 可视化 |
| Markdown | react-markdown | 问答答案渲染 |
| 图标 | Lucide React | UI 图标库 |

### 5.2 后端

| 层级 | 技术选型 | 说明 |
|------|----------|------|
| Web 框架 | FastAPI | REST API + SSE 流 |
| ASGI 服务器 | Uvicorn | 开发与生产部署 |
| 数据校验 | Pydantic v2 | 请求/响应 Schema |
| Agent 编排 | LangChain + LangGraph | Agentic-RAG 查询阶段 |
| 大模型 | DeepSeek API (`deepseek-chat`) | LangExtract 抽取 + 问答生成 |
| 文档解析 | MinerU API v4 (`vlm`) | 多模态 PDF/Office/图片解析 |
| 实体抽取 | LangExtract | 结构化 JSONL 抽取 |
| 依赖管理 | uv + requirements.txt | 独立虚拟环境 `backend/.venv` |
| 测试 | pytest + FastAPI TestClient | API 自动化测试 |

### 5.3 Pipeline 组件（历史 MVP，经 Worker 集成）

| 组件 | 版本/环境 | 职责 |
|------|-----------|------|
| MinerU | 3.4.0，云端 API | L0 文档解析 → Markdown/JSON + bbox |
| BridgePipeline | `bridge_src/.venv` | L1–L4 适配、抽取编排、KG 构建 |
| LangExtract | 1.6.0，`langextract_src/.venv` | L2 实体/概念抽取 |
| Agentic-RAG | LangGraph + DeepSeek | L6 自主检索与引文生成 |

### 5.4 数据存储

v1.0 采用 **本地文件系统** 存储（`backend/storage/`）：

- `uploads/`：原始文件 + 文档元数据（`meta.json`、`documents_index.json`）
- `jobs/`：Indexing Job 产物（mineru/、bridge/、kg_index/、result.json）

---

## 6. 用到工具

### 6.1 开发与构建工具

| 工具 | 用途 |
|------|------|
| **Cursor IDE** | AI 辅助编码、Agent 开发 |
| **Node.js + npm** | 前端依赖管理与构建 |
| **uv** | 后端 Python 虚拟环境与依赖安装 |
| **Git** | 版本控制 |
| **Vite Dev Server** | 前端本地开发（`:5173`，API 代理至 `:8780`） |
| **Uvicorn** | 后端本地开发（`:8780`） |

### 6.2 外部服务与 API

| 服务 | 用途 | 配置项 |
|------|------|--------|
| **MinerU 云端 API** | 多模态文档解析（PDF/Word/图片/OCR） | `MINERU_API_TOKEN` |
| **DeepSeek API** | LangExtract 实体抽取 + Agentic 问答 | `DEEPSEEK_API_KEY` |

### 6.3 测试与质量工具

| 工具 | 用途 |
|------|------|
| **pytest** | 后端 API 单元/集成测试 |
| **FastAPI TestClient** | HTTP 接口模拟测试 |
| **integration-test.mjs** | 前后端联调集成测试脚本 |
| **ESLint** | 前端代码规范检查 |

### 6.4 设计与管理文档

| 文档 | 说明 |
|------|------|
| `GraphRAG_Studio_PRD_1.0.md` | 产品需求文档 |
| `multimodal-rag-backend-api-specification-v1.0.md` | 后端 API 规范 |
| `multimodal-rag-web-prototype-design-v1.0.md` | Web 原型设计 |
| `agentic-rag-pipeline-specification-v1.0.md` | Agentic-RAG Pipeline 规范 |
| `bridge-pipeline-specification-v1.0.md` | BridgePipeline 索引规范 |
| `mineru-pipeline-specification.md` | MinerU 解析规范 |
| `langextract-pipeline-specification.md` | LangExtract 抽取规范 |

---

## 7. 开发步骤

### 7.1 项目结构规划

按规范将前后端代码分离至独立目录：

```
GraphRAG-Agent/
├── frontend/          # React + Vite 前端
├── backend/           # FastAPI 后端
├── docs/              # 规范与 PRD 文档
├── bridge_src/        # BridgePipeline MVP（参考）
├── langextract_src/   # LangExtract MVP（参考）
└── mineru-mvp/        # MinerU MVP（参考）
```

### 7.2 里程碑与交付节奏

| 里程碑 | 周期 | 交付物 |
|--------|------|--------|
| **M1** | 第 1 周 | React 工程脚手架、App Shell、文档库页（P01） |
| **M2** | 第 2 周 | 上传页 + SSE Indexing 可视化（P02） |
| **M3** | 第 3 周 | 工作台图谱 + 问答 + 引文溯源（P03） |
| **M4** | 第 4 周 | 前后端联调、响应式适配、验收测试 |

### 7.3 后端开发步骤

1. **基础设施**：`config.py` 环境变量、`main.py` FastAPI 入口、统一错误处理
2. **存储层**：`DocumentStore`、`JobStore` 文件系统持久化
3. **API 层**：`/api/v1/health`、`/documents`、`/index/jobs`、`/query` 路由
4. **Pipeline 集成**：`mineru_worker`、`bridge_worker`、`kg_index_builder`
5. **编排服务**：`IndexOrchestrator` 后台线程 + SSE 事件发射
6. **查询服务**：`QueryService` + LangGraph Agentic-RAG
7. **测试**：`tests/test_api.py` 覆盖核心接口

### 7.4 前端开发步骤

1. **工程初始化**：Vite + React + TypeScript + Tailwind CSS
2. **布局组件**：`AppShell`、`Sidebar`、`TopBar`、健康状态指示
3. **页面开发**：
   - P01 文档库（`DocumentLibraryPage`）
   - P02 上传与索引（`UploadPage` + SSE 订阅）
   - P03 文档工作台（`WorkspacePage`：图谱 Tab + 问答 Tab + 原文 Tab）
   - P05 系统设置（`SettingsPage`）
4. **API 层**：`api/client.ts`、`documents.ts`、`indexJobs.ts`、query 封装
5. **图谱组件**：`KnowledgeGraphView`（vis-network）
6. **联调与构建**：Vite proxy、`npm run build` 生产构建

### 7.5 环境配置

```bash
# 后端
cd backend
uv venv .venv
.venv\Scripts\activate          # Windows
uv pip install -r requirements.txt
copy .env.example .env          # 填入 MINERU_API_TOKEN、DEEPSEEK_API_KEY
uvicorn app.main:app --host 127.0.0.1 --port 8780 --reload

# 前端
cd frontend
npm install
npm run dev                     # http://localhost:5173
```

---

## 8. 测试

### 8.1 后端 API 自动化测试

使用 **pytest + FastAPI TestClient**，测试文件：`backend/tests/test_api.py`

| 测试用例 | 验证内容 |
|----------|----------|
| `test_health_endpoint` | 健康检查返回 status、version、checks |
| `test_list_documents_empty` | 空文档列表 |
| `test_upload_unsupported_format` | 不支持格式返回 `UNSUPPORTED_FORMAT` |
| `test_upload_file_too_large` | 超大文件返回 `FILE_TOO_LARGE` |
| `test_document_not_found` | 404 与 `DOCUMENT_NOT_FOUND` |
| `test_indexed_document_apis` | 已索引文档的 KG nodes/edges、extractions、blocks |
| `test_query_indexed_document` | 问答返回 answer + citations |
| `test_delete_document` | 文档删除与列表更新 |

运行方式：

```bash
cd backend
pytest tests/ -v
```

每个测试使用独立临时 storage 目录（`isolate_storage` fixture），避免污染运行时数据。

### 8.2 前后端集成测试

脚本：`frontend/scripts/integration-test.mjs`

前提：后端已启动于 `http://127.0.0.1:8780`

```bash
cd frontend
npm run test:integration
# 或
node scripts/integration-test.mjs
```

覆盖：Health、Documents 列表、上传校验、404、已索引文档全量 API、Query 问答、未实现接口 404 验证。

### 8.3 端到端手工测试（标准用例）

基于 `sample.pdf` 的标准验收流程：

1. 上传 `sample.pdf` → 约 18s 内 Indexing 完成，产出 9 个 nodes
2. 提问：「GraphRAG 使用了什么文档解析组件？」→ 答案含 **MinerU**
3. 点击引文 `[1]` → 原文 Tab 对应 page/block 高亮
4. 提问：「MinerU 在系统中扮演什么角色？」→ 答案含 document parsing front-end layer

### 8.4 Pipeline MVP 测试（历史参考）

各 Pipeline 组件在集成前均通过独立 MVP 脚本验证：

- MinerU：`mineru-mvp/run_single.py`
- Bridge：`bridge_src` 本地实测
- Agentic-RAG：`bridge_web_demo/run_agentic_rag_mvp.py`（22 项测试）

---

## 9. 验收标准

### 9.1 P0 功能验收清单

| # | 验收项 | 通过条件 |
|---|--------|----------|
| AC-01 | 多格式上传 | PDF / Word / 图片至少各 1 次成功上传并完成索引 |
| AC-02 | SSE 可视化 | 步骤条、日志、实体流随 SSE 事件实时更新 |
| AC-03 | 文档库 | 列表正确展示 status（pending/running/indexed/failed）与 stats（node_count 等） |
| AC-04 | 图谱展示 | indexed 文档可渲染 nodes/edges；点击节点弹出 Drawer 展示属性 |
| AC-05 | Agentic 问答 | 提问返回 answer；答案含文档中的关键实体（如 MinerU、GraphRAG） |
| AC-06 | 引文溯源 | 点击 `[1]` 后原文 Tab 对应 block 高亮 |
| AC-07 | 错误处理 | 超大文件 / 不支持格式有明确 Toast 提示 |
| AC-08 | 健康指示 | 后端不可用时 TopBar 显示红点，上传入口禁用 |
| AC-09 | API 对齐 | 全部 P0 接口路径与 `multimodal-rag-backend-api-specification-v1.0.md` 一致 |
| AC-10 | 响应式 | 1280px 三栏布局正常；375px 可完成核心问答流程（降级布局） |

### 9.2 非功能性验收

| 类别 | 指标 | 要求 |
|------|------|------|
| 性能 | 首屏加载（文档库） | ≤ 2s（本地网络） |
| 性能 | 上传响应（202 返回） | ≤ 3s |
| 性能 | SSE 事件渲染延迟 | ≤ 200ms |
| 性能 | 图谱渲染（≤100 节点） | ≤ 1s |
| 兼容性 | 浏览器 | Chrome / Edge / Firefox / Safari 最近 2 版 |
| 可用性 | 核心流程点击次数 | 上传 → 索引 → 问答 ≤ 5 次点击 |
| 安全 | 密钥管理 | 不在前端存储 API Key；统一通过 `backend/.env` 管理 |

### 9.3 v1.0 产品边界

**包含：**

- Web 端多模态上传与 Indexing 可视化
- 知识图谱探索与实体浏览
- Agentic-RAG 单轮问答（非流式）
- 引文溯源与原文 block 高亮
- 文档库管理与系统健康状态

**不包含（后续版本）：**

- 用户注册 / 登录 / RBAC
- Embedding 向量语义检索 UI
- 流式问答 SSE（`/api/v1/query/stream`）
- 多租户与权限隔离
- PDF.js 原文预览（v1.1 规划）

### 9.4 交付物清单

| 交付物 | 路径 / 说明 |
|--------|-------------|
| 前端 Web 应用 | `frontend/`（可 `npm run build` 部署） |
| 后端 API 服务 | `backend/`（Uvicorn 启动） |
| API 规范文档 | `docs/multimodal-rag-backend-api-specification-v1.0.md` |
| PRD 文档 | `docs/GraphRAG_Studio_PRD_1.0.md` |
| Pipeline 规范 | `docs/*-pipeline-specification*.md` |
| 环境配置模板 | `backend/.env.example` |
| 自动化测试 | `backend/tests/test_api.py`、`frontend/scripts/integration-test.mjs` |

---

## 附录：端到端架构图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        GraphRAG Studio 端到端架构 v1.0                        │
├─────────────────────────────────────────────────────────────────────────────┤
│  [前端 React]                                                                 │
│    文档库 → 上传页(SSE) → 工作台(图谱/问答/原文) → 系统设置                      │
│         ↕ REST / SSE                                                         │
│  [后端 FastAPI :8780]                                                         │
│    /api/v1/documents | /index/jobs | /query | /health                        │
│         ↓                                                                    │
│  [IndexOrchestrator]                                                          │
│    L0 MinerU Worker → L1–L4 Bridge Worker → L5 KG Index Builder              │
│         ↓                                                                    │
│  [QueryService + LangGraph]                                                   │
│    L6 Agentic-RAG → rag_response (answer + citations)                        │
├─────────────────────────────────────────────────────────────────────────────┤
│  外部依赖：MinerU API v4 | DeepSeek API | 本地 storage/ 文件系统                 │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

*本文档基于 GraphRAG Studio v1.0 实际交付内容编写，与 PRD、API 规范及 Pipeline 规范保持一致。*
