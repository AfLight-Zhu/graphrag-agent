# 系统架构说明 · Architecture

本文描述 GraphRAG Studio 的真实运行时结构，依据 `backend/app/` 与 `frontend/src/` 现有代码整理。文中路径均相对仓库根目录。

## 一、系统分层架构

```mermaid
flowchart TB
    subgraph FE["前端层 · React 18 + Vite 5"]
        F1["/documents 文档库"]
        F2["/upload 上传与索引"]
        F3["/documents/:documentId 工作台"]
        F4["/jobs/:jobId 任务详情"]
        F5["/settings 设置"]
        FSSE["SSE 客户端 · lib/sse.ts + hooks/useIndexSSE.ts"]
    end

    subgraph API["接入层 · backend/app/api"]
        R1["health.py · GET /api/v1/health"]
        R2["documents.py · 文档 CRUD / KG 资源"]
        R3["index_jobs.py · 任务状态 / SSE 事件流"]
        R4["query.py · POST /api/v1/query"]
        MW["main.py · CORS / Request-Id / 异常处理"]
    end

    subgraph SVC["业务层 · backend/app/services"]
        S1["DocumentStore · 文档元数据 JSON"]
        S2["JobStore · 任务状态 / 事件 / 结果"]
        S3["IndexOrchestrator · L0–L5 编排"]
        S4["QueryService · 检索 / 问答 / 引文"]
        S5["KGIndexBuilder · kg_index.json"]
    end

    subgraph PROC["子进程层 · 独立 venv"]
        W1["mineru-mvp/.venv · run_mvp.py（L0 解析）"]
        W2["langextract_src/.venv · bridge_extract.py（抽取）"]
    end

    subgraph FS["文件契约 · backend/storage/"]
        D1["uploads/&lt;doc_id&gt;/meta.json + 原文件"]
        D2["jobs/&lt;job_id&gt;/mineru/full.md"]
        D3["jobs/&lt;job_id&gt;/bridge/<br/>manifest.json / lx_input.txt / extractions.jsonl<br/>nodes.json / edges.json / bridge_index.json"]
        D4["jobs/&lt;job_id&gt;/kg_index/kg_index.json"]
        D5["jobs/&lt;job_id&gt;/events.jsonl / result.json / job_meta.json"]
    end

    subgraph EXT["外部服务（需密钥，非必需）"]
        E1["MinerU Cloud"]
        E2["DeepSeek / OpenAI 兼容 LLM"]
    end

    FE -->|"REST / SSE，Vite 代理 /api"| API
    API --> SVC
    S3 -->|"subprocess.Popen / run"| W1
    S3 -->|"subprocess.run"| W2
    W1 -->|"调用"| E1
    W2 -->|"LangExtract 调用"| E2
    W1 --> D2
    W2 --> D3
    S1 --> D1
    S2 --> D5
    S5 --> D4
    S4 -->|"读取 KG 索引"| D4
    S4 -->|"有 Key 时 LangGraph Agent；否则关键词降级"| E2
    R3 -->|"轮询 JobStore 事件并推送"| FSSE
```

后端入口 `backend/app/main.py` 创建 FastAPI 应用，注册 CORS 中间件、请求 ID 中间件、`ApiError` 异常处理器，并在启动时确保 `STORAGE_ROOT` / `UPLOADS_ROOT` / `JOBS_ROOT` 三个目录存在，随后挂载四个 v1 路由与一个 legacy 兼容路由。

## 二、文档索引与问答时序

