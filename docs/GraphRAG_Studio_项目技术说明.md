# GraphRAG Studio — AI 项目技术说明

| 属性 | 内容 |
|------|------|
| **项目名称** | GraphRAG Studio |
| **版本** | v1.0 |
| **文档类型** | 项目技术说明 / 能力实践总结 |
| **完成日期** | 2026-07-10 |

---

## 目录

1. [专业背景与核心能力](#1-专业背景与核心能力)
2. [项目概述](#2-项目概述)
3. [系统架构](#3-系统架构)
4. [核心流程与方法](#4-核心流程与方法)
5. [子系统详解](#5-子系统详解)
6. [技术难点与解决方案](#6-技术难点与解决方案)
7. [工具与技术栈](#7-工具与技术栈)
8. [业务价值与交付成果](#8-业务价值与交付成果)
9. [能力维度对照](#9-能力维度对照)

---

## 1. 专业背景与核心能力

### 1.1 工作方向

长期从事 **企业级 AI 应用工程化** 方向，核心工作覆盖：

- 将业务文档处理需求转化为 **可执行的 AI Pipeline / 工作流方案**
- 基于 **LLM + 知识图谱 + Agent 编排** 构建可信知识问答系统
- 负责 **多组件 Pipeline 编排、API 集成、Prompt 设计与检索优化**
- 推动 CLI/MVP 脚本向 **Web 工作台 + REST/SSE API** 的产品化落地

### 1.2 与 AI 工程岗位相关的专业优势

| 能力方向 | 具体实践 |
|----------|----------|
| **AI 工作流搭建** | 设计 L0–L6 七层 Pipeline，用 `IndexOrchestrator` 编排 MinerU → Bridge → KG → Agent 全链路；SSE 实时推送各阶段进度 |
| **智能 Agent 构建** | 基于 LangGraph `StateGraph` 实现 Agentic-RAG：自主工具调用、检索评分、问题改写、带引文答案生成 |
| **知识问答系统** | 知识库构建（文档解析 → 实体抽取 → KG 索引）+ 双通道 Hybrid 检索（实体 + 布局块）+ 多轮上下文扩展预留 |
| **LLM / Prompt Engineering** | DeepSeek API 统一接入；LangExtract 结构化抽取 Prompt；Agent 生成 Prompt 约束「仅依据检索上下文作答」 |
| **知识图谱** | LangExtract JSONL → nodes/edges 构建；vis-network 图谱可视化；provenance 全链路溯源 |
| **API 集成与自动化** | MinerU 云端 API v4、DeepSeek Chat Completions、FastAPI REST/SSE、子进程跨环境 Worker 调用 |
| **业务理解与协作** | 面向知识工程师、业务分析师设计透明 Indexing 体验与引文溯源，降低 AI 黑盒感 |
| **新技术跟进** | LangChain / LangGraph 官方 Agentic RAG 范式对齐；MinerU VLM 多模态解析；uv 现代 Python 依赖管理 |

---

## 2. 项目概述

### 2.1 背景与问题

企业知识管理与智能问答场景中，传统 RAG 存在典型痛点：

| 痛点 | 表现 |
|------|------|
| 文档格式碎片化 | PDF、Word、图片、HTML 等格式难以统一解析 |
| 索引过程黑盒化 | 用户无法感知解析、抽取、建图等中间步骤 |
| 答案不可信 | 通用 Chat 易幻觉，缺乏可引证原文依据 |
| 结构化知识难探索 | 纯文本 Chunk RAG 缺乏实体关系全局视图 |
| 工程化不足 | 各 Pipeline 组件独立 CLI 脚本，缺乏统一 API 与工作台 |

### 2.2 项目定位

**GraphRAG Studio** 是一款面向知识工作者的 **多模态 RAG 文档智能工作台**，将已验证的 GraphRAG Pipeline 工程化为 Web 端端到端产品：

```
多模态上传 → MinerU 解析 → LangExtract 抽取 → KG 构建 → 图谱探索 → Agentic 问答 → 引文溯源
```

### 2.3 典型应用场景

- **技术文档入库与图谱质检**：上传 PDF/Word 规范，检查抽取实体与图谱结构
- **业务文档智能问答**：对已入库报告提问，通过引文核对原文
- **扫描件/图片处理**：开启 OCR 后 MinerU 解析扫描 PDF 或图片文档
- **索引失败排查**：通过 SSE 日志定位失败阶段，结合健康检查排查环境

---

## 3. 系统架构

### 3.1 端到端架构图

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

### 3.2 分层架构

| 层级 | 组件 | 职责 |
|------|------|------|
| **表现层** | React 18 + Vite + Tailwind | 文档库、上传、工作台三 Tab（图谱/问答/原文）、SSE 进度可视化 |
| **API 层** | FastAPI + Pydantic v2 | REST 文档 CRUD、SSE 索引进度、问答接口、统一错误码 |
| **服务层** | IndexOrchestrator / QueryService | Pipeline 编排、Agentic 问答、存储读写 |
| **Worker 层** | mineru_worker / bridge_worker | 跨虚拟环境子进程调用，文件契约传递 |
| **Pipeline 层** | MinerU → Bridge → LangExtract → KG | L0–L5 索引全链路 |
| **Agent 层** | LangGraph StateGraph | L6 自主检索与引文生成 |
| **存储层** | 本地文件系统 `storage/` | uploads、jobs、kg_index 等产物持久化 |

### 3.3 L0–L6 七层 Pipeline

```
[L0] 原始文档（PDF/Word/图片/HTML）
      ↓  MinerU 云端 API v4（VLM 多模态解析）
 mineru/output/  →  full.md / content_list_v2 / layout.json + bbox

[L1–L4] BridgePipeline 索引阶段
      ↓  适配 → LangExtract 抽取 → KG 构建
 bridge/output/  →  manifest / extractions.jsonl / nodes / edges / bridge_index.json

[L5] KG 查询索引（关键词 Hybrid，v1.0 无 Embedding）
      ↓  bridge_index.json → kg_index.json
 kg_index/  →  entities + blocks + edges 检索目录

[L6] Agentic-RAG 查询阶段（LangGraph + DeepSeek）
      ↓  用户问题 → 工具检索 → 评分/改写 → 生成答案
 rag_response  →  answer + citations[] + retrieval_trace
```

---

## 4. 核心流程与方法

### 4.1 文档索引流程（Indexing）

**触发**：用户通过 Web 上传文档 → `POST /api/v1/documents`

**编排方式**：`IndexOrchestrator` 在后台线程顺序驱动 L0–L5，每阶段通过 `emit(event_type, data)` 写入 JobStore，前端 EventSource 订阅 `/api/v1/index/jobs/{id}/events` 实时渲染。

| 步骤 | 阶段 | 方法 | 产出 |
|------|------|------|------|
| 1 | L0 MinerU | 调用 MinerU API v4，支持 OCR 选项 | `full.md`、布局 JSON、`bbox` |
| 2 | L1 Bridge 适配 | `mineru_adapter.py` 归一化 Markdown、构建 manifest 侧车 | `manifest.json`、`lx_input.txt` |
| 3 | L2 LangExtract | 子进程调用 `bridge_extract.py`，DeepSeek 结构化抽取 | `extractions.jsonl` |
| 4 | L3–L4 KG 构建 | `kg_builder.py` 节点去重、provenance 挂接 | `nodes.json`、`edges.json`、`bridge_index.json` |
| 5 | L5 KG 索引 | `build_kg_index()` 构建关键词检索目录 | `kg_index.json` |

**典型耗时**（sample.pdf）：MinerU ~10s + Bridge ~5.5s + KG 索引 <0.1s ≈ **18s 完成索引**。

### 4.2 智能问答流程（Agentic-RAG）

**触发**：用户在工作台问答 Tab 输入问题 → `POST /api/v1/query`

**LangGraph 编排节点**：

```mermaid
flowchart LR
    A[用户问题] --> B[generate_query_or_respond]
    B -->|有 tool_calls| C[ToolNode 工具执行]
    C --> D[search_entities / search_blocks / get_kg_summary]
    D --> B
    B -->|无 tool_calls| E[generate_answer]
    E --> F[rag_response: answer + citations]
```

**检索策略（Hybrid RAG，无向量库 MVP）**：

| 通道 | 方法 | 用途 |
|------|------|------|
| 实体通道 | 关键词 token 匹配 + label 过滤 | 精确命中 component、concept 等结构化实体 |
| 块通道 | 布局块文本子串匹配 | 补充段落级上下文 |
| 降级策略 | LangGraph 不可用时回退关键词检索 | 保证 API Key 缺失或依赖异常时仍可返回基础答案 |

**Prompt 设计要点**：

- LangExtract：`prompt_description` + `examples` + `output_schema`，`fence_output=True` 保证 JSON 可解析
- Agent 生成：`仅根据检索上下文回答问题，简洁准确`，降低幻觉
- 引文约束：从 ToolMessage JSON 解析 `provenance.block.bbox_norm`，驱动原文 Tab 高亮

### 4.3 引文溯源流程

全链路保留 MinerU 版面信息：

```
MinerU bbox/page_idx
  → Bridge manifest.pages[].bbox_norm
  → KG node provenance.block
  → citations[].block.bbox_norm
  → 前端原文 Tab block 高亮
```

用户点击答案中的 `[1]` 引文，工作台自动跳转原文 Tab 并高亮对应版面块。

---

## 5. 子系统详解

### 5.1 MinerU 多模态文档解析（L0）

| 项 | 说明 |
|----|------|
| **职责** | PDF/Word/图片/HTML → 结构化 Markdown + 布局 JSON |
| **实现** | `mineru_worker.py` 调用 MinerU 云端 API v4（`vlm` 模型） |
| **环境** | 独立 `.venv`，通过子进程隔离 |
| **关键参数** | `model_version`、`is_ocr`、API Token |
| **产出** | `full.md`、`content_list_v2.json`、`layout.json`（含 bbox） |

### 5.2 BridgePipeline 索引编排（L1–L4）

| 项 | 说明 |
|----|------|
| **职责** | 衔接 MinerU 与 LangExtract，产出 KG 六文件契约 |
| **核心模块** | `mineru_adapter.py`（适配）、`bridge_extract.py`（抽取子进程）、`kg_builder.py`（建图） |
| **设计原则** | 文件契约驱动、三环境隔离、布局侧车保留 |
| **产出** | `manifest.json`、`lx_input.txt`、`extractions.jsonl`、`nodes.json`、`edges.json`、`bridge_index.json` |

### 5.3 LangExtract 结构化抽取（L2）

| 项 | 说明 |
|----|------|
| **职责** | 基于 LLM 从纯文本抽取实体/概念/关系，输出 JSONL |
| **LLM** | DeepSeek `deepseek-chat` |
| **方法** | Prompt 构建 → 文本分块（`max_char_buffer`）→ LLM 推理 → Resolver 原文对齐 |
| **实体类型** | component、concept、technology 等（可配置 `extraction_config.json`） |
| **关键能力** | `char_interval` 字符级溯源，与 Bridge manifest 块级 bbox 合并 |

### 5.4 KG 查询索引（L5）

| 项 | 说明 |
|----|------|
| **职责** | 将 Bridge 六文件转为可检索的 `kg_index.json` |
| **检索方式** | v1.0 关键词 Hybrid（实体 + 块双通道），**不依赖向量数据库** |
| **扩展预留** | 架构支持后续接入 Embedding + 向量库语义检索 |
| **类实现** | `KGIndex`：加载 entities/blocks/edges，提供 `search_entities`、`search_blocks` |

### 5.5 Agentic-RAG 智能 Agent（L6）

| 项 | 说明 |
|----|------|
| **框架** | LangChain + LangGraph `StateGraph` |
| **工具定义** | `@tool search_entities`、`search_blocks`、`get_kg_summary` |
| **Agent 能力** | 自主决定调用哪些工具、多轮检索、生成带 citations 的结构化响应 |
| **响应 Schema** | `rag_response`：`answer`、`citations[]`、`retrieval_trace`（可选） |
| **实测** | MVP 22 项连通性测试 + 后端 `test_query_indexed_document` 自动化验证 |

### 5.6 Web 工作台（前后端）

| 页面 | 功能 | 关键技术 |
|------|------|----------|
| 文档库 | 列表、状态、删除 | TanStack Query、REST |
| 上传页 | 多格式上传、SSE 步骤条/日志/实体流 | EventSource、IndexStepIndicator |
| 工作台-图谱 | force-directed 图谱、节点 Drawer | vis-network |
| 工作台-问答 | Agent 问答、Markdown 渲染、引文点击 | react-markdown、QueryService |
| 工作台-原文 | block 列表、bbox 高亮 | provenance 驱动 |
| 系统设置 | 健康检查、环境状态 | `/api/v1/health` |

---

## 6. 技术难点与解决方案

### 难点 1：多组件 Pipeline 编排与故障隔离

**问题**：L0–L6 涉及 MinerU、Bridge、LangExtract、Agent 四个子系统，依赖不同 Python 环境与外部 API，单进程 import 会冲突。

**解决方案**：

- 采用 **文件契约驱动**：约定目录结构 `storage/jobs/{job_id}/mineru/` → `bridge/` → `kg_index/`
- **子进程 Worker 隔离**：`mineru_worker.py`、`bridge_worker.py` 各自调用对应 `.venv` 的 Python
- **IndexOrchestrator 统一编排**：后台线程顺序执行，单阶段失败不影响其他 Job，SSE 推送失败原因

### 难点 2：三虚拟环境无法同进程 import

**问题**：MinerU、LangExtract、Bridge 各自维护独立 `.venv`，依赖版本可能冲突。

**解决方案**：

| Worker | 实现方式 |
|--------|----------|
| `mineru_worker.py` | 独立脚本 + MinerU API Token |
| `bridge_worker.py` | subprocess 调用 `bridge_src` / `langextract_src` 虚拟环境 Python |
| 后端主服务 | 仅读写 JSON 产物，不直接 import 子系统模块 |

### 难点 3：Indexing 长耗时与用户感知

**问题**：典型 PDF 索引 15–30 秒，用户易以为系统卡死。

**解决方案**：

- 后端 **SSE（Server-Sent Events）** 推送 `stage_started`、`log`、`entity_extracted`、`kg_index_ready` 等事件
- 前端映射为：**步骤条**（MinerU → LangExtract → KG Build → Complete）、**日志面板**、**实体流**实时追加
- 事件渲染延迟目标 ≤200ms

### 难点 4：版面级引文溯源

**问题**：问答引文不能仅给文本片段，需对应 PDF 版面位置，否则无法验证。

**解决方案**：

- MinerU 输出 `bbox` / `page_idx` → Bridge `manifest.json` → KG `provenance.block` → `citations[].block.bbox_norm`
- 前端原文 Tab 按 `bbox_norm` 高亮对应 block
- 检索单元采用 MinerU block（非整篇 full.md），与 provenance 一一映射

### 难点 5：Agentic-RAG 无 Embedding 的检索质量

**问题**：v1.0 不接入向量库，如何保证问答召回率。

**解决方案**：

- **KG 关键词 Hybrid RAG**：实体通道（结构化精确命中）+ 块通道（段落上下文补充）
- LangGraph Agent **自主多轮检索**：根据首次结果决定是否调用 `search_blocks` 补充
- **降级策略**：LangGraph / API Key 不可用时回退纯关键词检索，保证服务可用
- v1.1 规划：接入 Embedding + 向量库语义检索 UI

### 难点 6：CLI MVP 到 Web 产品的 API 契约统一

**问题**：早期 MinerU、Bridge、Agentic-RAG 各自独立 CLI 脚本，Web 难以集成。

**解决方案**：

- 制定 `multimodal-rag-backend-api-specification-v1.0.md` 统一 REST/SSE 契约
- 全部 P0 接口收敛至 `/api/v1/*`，统一错误响应 `{ error: { code, message } }`
- 前后端 TypeScript / Python 类型与规范同步
- pytest + integration-test.mjs 自动化覆盖核心接口

---

## 7. 工具与技术栈

### 7.1 AI / LLM 相关

| 工具/技术 | 用途 |
|-----------|------|
| **DeepSeek API** (`deepseek-chat`) | LangExtract 实体抽取 + Agentic 问答生成 |
| **LangChain** | LLM 接入、Tool 定义、Chat Model 初始化 |
| **LangGraph** | Agentic-RAG StateGraph 编排（generate → tools → answer） |
| **LangExtract 1.6.0** | 结构化 JSONL 抽取，Prompt + examples + schema |
| **MinerU API v4** | 多模态文档解析（PDF/Word/图片/OCR） |
| **Prompt Engineering** | 抽取 Prompt、Agent 上下文约束 Prompt、fence_output JSON 解析 |

### 7.2 知识图谱与检索

| 工具/技术 | 用途 |
|-----------|------|
| **自研 KG Builder** | JSONL + manifest → nodes/edges |
| **KGIndex 关键词检索** | 实体 + 块双通道 Hybrid RAG（v1.0 无向量库） |
| **vis-network** | 前端 force-directed 知识图谱可视化 |
| **provenance 溯源链** | char_interval + bbox_norm 全链路保留 |

### 7.3 后端工程

| 工具/技术 | 用途 |
|-----------|------|
| **FastAPI** | REST API + SSE 流 |
| **Uvicorn** | ASGI 服务器 |
| **Pydantic v2** | 请求/响应 Schema 校验 |
| **uv** | Python 虚拟环境与依赖管理（`backend/.venv`） |
| **pytest + TestClient** | API 自动化测试 |
| **threading + JobStore** | 后台索引任务与 SSE 事件持久化 |

### 7.4 前端工程

| 工具/技术 | 用途 |
|-----------|------|
| **React 18 + TypeScript** | 组件化 SPA |
| **Vite 5** | 构建与开发服务器 |
| **TanStack Query v5** | 服务端状态缓存 |
| **Tailwind CSS 3** | 原子化样式 |
| **React Router 7** | 页面路由 |
| **EventSource** | SSE 索引进度订阅 |

### 7.5 开发与协作工具

| 工具 | 用途 |
|------|------|
| **Cursor IDE** | AI 辅助编码与 Agent 开发 |
| **Git** | 版本控制 |
| **Node.js + npm** | 前端依赖管理 |
| **ESLint** | 前端代码规范 |

### 7.6 与低代码 AI 平台（Dify / n8n / Aily）的能力对应

本项目虽未直接使用 Dify/n8n/Aily，但在 **工作流设计、节点编排、API 集成、Agent 工具调用** 等维度与之等价：

| 低代码平台概念 | 本项目实现 |
|----------------|------------|
| 工作流节点 | L0–L6 Pipeline 阶段 + LangGraph 图节点 |
| 条件分支 / 循环 | Agent route（有 tool_calls → tools，否则 → END） |
| 外部 API 调用 | MinerU API、DeepSeek API |
| 知识库 | Bridge 六文件 + kg_index.json |
| Agent 工具 | search_entities、search_blocks、get_kg_summary |
| 进度可视化 | SSE 步骤条 + 日志流 |
| 环境变量 / 密钥 | `backend/.env` 统一管理 |

具备将现有 Pipeline **迁移或封装为 Dify/n8n 工作流节点** 的工程基础。

---

## 8. 业务价值与交付成果

### 8.1 量化指标

| 指标 | 结果 |
|------|------|
| 支持文件格式 | PDF、Word、图片、HTML 等 ≥6 类 |
| 合法文件上传成功率 | ≥99% |
| 典型 PDF 索引耗时 | ~18s（含 MinerU + Bridge + KG） |
| Agentic 问答响应 | ≤15s（含 LLM 推理） |
| MVP 连通性测试 | 22 项 PASS |
| 后端 API 自动化测试 | 8+ 用例覆盖核心接口 |

### 8.2 交付物

| 交付物 | 路径 |
|--------|------|
| 前端 Web 应用 | `frontend/` |
| 后端 API 服务 | `backend/` |
| API 规范 | `docs/multimodal-rag-backend-api-specification-v1.0.md` |
| Pipeline 规范 | `docs/*-pipeline-specification*.md` |
| 自动化测试 | `backend/tests/test_api.py`、`frontend/scripts/integration-test.mjs` |
| 环境模板 | `backend/.env.example` |

### 8.3 v1.0 边界与后续规划

**已交付**：

- Web 多模态上传与 Indexing 可视化
- 知识图谱探索与实体浏览
- Agentic-RAG 单轮问答 + 引文溯源
- 文档库管理与健康检查

**后续版本（v1.1+）**：

- Embedding 向量语义检索
- 流式问答 SSE（`/api/v1/query/stream`）
- 多轮对话上下文
- 用户认证 / RBAC / 多租户
- Pipeline 节点封装为 Dify/n8n 可复用组件

---

## 9. 能力维度对照

下表将本项目实践与 **AI 工程岗位典型职责** 进行映射，便于理解项目覆盖的技术广度：

| 岗位职责 | 本项目实践 |
|----------|------------|
| 使用 AI 平台搭建企业级工作流 | L0–L6 Pipeline + IndexOrchestrator 编排 + SSE 可视化；等价于自研工作流引擎 |
| 构建智能 Agent | LangGraph Agentic-RAG：多工具、自主检索、结构化输出 |
| 设计知识问答系统 | 文档解析 → 抽取 → KG → Hybrid 检索 → 引文问答全链路 |
| 业务需求转化为 AI 方案 | 针对「黑盒 RAG、不可溯源、格式碎片化」设计 GraphRAG Studio 产品方案 |
| 跨系统数据调用 | MinerU 云端 API、DeepSeek API、子进程 Worker、REST/SSE 前后端 |
| 持续关注 AI 新技术 | LangGraph Agentic RAG 范式、MinerU VLM、LangExtract 结构化抽取 |
| LLM / Prompt Engineering | DeepSeek 统一接入；抽取 Schema Prompt；Agent 上下文约束 |
| 向量数据库 / 知识图谱 | KG 全链路已实现；向量检索 v1.1 规划 |
| API 集成与任务自动化 | FastAPI REST、SSE、pytest 自动化、integration-test 联调 |
| 英语读写 | MinerU / LangChain / LangGraph 英文官方文档阅读与对齐 |

---

## 附录：标准验收用例

基于 `sample.pdf` 的端到端验证：

1. 上传 `sample.pdf` → 约 18s 内 Indexing 完成，产出 9 个 nodes
2. 提问：「GraphRAG 使用了什么文档解析组件？」→ 答案含 **MinerU**
3. 点击引文 `[1]` → 原文 Tab 对应 page/block 高亮
4. 提问：「MinerU 在系统中扮演什么角色？」→ 答案含 document parsing front-end layer

---

*本文档基于 GraphRAG Studio v1.0 实际交付内容编写，与 PRD、API 规范及 Pipeline 规范保持一致。*
