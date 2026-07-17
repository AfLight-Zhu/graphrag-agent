# 多模态 RAG 后端服务架构与 API 规范 v1.0

> **版本**：v1.0（基于现有 MVP 后端实测与规范文档整合）  
> **定位**：GraphRAG-Agent **工程化后端服务**架构设计与 REST/SSE API 契约  
> **上游规范**：[MinerU v1.0](./mineru-pipeline-specification.md_v1.0.md) / [LangExtract v1.0](./langextract_specification-v1.0.md) / [BridgePipeline v1.0](./bridge-pipeline-specification-v1.0.md) / [Agentic-RAG v1.0](./agentic-rag-pipeline-specification-v1.0.md)  
> **现有实现参考**：`bridge_src/api_server.py`、`bridge_src/full_pipeline.py`、`bridge_web_demo/run_agentic_rag_mvp.py`  
> **最后更新**：2026-07-09

---

## 目录

1. [概述与设计目标](#1-概述与设计目标)
2. [系统总体架构](#2-系统总体架构)
3. [服务模块划分](#3-服务模块划分)
4. [多模态输入与 Indexing 链路](#4-多模态输入与-indexing-链路)
5. [核心数据模型](#5-核心数据模型)
6. [API 设计原则](#6-api-设计原则)
7. [Indexing API（索引服务）](#7-indexing-api索引服务)
8. [Query API（Agentic-RAG 问答服务）](#8-query-apiagentic-rag-问答服务)
9. [Document & KG 资源 API](#9-document--kg-资源-api)
10. [SSE 事件规范](#10-sse-事件规范)
11. [错误码与异常处理](#11-错误码与异常处理)
12. [存储与目录布局](#12-存储与目录布局)
13. [安全、配置与部署](#13-安全配置与部署)
14. [与现有 MVP 的映射关系](#14-与现有-mvp-的映射关系)
15. [分阶段落地路线图](#15-分阶段落地路线图)

---

## 1. 概述与设计目标

### 1.1 背景

当前项目已完成端到端 MVP 验证：

| 阶段 | MVP 实现 | 规范文档 |
|------|----------|----------|
| 文档解析 | MinerU 云端 API | [mineru-pipeline-specification.md_v1.0.md](./mineru-pipeline-specification.md_v1.0.md) |
| 知识图谱抽取 | LangExtract + Bridge | [langextract_specification-v1.0.md](./langextract_specification-v1.0.md) / [bridge-pipeline-specification-v1.0.md](./bridge-pipeline-specification-v1.0.md) |
| Agentic 问答 | LangGraph + DeepSeek | [agentic-rag-pipeline-specification-v1.0.md](./agentic-rag-pipeline-specification-v1.0.md) |

现有 `bridge_src/api_server.py` 仅支持 **PDF 上传 + Indexing + 图谱可视化**，尚未工程化 **多格式上传、KG 查询索引、Agentic-RAG 问答 API**。本文档定义统一后端服务架构，作为下一步实现的核心依据。

> **文档别名映射**（用户引用名 → 实际规范文件）  
> - `MinerU_MVP测试配置指南_v1.0.md` → [mineru-pipeline-specification.md_v1.0.md](./mineru-pipeline-specification.md_v1.0.md)  
> - `LangExtract_规范文档-v1.0.md` → [langextract_specification-v1.0.md](./langextract_specification-v1.0.md)

### 1.2 设计目标

| 目标 | 说明 |
|------|------|
| **多模态输入** | 支持 PDF/Office/图片/HTML 等格式上传，自动路由 MinerU 解析参数 |
| **异步 Indexing** | 上传即触发 L0–L5 索引链路，Job 状态可查询、SSE 可订阅 |
| **KG 可查询** | 索引完成后暴露 nodes/edges/extractions/manifest 资源 API |
| **Agentic 问答** | 基于 `kg_index` 的 LangGraph 问答，返回标准 `rag_response` |
| **引文溯源** | 问答响应携带 `citations[].block.bbox_norm`，支持 PDF 版面高亮 |
| **文件契约兼容** | 不破坏 Bridge 六文件 / LangExtract JSONL / rag_response Schema |
| **渐进演进** | 兼容现有 `bridge_src` Web 可视化，平滑扩展 |

### 1.3 非目标（v1.0）

- 用户认证/多租户 RBAC（v1.1 预留 `X-API-Key`）
- Embedding 向量检索（MVP 沿用 `kg_keyword_only`）
- 分布式任务队列（v1.0 使用进程内 Thread + 文件持久化）
- WebSocket（v1.0 使用 SSE）

---

## 2. 系统总体架构

### 2.1 逻辑架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Client（Web / Mobile / SDK）                        │
└───────────────────────────────────┬─────────────────────────────────────────┘
                                    │ HTTPS (REST + SSE)
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    API Gateway Layer（FastAPI 统一入口）                      │
│  /api/v1/documents  /api/v1/index/jobs  /api/v1/query  /api/v1/kg  /health │
└───────────────────────────────────┬─────────────────────────────────────────┘
                                    │
          ┌─────────────────────────┼─────────────────────────┐
          ▼                         ▼                         ▼
┌──────────────────┐   ┌──────────────────────┐   ┌──────────────────────┐
│  Upload Service  │   │  Index Orchestrator  │   │   Query Service      │
│  文件校验/存储    │   │  L0→L4 Pipeline 编排  │   │  L5→L6 Agentic-RAG   │
└────────┬─────────┘   └──────────┬───────────┘   └──────────┬───────────┘
         │                          │                          │
         │              ┌───────────┴───────────┐              │
         │              ▼                       ▼              │
         │     ┌────────────────┐     ┌────────────────┐      │
         │     │ MinerU Worker  │     │ Bridge Worker  │      │
         │     │ (subprocess)   │     │ LX + KG Build  │      │
         │     └────────────────┘     └────────────────┘      │
         │                          │                          │
         └──────────────────────────┼──────────────────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         Storage Layer（文件契约驱动）                           │
│  uploads/  jobs/{id}/mineru/  jobs/{id}/bridge/  jobs/{id}/kg_index/        │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         External Services                                    │
│  MinerU API v4  │  DeepSeek API (LangExtract + LangGraph)                    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 端到端数据流

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI Gateway
    participant UP as Upload Service
    participant IO as Index Orchestrator
    participant MU as MinerU Worker
    participant BR as Bridge Worker
    participant KG as KG Index Builder
    participant QS as Query Service
    participant AG as LangGraph Agent

    C->>API: POST /api/v1/documents (multipart)
    API->>UP: 校验格式/大小，保存 uploads/
    UP-->>API: document_id
    API->>IO: 创建 index_job
    IO->>MU: subprocess run_mvp.py
    MU-->>IO: mineru output/
    IO->>BR: adapt + LangExtract + KG
    BR-->>IO: bridge_index + nodes/edges
    IO->>KG: build kg_index.json
    KG-->>IO: kg_index ready
    IO-->>API: job status=indexed
    API-->>C: 202 { job_id, document_id }

    C->>API: POST /api/v1/query
    API->>QS: run_agentic_query(document_id, question)
    QS->>AG: graph.invoke
    AG-->>QS: rag_response
    QS-->>API: rag_response
    API-->>C: 200 rag_response JSON
```

### 2.3 阶段与 `stage` 标识

| 阶段 | 内部 Pipeline | `stage` 值 | 入口文件 |
|------|--------------|-----------|----------|
| L0 | MinerU | — | `full.md` |
| L1–L4 | BridgePipeline | `graphrag_index` | `bridge_index.json` |
| L5 | KG 查询索引 | `graphrag_query` | `kg_index.json` |
| L6 | Agentic-RAG | — | `rag_response`（运行时） |

---

## 3. 服务模块划分

### 3.1 建议工程目录

```
GraphRAG-Agent/
└── backend/                              # 【新增】统一后端服务
    ├── app/
    │   ├── main.py                         # FastAPI 入口
    │   ├── config.py                       # 环境变量 / 限制配置
    │   ├── api/
    │   │   ├── v1/
    │   │   │   ├── documents.py            # 上传 / 文档元数据
    │   │   │   ├── index_jobs.py           # 索引任务
    │   │   │   ├── query.py                # Agentic 问答
    │   │   │   ├── kg.py                   # 图谱资源
    │   │   │   └── health.py
    │   │   └── deps.py                     # 依赖注入
    │   ├── schemas/                        # Pydantic 请求/响应模型
    │   │   ├── document.py
    │   │   ├── index_job.py
    │   │   ├── extraction.py               # LangExtract JSONL 映射
    │   │   ├── kg.py                       # nodes/edges/manifest
    │   │   └── rag_response.py             # 问答响应
    │   ├── services/
    │   │   ├── upload_service.py
    │   │   ├── index_orchestrator.py       # 封装 full_pipeline + kg build
    │   │   ├── query_service.py            # 封装 run_agentic_rag_mvp 逻辑
    │   │   └── job_store.py                # 迁移自 bridge_src/job_store.py
    │   └── workers/
    │       ├── mineru_worker.py
    │       └── bridge_worker.py
    ├── storage/                            # 运行时数据（gitignore）
    │   ├── uploads/
    │   └── jobs/
    ├── requirements.txt
    └── README.md
```

### 3.2 模块职责

| 模块 | 职责 | 复用现有代码 |
|------|------|-------------|
| `UploadService` | 格式校验、大小限制、`model_version` 路由、文件落盘 | 扩展 `api_server.upload_pdf` |
| `IndexOrchestrator` | Job 生命周期、Pipeline 编排、事件 emit | `full_pipeline.py` + `job_store.py` |
| `KGIndexBuilder` | `bridge_index` → `kg_index.json` | `bridge_web_demo/KGIndex` |
| `QueryService` | 加载 kg_index、编译/缓存 Agent 图、执行问答 | `run_agentic_rag_mvp.py` |
| `JobStore` | 内存 + 文件持久化 Job/Event/Result | `bridge_src/job_store.py` |

---

## 4. 多模态输入与 Indexing 链路

### 4.1 支持的文件格式

依据 [MinerU v1.0 §3.1](./mineru-pipeline-specification.md_v1.0.md)，后端 **Indexing 链路**支持以下格式（精准解析 API）：

| 类别 | 扩展名 | `content_type` 建议 | `model_version` | 说明 |
|------|--------|---------------------|-----------------|------|
| PDF | `.pdf` | `application/pdf` | `vlm` | 默认；含扫描版可设 `is_ocr=true` |
| 图片 | `.png` `.jpg` `.jpeg` `.jp2` `.webp` `.gif` `.bmp` | `image/*` | `vlm` | OCR / 视觉解析 |
| Word | `.doc` `.docx` | Office MIME | `vlm` | 内部可能走 `office` 后端 |
| PowerPoint | `.ppt` `.pptx` | Office MIME | `vlm` | — |
| Excel | `.xls` `.xlsx` | Office MIME | `vlm` | — |
| 网页 | `.html` `.htm` | `text/html` | **`MinerU-HTML`** | **必须**使用 HTML 专用模型 |

### 4.2 输入约束（API 层校验）

| 约束项 | v1.0 后端限制 | MinerU 云端限制 |
|--------|--------------|----------------|
| 单文件大小 | ≤ 200 MB | ≤ 200 MB（精准 API） |
| 页数上限 | ≤ 200 页 | ≤ 200 页 |
| 文件名 | 必须含正确后缀 | 同左 |
| 批量上传 | v1.0 单文件/请求 | 批量 ≤ 50 |

### 4.3 `model_version` 自动路由规则

```python
def resolve_model_version(filename: str, override: str | None = None) -> str:
    if override:
        return override
    ext = Path(filename).suffix.lower()
    if ext in {".html", ".htm"}:
        return "MinerU-HTML"
    return "vlm"  # 默认
```

### 4.4 Indexing 完整链路（L0–L5）

| 步骤 | 阶段 | 动作 | 产出 | SSE 事件 |
|------|------|------|------|----------|
| 1 | 上传 | 保存原始文件 | `uploads/{document_id}/original.*` | `uploaded` |
| 2 | L0 | MinerU 云端解析 | `jobs/{job_id}/mineru/{stem}/` | `mineru_started` → `mineru_done` |
| 3 | L1 | Bridge 适配 | `manifest.json` + `lx_input.txt` | `bridge_adapt_started` → `bridge_adapt_done` |
| 4 | L2 | LangExtract 抽取 | `extractions.jsonl` | `langextract_started` → `langextract_done` |
| 5 | L3 | KG 构建 | `nodes.json` + `edges.json` | `kg_build_started` → `kg_done` |
| 6 | L4 | 索引汇总 | `bridge_index.json` | （含于 kg_done） |
| 7 | L5 | KG 查询索引 | `kg_index.json` | `kg_index_ready` |
| 8 | — | Job 完成 | `result.json` | `completed` |

---

## 5. 核心数据模型

### 5.1 Document（文档元数据）

```json
{
  "document_id": "doc_a1b2c3d4e5f6",
  "source_stem": "report_2026",
  "original_filename": "report_2026.pdf",
  "content_type": "application/pdf",
  "file_size_bytes": 1048576,
  "file_extension": ".pdf",
  "model_version": "vlm",
  "status": "indexed",
  "created_at": "2026-07-09T05:30:00Z",
  "indexed_at": "2026-07-09T05:30:18Z",
  "latest_job_id": "f52948923aba",
  "mineru_uuid": "790efced-6053-41e5-b9bf-75c7d820026a",
  "bridge_document_id": "report_2026_790efced-6053-41e5-b9bf-75c7d820026a"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `document_id` | `string` | ✅ | 后端生成的文档 UUID（12–32 hex） |
| `source_stem` | `string` | ✅ | 文件名去扩展名，用于目录命名 |
| `original_filename` | `string` | ✅ | 用户上传原始文件名 |
| `content_type` | `string` | ✅ | MIME 类型 |
| `file_size_bytes` | `int` | ✅ | 文件大小 |
| `file_extension` | `string` | ✅ | 小写扩展名，含 `.` |
| `model_version` | `string` | ✅ | 实际使用的 MinerU 模型 |
| `status` | `string` | ✅ | 见 §5.5 枚举 |
| `latest_job_id` | `string` | ⬜ | 最近一次索引 Job ID |
| `bridge_document_id` | `string` | ⬜ | Bridge 规范 `{stem}_{mineru_uuid}` |

### 5.2 IndexJob（索引任务）

```json
{
  "job_id": "f52948923aba",
  "document_id": "doc_a1b2c3d4e5f6",
  "status": "completed",
  "stage": "graphrag_query",
  "created_at": "2026-07-09T05:30:00Z",
  "updated_at": "2026-07-09T05:30:18Z",
  "event_count": 42,
  "error": null,
  "stats": {
    "total_elapsed_sec": 18.07,
    "mineru_elapsed_sec": 10.2,
    "bridge_elapsed_sec": 5.5,
    "node_count": 9,
    "edge_count": 0,
    "extraction_count": 9,
    "block_count": 8
  }
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `job_id` | `string` | ✅ | 12 hex（兼容现有 JobStore） |
| `document_id` | `string` | ✅ | 关联 Document |
| `status` | `string` | ✅ | `pending` / `running` / `completed` / `failed` |
| `stage` | `string` | ⬜ | 完成后为 `graphrag_query` |
| `stats` | `object` | ⬜ | 索引统计 |
| `error` | `string\|null` | ⬜ | 失败原因 |

### 5.3 Extraction（LangExtract 实体，API 映射）

对齐 [LangExtract v1.0 §6.4](./langextract_specification-v1.0.md)：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `extraction_class` | `string` | ✅ | 实体类型（Bridge 域：`component`/`concept`/`configuration`/`format`） |
| `extraction_text` | `string` | ✅ | 原文片段 |
| `char_interval` | `object\|null` | ⬜ | `{ start_pos, end_pos }` |
| `alignment_status` | `string\|null` | ⬜ | `match_exact` / `match_fuzzy` 等 |
| `extraction_index` | `int` | ⬜ | 从 1 递增 |
| `group_index` | `int` | ⬜ | 从 0 递增 |
| `attributes` | `object` | ⬜ | 键值属性 |

**Bridge 域 `extractions.jsonl` 文档级包装**：

| 字段 | 类型 | 说明 |
|------|------|------|
| `document_id` | `string` | `{stem}_{mineru_uuid}` |
| `text` | `string` | 适配后全文（`lx_input.txt`） |
| `extractions` | `array` | 上述 Extraction 列表 |

### 5.4 KGNode / KGEdge（图谱 API 映射）

对齐 [Bridge v1.0 §6.3–6.4](./bridge-pipeline-specification-v1.0.md)：

**KGNode**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `id` | `string` | ✅ | `{label}:{name}` |
| `label` | `string` | ✅ | 实体类型 |
| `name` | `string` | ✅ | 实体名称 |
| `properties` | `object` | ✅ | LLM 抽取属性 |
| `provenance` | `object` | ✅ | 含 `document_id`、`char_interval`、`block` |

**KGEdge**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `source` | `string` | ✅ | 源节点名 |
| `target` | `string` | ✅ | 目标节点名 |
| `type` | `string` | ✅ | 关系类型 |
| `properties` | `object` | ⬜ | 关系属性 |
| `provenance` | `object` | ⬜ | 溯源 |

### 5.5 状态枚举

**Document.status / IndexJob.status**：

| 值 | 含义 |
|----|------|
| `pending` | 已创建，未开始 |
| `running` | Pipeline 执行中 |
| `indexed` | Indexing 完成（Document 专用） |
| `completed` | Job 成功完成 |
| `failed` | 失败 |
| `cancelled` | 已取消（v1.1） |

---

## 6. API 设计原则

| 原则 | 说明 |
|------|------|
| **版本前缀** | 所有接口以 `/api/v1/` 开头 |
| **RESTful 资源** | Document / IndexJob / Query 分离 |
| **异步 Indexing** | 上传返回 `202 Accepted` + `job_id` |
| **SSE 进度** | 长任务通过 `/events` 推送 |
| **Schema 稳定** | 响应字段与三份上游规范对齐，扩展字段向后兼容 |
| **Idempotency** | 同一 `document_id` 重复索引产生新 `job_id`（v1.0） |
| **错误透明** | 统一 `{ "error": { "code", "message", "details" } }` |

**通用响应头**：

| Header | 说明 |
|--------|------|
| `X-Request-Id` | 请求追踪 UUID |
| `X-Document-Id` | 文档 ID（Indexing/Query 相关接口） |
| `Content-Type` | `application/json; charset=utf-8` |

---

## 7. Indexing API（索引服务）

### 7.1 上传文档并触发索引

**`POST /api/v1/documents`**

上传多模态文件，校验通过后自动创建 Document 并启动 Indexing Job。

**Content-Type**：`multipart/form-data`

**请求参数**：

| 字段 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| `file` | form | `file` | ✅ | 原始文件 |
| `model_version` | form | `string` | ⬜ | 覆盖自动路由；默认按扩展名 |
| `language` | form | `string` | ⬜ | MinerU OCR 语言，默认 `ch` |
| `enable_table` | form | `bool` | ⬜ | 默认 `true` |
| `enable_formula` | form | `bool` | ⬜ | 默认 `true` |
| `is_ocr` | form | `bool` | ⬜ | 扫描件建议 `true` |
| `data_id` | form | `string` | ⬜ | 业务追踪 ID，≤128 字符 |
| `auto_index` | form | `bool` | ⬜ | 默认 `true`；`false` 仅上传不索引 |

**成功响应 `202 Accepted`**：

```json
{
  "document_id": "doc_a1b2c3d4e5f6",
  "job_id": "f52948923aba",
  "status": "running",
  "message": "文档已上传，Indexing 已启动",
  "original_filename": "report_2026.pdf",
  "file_extension": ".pdf",
  "model_version": "vlm",
  "events_url": "/api/v1/index/jobs/f52948923aba/events",
  "status_url": "/api/v1/index/jobs/f52948923aba"
}
```

**错误响应**：

| HTTP | code | 场景 |
|------|------|------|
| 400 | `UNSUPPORTED_FORMAT` | 扩展名不在白名单 |
| 400 | `FILE_TOO_LARGE` | 超过 200MB |
| 400 | `INVALID_MODEL_VERSION` | HTML 文件未用 MinerU-HTML |
| 503 | `MINERU_UNAVAILABLE` | MinerU Token 未配置 |

---

### 7.2 查询索引任务状态

**`GET /api/v1/index/jobs/{job_id}`**

**响应 `200 OK`**：

```json
{
  "job_id": "f52948923aba",
  "document_id": "doc_a1b2c3d4e5f6",
  "status": "running",
  "stage": null,
  "created_at": 1752048600.0,
  "event_count": 15,
  "error": null
}
```

---

### 7.3 订阅索引进度（SSE）

**`GET /api/v1/index/jobs/{job_id}/events`**

**Response**：`text/event-stream`

**事件格式**（兼容现有 `bridge_src/api_server.py`）：

```
data: {"type":"mineru_started","data":{"message":"..."},"ts":1752048601.2}

data: {"type":"extraction","data":{"extraction_class":"component","extraction_text":"MinerU"},"ts":1752048605.8}

data: {"type":"completed","data":{"job_id":"...","node_count":9},"ts":1752048618.0}

data: {"type":"stream_end","data":{"status":"completed"},"ts":0}
```

---

### 7.4 获取索引完整结果

**`GET /api/v1/index/jobs/{job_id}/result`**

仅当 `status=completed` 时返回 `200`；否则 `409 Conflict`。

**响应 `200 OK`**：

```json
{
  "schema_version": "1.0",
  "job_id": "f52948923aba",
  "document_id": "doc_a1b2c3d4e5f6",
  "stage": "graphrag_query",
  "bridge_index": {
    "schema_version": "1.0",
    "pipeline": "BridgePipeline",
    "stage": "graphrag_index",
    "source_stem": "report_2026",
    "document_id": "report_2026_790efced-6053-41e5-b9bf-75c7d820026a",
    "kg_summary": {
      "node_count": 9,
      "edge_count": 0,
      "grounded_node_count": 9
    }
  },
  "kg_index_summary": {
    "index_strategy": "kg_keyword_only",
    "entity_count": 9,
    "block_count": 8,
    "edge_count": 0
  },
  "extractions": {
    "document_id": "report_2026_790efced-6053-41e5-b9bf-75c7d820026a",
    "text": "...",
    "extractions": [
      {
        "extraction_class": "component",
        "extraction_text": "MinerU",
        "char_interval": { "start_pos": 3, "end_pos": 9 },
        "alignment_status": "match_exact",
        "attributes": { "role": "cloud parsing pipeline" }
      }
    ]
  },
  "nodes": [ "..." ],
  "edges": [],
  "stats": {
    "total_elapsed_sec": 18.07,
    "mineru_elapsed_sec": 10.2,
    "bridge_elapsed_sec": 5.5,
    "node_count": 9,
    "edge_count": 0,
    "extraction_count": 9
  },
  "files": {
    "bridge_index": "/storage/jobs/f52948923aba/bridge/bridge_index.json",
    "kg_index": "/storage/jobs/f52948923aba/kg_index/kg_index.json",
    "manifest": "/storage/jobs/f52948923aba/bridge/manifest.json"
  }
}
```

> `extractions` 结构对齐 LangExtract JSONL 单行格式；`nodes`/`edges` 对齐 Bridge 规范；`bridge_index`/`kg_index_summary` 为索引入口摘要。

---

### 7.5 对已有文档重新索引

**`POST /api/v1/documents/{document_id}/index`**

**请求 Body（JSON，可选）**：

```json
{
  "model_version": "vlm",
  "language": "ch",
  "force": true
}
```

**响应 `202 Accepted`**：同 §7.1，产生新 `job_id`。

---

### 7.6 兼容旧版 Pipeline API（过渡期）

现有 Web 可视化使用的接口保留别名，内部转发至 v1：

| 旧路径 | 新路径 | 说明 |
|--------|--------|------|
| `POST /api/pipeline/upload` | `POST /api/v1/documents` | 仅 PDF；逐步废弃 |
| `GET /api/pipeline/jobs/{id}` | `GET /api/v1/index/jobs/{id}` | — |
| `GET /api/pipeline/jobs/{id}/events` | `GET /api/v1/index/jobs/{id}/events` | — |
| `GET /api/pipeline/jobs/{id}/result` | `GET /api/v1/index/jobs/{id}/result` | — |

---

## 8. Query API（Agentic-RAG 问答服务）

### 8.1 单轮问答

**`POST /api/v1/query`**

基于已索引文档的 KG 进行 Agentic-RAG 问答，返回 [rag_response](./agentic-rag-pipeline-specification-v1.0.md#9-问答响应输出规范rag_response) 标准结构。

**请求 Body**：

```json
{
  "document_id": "doc_a1b2c3d4e5f6",
  "question": "GraphRAG 使用了什么文档解析组件？",
  "options": {
    "stream": false,
    "include_trace": true
  }
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `document_id` | `string` | ✅ | 已索引文档 ID |
| `question` | `string` | ✅ | 用户问题，非空 UTF-8 |
| `job_id` | `string` | ⬜ | 指定索引 Job（默认 `latest_job_id`） |
| `options.stream` | `bool` | ⬜ | 默认 `false`；`true` 走 SSE |
| `options.include_trace` | `bool` | ⬜ | 默认 `true`；是否返回 `retrieval_trace` |

**前置条件**：Document.status = `indexed` 且 `kg_index.json` 存在。

**响应 `200 OK`**（对齐 Agentic-RAG v1.0 §9）：

```json
{
  "schema_version": "1.0",
  "document_id": "doc_a1b2c3d4e5f6",
  "job_id": "f52948923aba",
  "question": "GraphRAG 使用了什么文档解析组件？",
  "answer": "GraphRAG 使用了 MinerU 作为文档解析前端组件。该解析器将 PDF 转换为 Markdown 和结构化 JSON 输出。",
  "citations": [
    {
      "node_id": "component:MinerU",
      "name": "MinerU",
      "document_id": "report_2026_790efced-6053-41e5-b9bf-75c7d820026a",
      "source_stem": "report_2026",
      "char_interval": { "start_pos": 3, "end_pos": 9 },
      "retrieval_source": "entity_search",
      "block": {
        "page_idx": 0,
        "bbox_norm": [47, 38, 396, 59],
        "block_type": "title"
      }
    }
  ],
  "retrieval_trace": {
    "attempts": 0,
    "message_count": 4,
    "tools_called": ["search_entities", "search_blocks"]
  },
  "elapsed_sec": 4.2
}
```

**`citations[]` 字段约束**（完整定义见 Agentic-RAG 规范 §9.3）：

| 字段 | 类型 | 必填 | 约束 |
|------|------|------|------|
| `node_id` | `string\|null` | ⬜ | 实体检索时 `{label}:{name}` |
| `name` | `string` | ✅ | 非空 |
| `document_id` | `string\|null` | ⬜ | `{stem}_{mineru_uuid}` |
| `source_stem` | `string\|null` | ⬜ | 源文档 stem |
| `char_interval` | `object\|null` | ⬜ | `{ start_pos: int≥0, end_pos: int }` |
| `retrieval_source` | `string` | ✅ | `entity_search` \| `block_search` |
| `block` | `object\|null` | ⬜ | `page_idx` + `bbox_norm[4]`（0–1000） |

**错误响应**：

| HTTP | code | 场景 |
|------|------|------|
| 404 | `DOCUMENT_NOT_FOUND` | document_id 不存在 |
| 409 | `DOCUMENT_NOT_INDEXED` | 文档尚未完成索引 |
| 503 | `LLM_UNAVAILABLE` | DeepSeek API 不可用 |

---

### 8.2 流式问答（SSE）

**`POST /api/v1/query/stream`**

请求 Body 同 §8.1（`options.stream` 忽略，恒为流式）。

**Response**：`text/event-stream`

| 事件 type | data 内容 |
|-----------|-----------|
| `retrieval_start` | `{ "tool": "search_blocks", "query": "..." }` |
| `retrieval_result` | `{ "hit_count": 3 }` |
| `grade_result` | `{ "binary_score": "yes" }` |
| `token` | `{ "content": "GraphRAG" }` |
| `citations` | `{ "citations": [...] }` |
| `done` | 完整 `rag_response` |
| `error` | `{ "code": "...", "message": "..." }` |

---

### 8.3 多轮对话（v1.1 预留）

**`POST /api/v1/query/sessions`**

```json
{
  "document_id": "doc_a1b2c3d4e5f6",
  "thread_id": "session-001"
}
```

**`POST /api/v1/query/sessions/{thread_id}/messages`**

使用 LangGraph Checkpointer 持久化多轮上下文（v1.0 不实现，API 预留）。

---

## 9. Document & KG 资源 API

### 9.1 文档列表

**`GET /api/v1/documents`**

**Query**：`status`, `limit`（默认 20）, `offset`

**响应**：

```json
{
  "items": [
    {
      "document_id": "doc_a1b2c3d4e5f6",
      "original_filename": "report_2026.pdf",
      "status": "indexed",
      "created_at": "2026-07-09T05:30:00Z",
      "stats": { "node_count": 9, "block_count": 8 }
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

---

### 9.2 文档详情

**`GET /api/v1/documents/{document_id}`**

返回 §5.1 Document 完整元数据 + 最新索引摘要。

---

### 9.3 获取知识图谱节点

**`GET /api/v1/documents/{document_id}/kg/nodes`**

**Query**：`label`（过滤实体类型）, `q`（关键词）

**响应**：`KGNode[]`（Bridge `nodes.json` 格式）

---

### 9.4 获取知识图谱边

**`GET /api/v1/documents/{document_id}/kg/edges`**

**响应**：`KGEdge[]`

---

### 9.5 获取 LangExtract 抽取结果

**`GET /api/v1/documents/{document_id}/extractions`**

**响应**：LangExtract JSONL 文档级对象（§5.3）

---

### 9.6 获取 MinerU 布局块（引文高亮）

**`GET /api/v1/documents/{document_id}/blocks`**

**Query**：`page_idx`, `q`

**响应**：

```json
{
  "document_id": "doc_a1b2c3d4e5f6",
  "blocks": [
    {
      "page_idx": 0,
      "block_type": "paragraph",
      "text": "GraphRAG uses MinerU as the document parsing front-end layer.",
      "bbox_norm": [45, 164, 949, 210],
      "source_file": "790efced-6053-41e5-b9bf-75c7d820026a_content_list_v2.json"
    }
  ]
}
```

> 数据源：`manifest.pages[].blocks[]` 或 `kg_index.json.blocks[]`。

---

### 9.7 下载原始文件

**`GET /api/v1/documents/{document_id}/file`**

返回原始上传文件（`Content-Disposition: attachment`）。

---

### 9.8 获取 Markdown 主文本

**`GET /api/v1/documents/{document_id}/content/markdown`**

返回 MinerU `full.md` 或 Bridge 适配后 `lx_input.txt`（Query 参数 `source=mineru|normalized`）。

---

## 10. SSE 事件规范

### 10.1 Indexing 事件清单

| type | 阶段 | data 关键字段 | 说明 |
|------|------|--------------|------|
| `uploaded` | 上传 | `filename`, `size`, `content_type` | 文件已保存 |
| `mineru_started` | L0 | `pdf`, `model_version` | MinerU 启动 |
| `mineru_log` | L0 | `line` | MinerU 控制台输出 |
| `mineru_done` | L0 | `mineru_output_dir` | 解析完成 |
| `bridge_adapt_started` | L1 | `message` | 适配开始 |
| `bridge_adapt_done` | L1 | `document_id`, `page_count_v2` | manifest 就绪 |
| `langextract_started` | L2 | `model` | 抽取开始 |
| `langextract_log` | L2 | `line` | 抽取日志 |
| `langextract_done` | L2 | `extraction_count` | 抽取完成 |
| `extraction` | L2 | `extraction_class`, `extraction_text`, `attributes` | 单条实体（实时） |
| `kg_build_started` | L3 | `message` | KG 构建开始 |
| `kg_done` | L3 | `node_count`, `edge_count`, `grounded_node_count` | KG 完成 |
| `kg_index_ready` | L5 | `entity_count`, `block_count` | 查询索引就绪 |
| `completed` | — | `job_id`, `elapsed_sec`, `node_count` | 全流程完成 |
| `error` | — | `message`, `code` | 失败 |
| `stream_end` | — | `status` | SSE 流结束 |

### 10.2 Query 流式事件清单

| type | data | 说明 |
|------|------|------|
| `retrieval_start` | `tool`, `query` | Agent 调用工具 |
| `retrieval_result` | `tool`, `hit_count` | 工具返回 |
| `grade_result` | `binary_score` | 相关性评分 |
| `token` | `content` | 答案 token 流 |
| `citations` | `citations[]` | 引文列表 |
| `done` | 完整 `rag_response` | 问答完成 |
| `error` | `code`, `message` | 失败 |

---

## 11. 错误码与异常处理

### 11.1 统一错误响应格式

```json
{
  "error": {
    "code": "UNSUPPORTED_FORMAT",
    "message": "不支持的文件格式: .exe",
    "details": {
      "allowed_extensions": [".pdf", ".docx", ".png", "..."]
    },
    "request_id": "req_8f3a2b1c"
  }
}
```

### 11.2 错误码表

| code | HTTP | 说明 |
|------|------|------|
| `UNSUPPORTED_FORMAT` | 400 | 文件扩展名不在白名单 |
| `FILE_TOO_LARGE` | 400 | 超过大小限制 |
| `INVALID_MODEL_VERSION` | 400 | 格式与 model_version 不匹配 |
| `INVALID_REQUEST` | 400 | 请求体校验失败 |
| `DOCUMENT_NOT_FOUND` | 404 | 文档不存在 |
| `JOB_NOT_FOUND` | 404 | 索引任务不存在 |
| `DOCUMENT_NOT_INDEXED` | 409 | 文档未完成索引 |
| `JOB_NOT_COMPLETED` | 409 | 任务尚未完成 |
| `MINERU_FAILED` | 502 | MinerU 解析失败 |
| `LANGEXTRACT_FAILED` | 502 | LangExtract 抽取失败 |
| `LLM_UNAVAILABLE` | 503 | DeepSeek 不可用 |
| `MINERU_UNAVAILABLE` | 503 | MinerU Token 未配置 |
| `INTERNAL_ERROR` | 500 | 未预期错误 |

---

## 12. 存储与目录布局

### 12.1 Job 目录结构（扩展现有 `bridge_src/jobs/`）

```
storage/
├── uploads/
│   └── {document_id}/
│       ├── meta.json                   # Document 元数据
│       └── original.{ext}              # 原始上传文件
└── jobs/
    └── {job_id}/
        ├── events.jsonl                # SSE 事件持久化
        ├── result.json                 # 索引完整结果
        ├── mineru/
        │   └── {stem}/                 # MinerU 解压产出
        │       ├── full.md
        │       ├── *_content_list_v2.json
        │       └── layout.json
        ├── bridge/                     # Bridge 六文件
        │   ├── manifest.json
        │   ├── lx_input.txt
        │   ├── extractions.jsonl
        │   ├── nodes.json
        │   ├── edges.json
        │   └── bridge_index.json
        └── kg_index/
            └── kg_index.json           # 查询索引入口
```

### 12.2 文件契约不变性

| 目录 | 文件数 | 规范依据 |
|------|--------|----------|
| `bridge/` | 6 | Bridge v1.0 §6.1 |
| `bridge/extractions.jsonl` | 1 行 JSON | LangExtract v1.0 §6.3 |
| `kg_index/kg_index.json` | 1 | Agentic-RAG v1.0 §6 |

---

## 13. 安全、配置与部署

### 13.1 环境变量

| 变量 | 必填 | 说明 |
|------|------|------|
| `MINERU_API_TOKEN` | ✅ | MinerU 云端 Token |
| `DEEPSEEK_API_KEY` | ✅ | LangExtract + Agentic-RAG |
| `OPENAI_BASE_URL` | ⬜ | 默认 `https://api.deepseek.com` |
| `STORAGE_ROOT` | ⬜ | 默认 `./storage` |
| `MAX_UPLOAD_BYTES` | ⬜ | 默认 `209715200`（200MB） |
| `CORS_ORIGINS` | ⬜ | 默认 `*`（生产环境应限制） |
| `API_HOST` / `API_PORT` | ⬜ | 默认 `127.0.0.1:8780` |

### 13.2 部署架构（v1.0 单机）

```
┌─────────────────────────────────────────┐
│  uvicorn backend.app.main:app           │
│  --host 0.0.0.0 --port 8780             │
│                                         │
│  子进程:                                │
│    mineru_mvp/.venv  → MinerU           │
│    langextract_src/.venv → LangExtract  │
│    bridge_src modules → 适配/KG         │
│    LangChain/LangGraph → Query          │
└─────────────────────────────────────────┘
```

### 13.3 健康检查

**`GET /api/v1/health`**

```json
{
  "status": "ok",
  "version": "1.0.0",
  "checks": {
    "mineru_token": true,
    "deepseek_api": true,
    "storage_writable": true,
    "mineru_venv": true,
    "langextract_venv": true
  }
}
```

---

## 14. 与现有 MVP 的映射关系

| 现有 MVP | 后端服务映射 |
|----------|-------------|
| `bridge_src/api_server.py` `POST /api/pipeline/upload` | `POST /api/v1/documents`（扩展多格式） |
| `bridge_src/full_pipeline.py` | `IndexOrchestrator.run()` |
| `bridge_src/job_store.py` | `JobStore`（扩展 document_id） |
| `bridge_web_demo/run_agentic_rag_mvp.py` `KGIndex` | `KGIndexBuilder` |
| `bridge_web_demo/run_agentic_rag_mvp.py` `build_agentic_rag_graph` | `QueryService` Agent 缓存 |
| `bridge_web_demo/run_agentic_rag_mvp.py` `run_agentic_query` | `POST /api/v1/query` 响应体 |

---

## 15. 分阶段落地路线图

### Phase A — 基础 Indexing API（1–2 周）

- [ ] 创建 `backend/` 工程骨架
- [ ] 实现 `POST /api/v1/documents`（多格式校验 + MinerU 参数路由）
- [ ] 迁移 `full_pipeline` + `JobStore` + SSE
- [ ] 实现 `GET /api/v1/index/jobs/*` 系列
- [ ] 兼容旧 `/api/pipeline/*` 别名

### Phase B — KG 资源 API（1 周）

- [ ] Indexing 完成后自动构建 `kg_index.json`
- [ ] 实现 `/api/v1/documents/{id}/kg/*`、`/extractions`、`/blocks`
- [ ] Pydantic Schema 对齐 LangExtract / Bridge 规范

### Phase C — Agentic-RAG Query API（1–2 周）

- [ ] 实现 `POST /api/v1/query`（返回标准 `rag_response`）
- [ ] Agent 图实例缓存（按 document_id）
- [ ] 实现 `POST /api/v1/query/stream` SSE

### Phase D — 生产化（2–3 周）

- [ ] 认证（API Key / JWT）
- [ ] 任务队列（Celery / Redis）
- [ ] 可选 Embedding 混合检索
- [ ] OpenAPI 文档自动生成（`/docs`）

---

## 附录：API 端点速查

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/v1/documents` | 上传文件并触发 Indexing |
| `GET` | `/api/v1/documents` | 文档列表 |
| `GET` | `/api/v1/documents/{id}` | 文档详情 |
| `POST` | `/api/v1/documents/{id}/index` | 重新索引 |
| `GET` | `/api/v1/documents/{id}/file` | 下载原文件 |
| `GET` | `/api/v1/documents/{id}/content/markdown` | Markdown 文本 |
| `GET` | `/api/v1/documents/{id}/kg/nodes` | 图谱节点 |
| `GET` | `/api/v1/documents/{id}/kg/edges` | 图谱边 |
| `GET` | `/api/v1/documents/{id}/extractions` | LangExtract 结果 |
| `GET` | `/api/v1/documents/{id}/blocks` | MinerU 布局块 |
| `GET` | `/api/v1/index/jobs/{id}` | 索引任务状态 |
| `GET` | `/api/v1/index/jobs/{id}/events` | Indexing SSE |
| `GET` | `/api/v1/index/jobs/{id}/result` | 索引完整结果 |
| `POST` | `/api/v1/query` | Agentic-RAG 问答 |
| `POST` | `/api/v1/query/stream` | 流式问答 SSE |
| `GET` | `/api/v1/health` | 健康检查 |

---

**规范文档**：[agentic-rag-pipeline-specification-v1.0.md](./agentic-rag-pipeline-specification-v1.0.md)  
**现有 Web 参考**：`bridge_src/web/index.html`  
**建议服务端口**：`8780`（与现有 Visualizer `8766` 区分）