```mermaid
sequenceDiagram
    autonumber
    actor U as 用户
    participant FE as 前端 · /upload 与工作台
    participant API as FastAPI · index_jobs / query
    participant ST as JobStore / DocumentStore
    participant OR as IndexOrchestrator（后台线程）
    participant MU as MinerU Worker（独立 venv）
    participant LX as LangExtract Worker（独立 venv）
    participant KG as KGIndexBuilder
    participant QS as QueryService / LangGraph

    U->>FE: 上传文档（PDF / Office / 图片 / HTML）
    FE->>API: POST /api/v1/documents
    API->>ST: 写入 uploads/&lt;doc_id&gt;/meta.json
    API->>OR: start_indexing(doc_id, file)
    OR->>ST: create_job → job_id，status=running
    OR-->>API: 立即返回 job_id

    OR->>MU: run_mineru_stage(input, jobs/&lt;id&gt;/mineru)
    MU->>ST: emit mineru_started / mineru_log
    MU->>MU: 子进程调用 MinerU Cloud，写 full.md
    MU->>ST: emit mineru_done
    OR->>LX: run_bridge_stages(full.md, bridge/)
    LX->>ST: emit bridge_adapt_started / bridge_adapt_done
    LX->>LX: 写 manifest.json + lx_input.txt，子进程执行 LangExtract
    LX->>ST: emit langextract_started / extraction / langextract_done
    LX->>LX: 写 nodes.json / edges.json / bridge_index.json
    LX->>ST: emit kg_build_started / kg_done
    OR->>KG: build_kg_index(bridge/, kg_index/)
    KG->>ST: emit kg_index_ready + 写 kg_index.json
    OR->>ST: set_result(...) → status=completed，emit completed

    FE->>API: GET /api/v1/index/jobs/&lt;id&gt;/events
    loop 每 0.4 秒轮询
        API->>ST: 读取新增 events
        API-->>FE: text/event-stream · data: {...}
    end
    API-->>FE: stream_end（completed / failed）

    U->>FE: 在工作台提问
    FE->>API: POST /api/v1/query
    API->>QS: query(doc_id, question, include_trace)
    QS->>ST: 读取 meta 与 kg_index.json / bridge 产物
    alt 配置了有效 LLM Key
        QS->>QS: LangGraph Agent 调用 search_entities / search_blocks 工具
        QS-->>API: answer + citations + retrieval_trace
    else 无 Key 或依赖缺失
        QS->>QS: 关键词检索实体与文本块并生成引文（keyword_fallback）
        QS-->>API: answer + citations + retrieval_trace
    end
    API-->>FE: JSON 响应，前端渲染引文并高亮原文块
```

## 三、关键设计决策

### 1. 为什么采用三隔离 venv

后端、`mineru-mvp/`、`langextract_src/` 各有独立虚拟环境，由 `backend/app/config.py` 中的 `mineru_python()` 与 `langextract_python()` 定位解释器（可用 `MINERU_PYTHON` / `LANGEXTRACT_PYTHON` 覆盖）。

- **依赖冲突隔离**：MinerU 客户端、LangExtract 运行时与 FastAPI 服务的第三方依赖版本要求不同，同环境安装容易产生解析冲突；进程级隔离让各模块独立升级。
- **故障域隔离**：索引链路的子进程异常只影响当前任务，不会使 Web 服务进程崩溃；Worker 通过退出码与日志向上汇报错误。
- **可替换性**：只需替换解释器路径或脚本目录环境变量，即可接入另一份实现，无需改动业务层。
- **代价**：启动子进程有额外开销，因此索引在 `IndexOrchestrator` 中以 daemon 线程异步执行，请求侧立即返回 `job_id`。

### 2. 为什么采用文件契约

流水线各阶段将上述 JSON / Markdown 文件写入 `backend/storage/jobs/<job_id>/`，而不是在进程间传递大对象。

- **阶段解耦**：上游产物是落盘文件，下游只依赖路径与固定文件名，便于单独调试或重跑某一阶段。
- **可观测与可恢复**：`events.jsonl`、`job_meta.json`、`result.json` 记录完整状态，服务重启后 `JobStore._load()` 可从磁盘重建任务。
- **统一数据形态**：实体、边、原文块与引文坐标都有稳定结构，查询层可直接读取 `kg_index.json` 完成检索与溯源，无需再次调用外部服务。
- **低依赖**：无需数据库或消息队列，符合本项目零外部存储依赖的定位。

### 3. 为什么使用 SSE 推送进度

`index_jobs.py` 的 `/events` 端点返回 `StreamingResponse(media_type="text/event-stream")`，按 0.4 秒间隔从 `JobStore` 读取新增事件，任务进入 `completed` / `failed` 后发送 `stream_end` 并关闭流。

- **单向需求匹配**：索引进度只需服务端到客户端的单向推送，SSE 比 WebSocket 更轻，且复用普通 HTTP 端口与现有 CORS 配置。
- **实现简单可靠**：事件追加到 `events.jsonl` 的同时写入内存列表，推送端只需按索引增量发送；客户端断线后可携带已读偏移重新拉取。
- **零额外组件**：FastAPI 原生支持，不需要 Redis Pub/Sub 等中间件；事件类型（`mineru_started`、`extraction`、`kg_index_ready`、`error` 等）由 Worker 显式发出，前端步骤条与日志面板按类型渲染。

## 四、相关文档

- 产品需求：[GraphRAG_Studio_PRD_1.0.md](GraphRAG_Studio_PRD_1.0.md)
- 后端 API 规范：[multimodal-rag-backend-api-specification-v1.0.md](multimodal-rag-backend-api-specification-v1.0.md)
- 流水线规范：[bridge-pipeline-specification-v1.0.md](bridge-pipeline-specification-v1.0.md)、[agentic-rag-pipeline-specification-v1.0.md](agentic-rag-pipeline-specification-v1.0.md)
- 演示材料：[demo/README.md](demo/README.md)
