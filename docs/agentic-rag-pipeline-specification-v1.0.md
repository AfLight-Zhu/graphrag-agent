# Agentic-RAG Pipeline 规范文档 v1.0

> **版本**：v1.0（基于 `run_agentic_rag_mvp.py` 本地 MVP 实测校验）  
> **流程定位**：GraphRAG **查询阶段核心流程**（MinerU/Bridge 索引产物 → KG 查询索引 → LangGraph Agentic-RAG 问答）  
> **上游规范**：[BridgePipeline v1.0](./bridge-pipeline-specification-v1.0.md) / [MinerU v1.0](./mineru-pipeline-specification.md_v1.0.md) / [LangExtract v1.0](./langextract_specification-v1.0.md)  
> **LangChain 参考**：[Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag) / [Retrieval § Agentic RAG](https://docs.langchain.com/oss/python/langchain/retrieval#agentic-rag)  
> **实测环境**：Python 3.12.8；MinerU `3.4.0`（`_backend=hybrid`）；LangChain `1.3.12`；LangGraph `1.2.8`；langchain-deepseek `1.1.0`；DeepSeek `deepseek-chat`  
> **MVP 脚本**：`bridge_web_demo/run_agentic_rag_mvp.py`  
> **最后更新**：2026-07-09

---

## 目录

1. [Pipeline 概述与端到端架构](#1-pipeline-概述与端到端架构)
2. [MVP 测试脚本：完整执行思路](#2-mvp-测试脚本完整执行思路)
3. [MinerU 上游对接与布局溯源传递](#3-mineru-上游对接与布局溯源传递)
4. [Bridge 索引阶段对接（上游输入）](#4-bridge-索引阶段对接上游输入)
5. [系统输入输出规范与交互契约](#5-系统输入输出规范与交互契约)
6. [KG 查询索引层（L5）规范](#6-kg-查询索引层l5规范)
7. [LangChain Agent 关键参数规范](#7-langchain-agent-关键参数规范)
8. [Agentic-RAG 交互逻辑与 LangGraph 编排](#8-agentic-rag-交互逻辑与-langgraph-编排)
9. [问答响应输出规范（rag_response）](#9-问答响应输出规范rag_response)
10. [MVP 测试规范](#10-mvp-测试规范)
11. [附录：参数与文件速查](#11-附录参数与文件速查)

---

## 1. Pipeline 概述与端到端架构

Agentic-RAG Pipeline 是 GraphRAG-Agent 项目中衔接 **MinerU 文档解析 → BridgePipeline 索引 → LangChain/LangGraph 智能问答** 的查询编排层。它在 Bridge 产出的 6 个文件之上，构建 KG 关键词检索索引，并通过 LangGraph 实现 Agent 自主检索、相关性评分、问题改写与带 provenance 引文的答案生成。

### 1.1 全链路架构（L0–L6）

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                     GraphRAG-Agent 端到端架构（v1.0 实测）                          │
├─────────────────────────────────────────────────────────────────────────────────┤
│  [L0] 原始 PDF（samples/*.pdf）                                                   │
│       ↓  MinerU 云端解析 API v4（mineru_mvp/.venv）                                │
│  mineru-mvp/output/{stem}/  →  full.md / content_list_v2 / layout.json         │
│                                                                                 │
│  [L1–L4] BridgePipeline 索引阶段（bridge_src/.venv + langextract 子进程）         │
│       ↓  适配 → LangExtract 抽取 → KG 构建                                        │
│  bridge_src/output/{stem}/  →  6 文件（stage: graphrag_index）                   │
│                                                                                 │
│  [L5] KG 查询索引（bridge_web_demo，无 Embedding）                                │
│       ↓  bridge_index.json → kg_index.json                                      │
│  bridge_web_demo/kg_index/{stem}/  →  kg_index.json（stage: graphrag_query）     │
│                                                                                 │
│  [L6] Agentic-RAG 查询阶段（LangGraph + DeepSeek）                                │
│       ↓  用户问题 → 工具检索 → 评分/改写 → 生成答案                                │
│  rag_response  →  answer + citations[] + retrieval_trace                       │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 1.2 核心技术架构

| 层级 | 组件 | 技术栈 | 职责 | 环境 |
|------|------|--------|------|------|
| L0 | MinerU | API v4 + `vlm` | PDF → 结构化 Markdown/JSON + bbox | `mineru_mvp/.venv` |
| L1 | Bridge 适配 | `mineru_adapter.py` | `full.md` 归一化 + `manifest.json` 侧车 | `bridge_src/.venv` |
| L2 | LangExtract | `bridge_extract.py` | 实体/概念抽取 → JSONL | `langextract_src/.venv`（子进程） |
| L3 | KG 构建 | `kg_builder.py` | JSONL + manifest → nodes/edges | `bridge_src/.venv` |
| L4 | Bridge 索引入口 | `bridge_index.json` | 六文件路径汇总 + 统计 | 文件契约 |
| L5 | KG 查询索引 | `KGIndex` 类 | 关键词检索目录（无向量库） | `bridge_web_demo` |
| L6 | Agentic-RAG | LangGraph + DeepSeek | 自主检索 + 评分 + 引文生成 | 系统 Python + LangChain |

**架构决策（MVP 实测）**：

| 决策 | 选择 | 理由 |
|------|------|------|
| 编排框架 | LangGraph `StateGraph` | 对齐 LangChain 官方 Agentic RAG 教程；支持 grade/rewrite 自校正 |
| RAG 类型 | KG 关键词 Hybrid RAG | MVP 不接入 Embedding；实体 + 块双通道检索 |
| 检索单元 | MinerU block（非 full.md 整篇） | 与 Bridge `provenance.block` 一一映射，支持 bbox 高亮 |
| 大模型 | DeepSeek `deepseek-chat` | 与 Bridge/LangExtract 阶段统一；LangChain 官方接入 |
| 索引入口 | `bridge_index.json` → `kg_index.json` | 不破坏 Bridge v1.0 六文件契约 |
| 引文溯源 | `citations[].block.bbox_norm` | 直接对接 Bridge Web PDF 高亮 |

### 1.3 设计原则

| 原则 | 索引阶段（Bridge） | 查询阶段（Agentic-RAG） |
|------|-------------------|------------------------|
| 文件契约驱动 | 6 个 JSON/TXT 文件 | `kg_index.json` + `rag_response` Schema |
| 环境隔离 | 三 `.venv` 独立（MinerU/LangExtract/Bridge） | MVP 使用系统 Python；不 import MinerU/LangExtract |
| 布局侧车保留 | MinerU `bbox` → `manifest.pages[].bbox_norm` | 检索结果 → `citations[].block` |
| 无 Embedding MVP | LangExtract 纯文本抽取 | KG 关键词/子串检索 |
| 实测为准 | `bridge_src/output/sample/` | `bridge_web_demo/kg_index/sample/` + 22 项测试 |

### 1.4 完整执行时序（MVP 实测）

```mermaid
sequenceDiagram
    participant MU as MinerU (mineru_mvp/.venv)
    participant CLI as run_agentic_rag_mvp.py
    participant BR as BridgePipeline (bridge_src)
    participant LX as bridge_extract.py (langextract_src/.venv)
    participant KG as KGIndex (bridge_web_demo)
    participant AG as LangGraph Agent
    participant DS as DeepSeek API

    Note over MU,CLI: 前置：MinerU 已完成解析（L0）
    MU-->>CLI: mineru-mvp/output/sample/

    Note over CLI: Phase 1 — Bridge 索引（可复用已有产出）
    CLI->>BR: run_bridge_pipeline(mineru_dir, stem)
    BR->>LX: subprocess(bridge_extract.py)
    LX->>DS: Chat Completions (deepseek-chat)
    DS-->>LX: 抽取 JSON
    LX-->>BR: extractions.jsonl
    BR-->>CLI: bridge_index.json + nodes/edges

    Note over CLI: Phase 2 — KG 查询索引（无 Embedding）
    CLI->>KG: KGIndex.from_bridge_index(bridge_index)
    KG->>KG: 加载 entities + blocks + edges
    KG-->>CLI: kg_index.json

    Note over CLI: Phase 3 — Agentic-RAG 图编译
    CLI->>AG: build_agentic_rag_graph(DeepSeek)
    AG-->>CLI: compiled graph

    Note over CLI: Phase 4 — 连通性测试 + 问答
    CLI->>AG: graph.invoke(question)
    AG->>KG: search_entities / search_blocks (ToolNode)
    KG-->>AG: JSON 检索结果
    AG->>DS: grade_documents / generate_answer
    DS-->>AG: 评分 + 最终答案
    AG-->>CLI: rag_response (answer + citations)
```

**实测耗时（sample）**：

| 阶段 | 耗时 | 条件 |
|------|------|------|
| MinerU 解析（L0，前置） | ~10s | 独立执行 `run_mvp.py` |
| BridgePipeline（L1–L4） | ~5.5s | 复用 MinerU 输出 |
| KG 索引构建（L5） | <0.1s | 9 实体 + 8 块 |
| Agentic-RAG 双问测试（L6） | ~10s | 含 DeepSeek 推理 |
| **MVP 全流程合计** | **~18s** | `--force-index` 含 Bridge 重跑 |

---

## 2. MVP 测试脚本：完整执行思路

### 2.1 脚本实际存放路径

| 项 | 路径 |
|----|------|
| **绝对路径** | `E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\bridge_web_demo\run_agentic_rag_mvp.py` |
| **相对路径** | `bridge_web_demo/run_agentic_rag_mvp.py` |
| **角色** | Agentic-RAG MVP **唯一主入口**；串联 L1–L6 全流程验证 |

### 2.2 项目目录结构

```
GraphRAG-Agent/
├── mineru_mvp/.venv/                  # MinerU 隔离环境（L0）
├── mineru-mvp/
│   ├── run_mvp.py                     # MinerU MVP 入口
│   └── output/{stem}/               # MinerU 上游产出
│       ├── full.md
│       ├── {uuid}_content_list.json
│       ├── {uuid}_content_list_v2.json
│       └── layout.json
│
├── bridge_src/                        # BridgePipeline（L1–L4）
│   ├── bridge_pipeline.py
│   ├── mineru_adapter.py
│   ├── bridge_extract.py
│   ├── kg_builder.py
│   ├── verify_bridge_output.py
│   └── output/{stem}/               # Bridge 六文件产出
│       ├── manifest.json
│       ├── lx_input.txt
│       ├── extractions.jsonl
│       ├── nodes.json
│       ├── edges.json
│       └── bridge_index.json        # stage: graphrag_index
│
└── bridge_web_demo/                   # 【Agentic-RAG MVP 主目录】
    ├── run_agentic_rag_mvp.py         # ★ 本规范核心脚本
    └── kg_index/{stem}/
        └── kg_index.json              # stage: graphrag_query
```

### 2.3 源码模块划分

| 模块 / 函数 | 源码行号 | 职责 | 对应阶段 |
|-------------|---------|------|----------|
| `configure_deepseek()` | L59–74 | API Key 加载；设置 `DEEPSEEK_API_KEY` | Phase 3 |
| `create_deepseek_model()` | L77–79 | `init_chat_model("deepseek:deepseek-chat")` | Phase 3 |
| `run_bridge_index()` | L87–112 | 调用 `bridge_pipeline.run_bridge_pipeline`；支持复用/强制重跑 | Phase 1 |
| `verify_bridge_index()` | L115–119 | 委托 `verify_bridge_output` 校验六文件 | Phase 4 |
| `KGIndex` 类 | L127–344 | 加载 Bridge 产物；关键词检索；持久化 `kg_index.json` | Phase 2 |
| `bind_kg_index()` | L351–353 | 绑定全局 KG 索引供工具闭包引用 | Phase 2 |
| `search_entities` 等 4 个 `@tool` | L362–393 | Agent 检索工具定义 | Phase 3 |
| `build_agentic_rag_graph()` | L433–492 | LangGraph 五节点图组装与编译 | Phase 3 |
| `_extract_citations()` | L495–526 | 从 ToolMessage JSON 解析 provenance 引文 | Phase 3 |
| `run_agentic_query()` | L529–549 | 单轮问答；产出 `rag_response` 结构 | Phase 3/4 |
| `run_connectivity_tests()` | L557–636 | 22 项全流程连通性测试 | Phase 4 |
| `main()` | L644–735 | CLI 入口；四阶段顺序编排 | 全部 |

### 2.4 `main()` 完整执行流程

`main()` 按 **Phase 1 → 2 → 3 → 4** 顺序执行，逻辑如下：

```
main()
│
├─ [Phase 1] Bridge 索引
│   ├─ if not --skip-bridge:
│   │     run_bridge_index(mineru_dir, stem, bridge_output, force=--force-index)
│   │       ├─ 若 bridge_index.json 已存在且非 force → 复用
│   │       └─ 否则 → bridge_pipeline.run_bridge_pipeline()
│   │             ├─ mineru_adapter.adapt_mineru_output()  → manifest + lx_input
│   │             ├─ subprocess(langextract/.venv/python bridge_extract.py)
│   │             └─ kg_builder.build_kg_outputs() + build_bridge_index()
│   └─ else: 直接使用 bridge_output/bridge_index.json
│
├─ [Phase 2] KG 查询索引
│   ├─ KGIndex.from_bridge_index(bridge_index_path, kg_index_dir)
│   │     ├─ 校验 stage == "graphrag_index"
│   │     ├─ 读取 manifest / nodes / edges / lx_input
│   │     ├─ 构建 KGEntity[]（来自 nodes.json）
│   │     └─ 构建 KGBlock[]（来自 manifest.pages[].blocks[]）
│   ├─ bind_kg_index(kg)
│   └─ kg.save() → kg_index.json
│
├─ [Phase 3] Agent 图编译（unless --skip-llm）
│   ├─ configure_deepseek(api_key)
│   ├─ response_model = create_deepseek_model(temperature=0)
│   ├─ grader_model = create_deepseek_model(temperature=0)
│   └─ graph = build_agentic_rag_graph(response_model, grader_model)
│
├─ [Phase 4] 连通性测试
│   └─ run_connectivity_tests(bridge_output, kg_index_dir, graph, skip_llm)
│         ├─ Bridge 校验（10 项）
│         ├─ KG 索引校验（4 项）
│         ├─ KG 工具 smoke test（3 项，无 LLM）
│         └─ LLM + Agentic-RAG 端到端（5 项）
│
└─ [可选] if --question: run_agentic_query(graph, question) → 打印 rag_response
```

### 2.5 CLI 参数规范

| 参数 | 类型 | 默认值 | 含义 | 使用要求 |
|------|------|--------|------|----------|
| `--mineru-dir` | `path` | `mineru-mvp/output/sample` | MinerU 解压输出目录 | Phase 1 必填（非 skip-bridge） |
| `--stem` | `string` | `sample` | 文档标识 | 与 Bridge/KG 输出目录 `{stem}` 一致 |
| `--bridge-output` | `path` | `bridge_src/output/sample` | Bridge 产出目录 | 必须含完整六文件 |
| `--kg-index-dir` | `path` | `bridge_web_demo/kg_index/sample` | KG 索引输出目录 | 自动创建 |
| `--force-index` | `flag` | `false` | 强制重跑 BridgePipeline | 忽略已有 `bridge_index.json` |
| `--skip-bridge` | `flag` | `false` | 跳过 Bridge 索引 | 直接使用 `--bridge-output` |
| `--skip-llm` | `flag` | `false` | 跳过 LLM 相关测试 | 不调用 DeepSeek / Agent |
| `--api-key` | `string` | 环境变量 | DeepSeek API Key | 优先级高于 `.env` |
| `-q` / `--question` | `string` | `null` | 额外执行一次问答 | 需 LLM 可用 |

### 2.6 运行命令

```powershell
# 安装依赖（首次）
pip install langchain langgraph langchain-deepseek python-dotenv

# 设置 DeepSeek API Key
$env:DEEPSEEK_API_KEY="your-api-key"

# 全流程（含 BridgePipeline + Agentic-RAG 测试）
python bridge_web_demo/run_agentic_rag_mvp.py

# 复用已有 Bridge 产出
python bridge_web_demo/run_agentic_rag_mvp.py --skip-bridge

# 强制重跑 Bridge 索引
python bridge_web_demo/run_agentic_rag_mvp.py --force-index

# 自定义问答
python bridge_web_demo/run_agentic_rag_mvp.py --skip-bridge -q "GraphRAG 使用了什么文档解析组件？"
```

---

## 3. MinerU 上游对接与布局溯源传递

Agentic-RAG 不直接调用 MinerU API，但通过 Bridge 适配层 **间接消费** MinerU 产出。MinerU 解析质量与布局精度直接影响 Agent 检索块文本与引文 bbox 坐标的准确性。完整 MinerU 规范见 [mineru-pipeline-specification.md_v1.0.md](./mineru-pipeline-specification.md_v1.0.md)。

### 3.1 MinerU 产出 → Agentic-RAG 消费链路

```
MinerU 解压目录 (mineru-mvp/output/{stem}/)
    │
    ├── full.md ──────────────────────→ Bridge 适配 → lx_input.txt
    │                                      ↓
    │                                   LangExtract 抽取 → nodes.json
    │
    ├── {uuid}_content_list_v2.json ──→ Bridge 适配 → manifest.pages[].blocks[]
    │                                      ↓
    │                                   KGIndex.blocks[] → search_blocks 工具
    │                                      ↓
    │                                   citations[].block.bbox_norm
    │
    ├── layout.json ──────────────────→ manifest.layout_meta
    │                                   (_backend, _version_name, page_size)
    │
    └── {uuid}_content_list.json ─────→ manifest.block_count_v1（统计）
```

### 3.2 MinerU 关键参数对 Agentic-RAG 的影响

以下参数摘自 MinerU v1.0 规范 §5，经 Bridge 适配后影响 Agentic-RAG 检索与引文质量：

| MinerU 参数 | MVP 实测值 | Bridge 传递字段 | Agentic-RAG 影响 |
|-------------|-----------|----------------|-----------------|
| `model_version` | `vlm` | `manifest.layout_meta.backend` = `hybrid` | 决定块结构精度与 bbox 可靠性 |
| `language` | `ch` | — | 影响 OCR 与文本质量，间接影响 KG 实体抽取 |
| `enable_table` | `true` | `manifest.pages[].blocks[]` 含 table 块 | 表格内容可被 `search_blocks` 检索 |
| `enable_formula` | `true` | 公式块可能为 `type=text` | 简单公式如 `E=mc²` 可被块检索命中 |
| `files[].name` | `sample.pdf` | `manifest.source_stem` | 文档分区键 |

### 3.3 MinerU 布局字段 → Agent 引文映射

MinerU v1.0 规范 §8 定义三种坐标系；Agentic-RAG 引文统一使用 **0–1000 归一化坐标**（经 Bridge 适配后写入 `bbox_norm`）：

| MinerU 源字段 | 坐标系 | Bridge 适配后 | Agentic-RAG 消费 |
|--------------|--------|--------------|-----------------|
| `content_list_v2[].bbox` | 0–1000 归一化 | `manifest.pages[].blocks[].bbox_norm` | `citations[].block.bbox_norm` |
| `content_list[].page_idx` | int（从 0） | `manifest.pages[].page_idx` | `citations[].block.page_idx` |
| `content_list_v2[].type` | string | `manifest.pages[].blocks[].type` | `citations[].block.block_type` |
| `layout.json._backend` | string | `manifest.layout_meta.backend` | 索引质量审计 |
| `layout.json._version_name` | string | `manifest.layout_meta.version_name` | 版本兼容检查 |

**坐标转换公式**（MinerU 规范 §8.1，供前端高亮时使用）：

```
x_pixel = bbox_norm[0] / 1000 * page_width
y_pixel = bbox_norm[1] / 1000 * page_height
```

其中 `page_width`、`page_height` 取自 `layout.json → pdf_info[page_idx].page_size`。

### 3.4 MinerU 必检文件与 Agentic-RAG 前置条件

| MinerU 文件 | MinerU 规范必检 | Agentic-RAG 依赖 |
|-------------|----------------|-----------------|
| `full.md` | ✅ 非空 | Bridge 适配 → LangExtract 输入源 |
| `{uuid}_content_list_v2.json` | ✅ 二维数组 | manifest 块列表 → `search_blocks` |
| `{uuid}_content_list.json` | ✅ 数组非空 | manifest 块数统计 |
| `layout.json` | ✅ 含 `_backend` | layout_meta 审计 |

> **约束**：Agentic-RAG MVP 脚本 `--mineru-dir` 指向的目录必须已通过 MinerU `verify_output.py` 校验，或等效地通过 Bridge `mineru_adapter.py` 的前置检查。

---

## 4. Bridge 索引阶段对接（上游输入）

Agentic-RAG **只读消费** BridgePipeline v1.0 规范 §6 定义的 6 个文件，入口为 `bridge_index.json`（`stage: graphrag_index`）。完整 Bridge 规范见 [bridge-pipeline-specification-v1.0.md](./bridge-pipeline-specification-v1.0.md)。

### 4.1 上游六文件消费映射

| # | Bridge 文件 | 索引阶段角色 | Agentic-RAG 消费方式 | MVP 实测 |
|---|-------------|-------------|---------------------|----------|
| 1 | `bridge_index.json` | 索引入口 | **第一读文件**；校验 `stage`；路由路径 | 1826 B |
| 2 | `manifest.json` | 布局侧车 | 构建 `KGBlock[]`；`search_blocks` 数据源 | 3969 B |
| 3 | `lx_input.txt` | 全文纯文本 | 加载至 `KGIndex.lx_input`（MVP 未直接检索） | 434 B |
| 4 | `extractions.jsonl` | LangExtract 抽取 | 经 `nodes.json` 间接消费 | 2901 B |
| 5 | `nodes.json` | 实体库 | 构建 `KGEntity[]`；`search_entities` + 引文 | 6778 B |
| 6 | `edges.json` | 关系库 | 邻接表；`traverse_graph`（sample 为 `[]`） | 2 B |

### 4.2 Bridge 索引入口字段（Agent 加载时必检）

摘自 Bridge 规范 §6.2.1，`KGIndex.from_bridge_index()` 读取并校验：

| 字段 | 类型 | 必填 | Agentic-RAG 用途 |
|------|------|------|-----------------|
| `schema_version` | `string` | ✅ | 版本兼容检查 |
| `stage` | `string` | ✅ | **必须**为 `"graphrag_index"` |
| `source_stem` | `string` | ✅ | 写入 `kg_index.json` / `rag_response` |
| `document_id` | `string` | ✅ | 格式 `{stem}_{mineru_uuid}`；引文溯源 |
| `files` | `object` | ✅ | 六文件绝对路径；KG 索引加载源 |
| `kg_summary` | `object` | ✅ | 实体/边/溯源统计；`get_kg_summary` 工具 |

### 4.3 节点 provenance → 引文传递规则

Bridge 规范 §5.4.2 定义的溯源合并规则，在 Agentic-RAG 中通过以下路径传递：

```
LangExtract extraction_text
    ↓ 子串匹配 manifest.pages[].blocks[].text
nodes[].provenance.block { page_idx, bbox_norm, block_type }
    ↓ KGIndex.search_entities() 返回 provenance
ToolMessage JSON
    ↓ _extract_citations()
rag_response.citations[].block
```

**实测**：sample 文档 9/9 节点获得块级 bbox 溯源，Agent 问答引文可映射至 PDF 版面。

### 4.4 阶段标识对照

| 字段 | Bridge（L1–L4） | KG 索引（L5） | 问答响应（L6） |
|------|----------------|--------------|---------------|
| `stage` | `graphrag_index` | `graphrag_query` | （无 stage 字段） |
| `pipeline` | `BridgePipeline` | `AgenticRAG` | — |
| 入口文件 | `bridge_index.json` | `kg_index.json` | 运行时 `rag_response` |

---

## 5. 系统输入输出规范与交互契约

本节定义接入 LangChain Agent 后，系统各阶段的 **输入、输出与交互逻辑**，作为端到端集成的核心契约。

### 5.1 全阶段 I/O 总览

| 阶段 | 输入 | 处理 | 输出 | 入口标识 |
|------|------|------|------|----------|
| L0 MinerU | PDF 二进制 | 云端 API v4 解析 | `full.md` + JSON + layout | — |
| L1–L4 Bridge | MinerU 目录 | 适配 + LangExtract + KG | 6 文件 + `bridge_index.json` | `stage: graphrag_index` |
| L5 KG 索引 | `bridge_index.json` | 内存物化 + 持久化 | `kg_index.json` | `stage: graphrag_query` |
| L6 Agentic-RAG | 用户 `question` + `kg_index` | LangGraph 推理 | `rag_response` | 运行时 JSON |

### 5.2 Agentic-RAG 查询阶段输入规范

#### 5.2.1 运行时输入（`graph.invoke`）

| 字段 | 类型 | 必填 | 含义 | 约束 |
|------|------|------|------|------|
| `messages` | `list[HumanMessage]` | ✅ | 用户问题 | 首条消息 content 为非空字符串 |
| `retrieval_attempts` | `int` | ✅ | 初始改写计数 | 固定为 `0` |
| `citations` | `list` | ✅ | 初始引文列表 | 固定为 `[]` |

**MVP 调用示例**：

```python
graph.invoke({
    "messages": [HumanMessage(content="GraphRAG 使用了什么文档解析组件？")],
    "retrieval_attempts": 0,
    "citations": [],
})
```

#### 5.2.2 隐式依赖输入

| 依赖 | 来源 | 校验时机 |
|------|------|----------|
| `KGIndex` 内存实例 | Phase 2 `bind_kg_index(kg)` | 工具调用前 |
| DeepSeek API Key | `configure_deepseek()` | Phase 3 图编译前 |
| `bridge_index.json` 六文件 | Phase 1 Bridge 产出 | `KGIndex.from_bridge_index()` |

### 5.3 Agent 内部交互消息流

单轮问答过程中，LangGraph 状态机产生的消息序列（实测典型路径）：

| 序号 | 消息类型 | 产生节点 | 内容示例 |
|------|----------|----------|----------|
| 1 | `HumanMessage` | 用户输入 | `"GraphRAG 使用了什么文档解析组件？"` |
| 2 | `AIMessage` + tool_calls | `generate_query_or_respond` | `search_blocks(query="GraphRAG document parsing")` |
| 3 | `ToolMessage` | `retrieve` (ToolNode) | JSON 块检索结果（含 bbox） |
| 4 | `AIMessage` | `generate_answer` | 最终答案文本 |

**改写路径额外消息**：

| 序号 | 消息类型 | 产生节点 | 说明 |
|------|----------|----------|------|
| — | `HumanMessage`（改写） | `rewrite_question` | 优化后的检索问题 |
| — | 重复 2–4 | 循环 | 直到 `grade=yes` 或 `attempts≥3` |

### 5.4 工具调用交互规范

Agent 通过 LangChain `@tool` 装饰器绑定 4 个 KG 检索工具，由 `ToolNode` 统一执行：

| 交互步骤 | 发起方 | 接收方 | 数据格式 |
|----------|--------|--------|----------|
| 1. 工具选择 | LLM (`bind_tools`) | — | `tool_calls[].name` + `tool_calls[].args` |
| 2. 工具执行 | `ToolNode` | `KGIndex` 方法 | Python 函数调用 |
| 3. 结果返回 | `KGIndex` | `ToolNode` | `json.dumps(...)` 字符串 |
| 4. 上下文注入 | `ToolNode` | 下游节点 | `ToolMessage.content` = JSON 字符串 |
| 5. 相关性评分 | `grade_documents` | DeepSeek | `{question}` + `{context}` |
| 6. 引文提取 | `_extract_citations` | — | 解析 ToolMessage JSON → `citations[]` |

### 5.5 阶段输出 → 下游输入衔接

```
bridge_index.json.files.*
        ↓ KGIndex.from_bridge_index()
kg_index.json (entities + blocks + edges 快照)
        ↓ bind_kg_index() + @tool 闭包
LangGraph Agent (内存 KGIndex)
        ↓ graph.invoke(question)
rag_response (answer + citations + retrieval_trace)
```

---

## 6. KG 查询索引层（L5）规范

KG 查询索引层将 Bridge 六文件 **物化** 为 Agent 可直接检索的内存结构，并持久化为 `kg_index.json`。MVP 采用 **`kg_keyword_only`** 策略，**不使用 Embedding 模型**。

### 6.1 构建流程

```
bridge_index.json
    ├── files.manifest  →  manifest.pages[].blocks[]  →  KGBlock[]（8 块）
    ├── files.nodes     →  nodes.json                 →  KGEntity[]（9 实体）
    ├── files.edges     →  edges.json                 →  Edge[]（0 边）
    └── files.lx_input  →  lx_input.txt               →  全文缓存
                              ↓
                        kg_index.json（stage: graphrag_query）
```

### 6.2 `kg_index.json` 顶层 Schema

**实测路径**：`bridge_web_demo/kg_index/sample/kg_index.json`

| 字段 | 类型 | 必填 | 含义 | 约束 |
|------|------|------|------|------|
| `schema_version` | `string` | ✅ | 契约版本 | 固定 `"1.0"` |
| `pipeline` | `string` | ✅ | 流程标识 | 固定 `"AgenticRAG"` |
| `stage` | `string` | ✅ | 阶段路由 | 固定 `"graphrag_query"` |
| `source_stem` | `string` | ✅ | 源文档标识 | 与 `bridge_index.source_stem` 一致 |
| `document_id` | `string` | ✅ | 全文溯源 ID | 格式 `{stem}_{mineru_uuid}` |
| `bridge_index_ref` | `string` | ✅ | 上游索引入口绝对路径 | 必须可解析 |
| `index_strategy` | `string` | ✅ | 检索策略 | MVP 固定 `"kg_keyword_only"` |
| `index_summary` | `object` | ✅ | 索引统计 | 见 §6.3 |
| `entities` | `array` | ✅ | 实体快照 | 同 `nodes.json` 结构 |
| `blocks` | `array` | ✅ | 块快照 | 来自 manifest |
| `edges` | `array` | ✅ | 边快照 | 同 `edges.json` 结构 |

### 6.3 `index_summary` 字段规范

| 字段 | 类型 | 必填 | 含义 | sample 实测 |
|------|------|------|------|------------|
| `block_count` | `int` | ✅ | MinerU 块数 | 8 |
| `entity_count` | `int` | ✅ | 实体节点数 | 9 |
| `edge_count` | `int` | ✅ | 关系边数 | 0 |
| `embedding_model` | `string\|null` | ✅ | Embedding 模型 | MVP 为 `null` |
| `chunk_unit` | `string` | ✅ | 检索最小单元 | `"mineru_block"` |

### 6.4 关键词检索算法

#### 6.4.1 分词规则

```python
tokenize(text) → set[str]
# 正则: [\w\u4e00-\u9fff]+，长度 > 1
# 例: "GraphRAG 使用 MinerU" → {"graphrag", "使用", "mineru"}
```

#### 6.4.2 实体检索评分

| 规则 | 分值 |
|------|------|
| 查询 token 命中 `name`/`label`/`properties` | +1 / token |
| 完整 query 子串命中 `name` | +3 |
| 返回 Top-K | 默认 5 |

#### 6.4.3 块检索评分

| 规则 | 分值 |
|------|------|
| 查询 token 命中 `block.text` | +1 / token |
| 完整 query 子串命中 `block.text` | +2 |
| 返回 Top-K | 默认 5 |

---

## 7. LangChain Agent 关键参数规范

### 7.1 DeepSeek 大模型接入

严格遵循 LangChain 官方 [DeepSeek 集成](https://docs.langchain.com/oss/python/integrations/chat/deepseek) 规范。

| 参数 | 类型 | MVP 实测值 | 含义 | 使用要求 |
|------|------|-----------|------|----------|
| 接入方式 | — | `init_chat_model` | LangChain 统一入口 | 需安装 `langchain-deepseek` |
| `model` | `string` | `deepseek:deepseek-chat` | 模型标识 | `provider:model` 格式 |
| `temperature` | `float` | `0.0` | 采样温度 | 推理/评分/改写均建议 0 |
| `api_key` | `string` | `DEEPSEEK_API_KEY` | API 密钥 | 可由 `OPENAI_API_KEY` 回退 |

```python
from langchain.chat_models import init_chat_model
model = init_chat_model("deepseek:deepseek-chat", temperature=0)
```

**API Key 加载优先级**：CLI `--api-key` → `DEEPSEEK_API_KEY` → `OPENAI_API_KEY`（langextract `.env`）→ `bridge_web_demo/.env`

### 7.2 LangGraph 状态（AgentState）

| 字段 | 类型 | Reducer | 含义 | 约束 |
|------|------|---------|------|------|
| `messages` | `list[BaseMessage]` | `add_messages` | 对话消息链 | 继承 `MessagesState` |
| `retrieval_attempts` | `int` | 替换 | 改写尝试次数 | 上限 3 |
| `citations` | `list[object]` | 追加 | 累积引文 | `generate_answer` 写入 |

### 7.3 检索工具（@tool）参数规范

Agent 绑定 4 个工具，返回 **JSON 字符串**。

#### 7.3.1 `search_entities`

| 参数 | 类型 | 必填 | 默认值 | 含义 |
|------|------|------|--------|------|
| `query` | `string` | ✅ | — | 检索关键词 |
| `label` | `string` | ⬜ | `""` | 实体类型过滤 |

**返回元素 Schema**：`node_id`, `label`, `name`, `properties`, `provenance`, `score`

#### 7.3.2 `search_blocks`

| 参数 | 类型 | 必填 | 默认值 | 含义 |
|------|------|------|--------|------|
| `query` | `string` | ✅ | — | 检索关键词 |
| `top_k` | `int` | ⬜ | `5` | 返回块数上限 |

**返回元素 Schema**：`page_idx`, `block_type`, `text`, `bbox_norm`, `score`

#### 7.3.3 `traverse_graph`

| 参数 | 类型 | 必填 | 默认值 | 含义 |
|------|------|------|--------|------|
| `entity_name` | `string` | ✅ | — | 起始实体名称 |
| `hops` | `int` | ⬜ | `2` | 遍历跳数 |

#### 7.3.4 `get_kg_summary`

无参数。返回 `document_id`, `entity_count`, `block_count`, `edge_count`, `extraction_classes`, `kg_summary`。

### 7.4 评分与生成节点参数

| 节点 | 模型 | 输出 | Fallback |
|------|------|------|----------|
| `grade_documents` | `deepseek:deepseek-chat` | `GradeDocuments.binary_score` (`yes`/`no`) | 关键词子串匹配 |
| `rewrite_question` | 同上 | 改写后 question 文本 | `attempts≥3` 时停止改写 |
| `generate_answer` | 同上 | 最终 answer 文本 | — |

### 7.5 依赖版本（MVP 实测）

| 包 | 版本 |
|----|------|
| `langchain` | 1.3.12 |
| `langgraph` | 1.2.8 |
| `langgraph-prebuilt` | 1.1.0 |
| `langchain-deepseek` | 1.1.0 |
| `python-dotenv` | — |

---

## 8. Agentic-RAG 交互逻辑与 LangGraph 编排

### 8.1 LangGraph 节点拓扑

对齐 LangChain 官方 [Agentic RAG Tutorial §7](https://docs.langchain.com/oss/python/langgraph/agentic-rag#7-assemble-the-graph)：

```mermaid
graph TD
    START --> GQR[generate_query_or_respond]
    GQR -->|tool_calls| RET[retrieve ToolNode]
    GQR -->|no tools| END1[END]
    RET --> GD[grade_documents]
    GD -->|yes| GA[generate_answer]
    GD -->|no| RQ[rewrite_question]
    RQ --> GQR
    GA --> END2[END]
```

### 8.2 节点职责

| 节点 | LLM | 说明 |
|------|-----|------|
| `generate_query_or_respond` | ✅ `bind_tools(KG_TOOLS)` | Agent 决定是否检索及调用哪个工具 |
| `retrieve` | ❌ | `ToolNode` 执行 KG 工具 |
| `grade_documents` | ✅ structured output | 二值相关性评分 |
| `rewrite_question` | ✅ | 优化检索问题；attempts +1 |
| `generate_answer` | ✅ | 基于 context 生成答案 + citations |

### 8.3 三条交互路径（实测）

**路径 A — 正常问答（sample 实测主路径）**：

```
question → generate_query_or_respond → search_blocks
    → retrieve → grade(yes) → generate_answer → rag_response
```

**路径 B — 检索失败后改写**：

```
grade(no) → rewrite_question → generate_query_or_respond → ...（循环 ≤3 次）
```

**路径 C — 无需检索**：

```
generate_query_or_respond（无 tool_calls）→ END
```

### 8.4 Prompt 模板

| 节点 | 模板 | 约束 |
|------|------|------|
| `GRADE_PROMPT` | `{question}` + `{context}` | 输出 `yes`/`no` |
| `REWRITE_PROMPT` | `{question}` | 改写为更适合 KG 检索的问题 |
| `GENERATE_PROMPT` | `{question}` + `{context}` | 仅基于 context；最多 3 句 |

### 8.5 Bridge Web 可视化对接

| Bridge Web 字段 | Agentic-RAG 字段 |
|-----------------|-----------------|
| `provenance.block.page_idx` | `citations[].block.page_idx` |
| `provenance.block.bbox_norm` | `citations[].block.bbox_norm` |
| `provenance.block.block_type` | `citations[].block.block_type` |
| `provenance.document_id` | `citations[].document_id` |

---

## 9. 问答响应输出规范（rag_response）

经过 Agentic-RAG 问答流程处理后，单轮查询的最终返回数据结构为 **`rag_response`**（由 `run_agentic_query()` 产出）。本节为其 **完整格式规范**，包括字段含义、数据类型及约束要求。

### 9.1 完整 Schema 样例（MVP 实测）

```json
{
  "schema_version": "1.0",
  "question": "GraphRAG 使用了什么文档解析组件？",
  "answer": "GraphRAG 使用了 MinerU 作为文档解析前端组件。该解析器将 PDF 转换为 Markdown 和结构化 JSON 输出。",
  "citations": [
    {
      "node_id": null,
      "name": "GraphRAG uses MinerU as the document parsing front-end layer. The parser convert",
      "document_id": null,
      "source_stem": null,
      "char_interval": null,
      "retrieval_source": "block_search",
      "block": {
        "page_idx": 0,
        "bbox_norm": [45, 164, 949, 210],
        "block_type": "paragraph"
      }
    }
  ],
  "retrieval_trace": {
    "attempts": 0,
    "message_count": 4
  }
}
```

### 9.2 顶层字段规范

| 字段 | 类型 | 必填 | 含义 | 约束 |
|------|------|------|------|------|
| `schema_version` | `string` | ✅ | 响应契约版本 | 固定 `"1.0"`；用于下游兼容检查 |
| `question` | `string` | ✅ | 用户原始问题 | 非空；UTF-8；与输入 `HumanMessage.content` 一致 |
| `answer` | `string` | ✅ | Agent 生成的最终答案 | 非空；长度 ≥ 10 字符（MVP 测试标准）；基于检索上下文 |
| `citations` | `array` | ✅ | 引文列表 | 可为 `[]`；MVP 通过标准：问答场景下 ≥ 1 条含 `block` |
| `retrieval_trace` | `object` | ✅ | 检索过程追踪 | 见 §9.4 |

### 9.3 `citations[]` 引文对象规范

| 字段 | 类型 | 必填 | 含义 | 约束 |
|------|------|------|------|------|
| `node_id` | `string\|null` | ⬜ | 实体节点 ID | 实体检索时非空，格式 `{label}:{name}`，如 `"component:MinerU"` |
| `name` | `string` | ✅ | 引文文本片段 | 非空；实体名为原文；块检索时为 `text` 前 80 字符 |
| `document_id` | `string\|null` | ⬜ | 文档溯源 ID | 与 `bridge_index.document_id` 一致；格式 `{stem}_{uuid}` |
| `source_stem` | `string\|null` | ⬜ | 源文档标识 | 与 `bridge_index.source_stem` 一致 |
| `char_interval` | `object\|null` | ⬜ | 字符位置 | 实体检索时有值；见 §9.3.1 |
| `retrieval_source` | `string` | ✅ | 检索来源枚举 | `"entity_search"` 或 `"block_search"` |
| `block` | `object\|null` | ⬜ | 版面级溯源 | 见 §9.3.2；**MVP 引文高亮必需** |

#### 9.3.1 `char_interval` 子对象

| 字段 | 类型 | 必填 | 含义 | 约束 |
|------|------|------|------|------|
| `start_pos` | `int` | ✅ | 起始字符位置 | ≥ 0；相对于 `lx_input.txt` |
| `end_pos` | `int` | ✅ | 结束字符位置 | > `start_pos` |

#### 9.3.2 `block` 子对象（版面溯源）

| 字段 | 类型 | 必填 | 含义 | 约束 |
|------|------|------|------|------|
| `page_idx` | `int` | ✅ | 页码 | ≥ 0；从 0 开始；来自 MinerU `page_idx` |
| `bbox_norm` | `array[int]` | ✅ | 归一化边界框 | **长度必须为 4**；范围 0–1000；格式 `[x0, y0, x1, y1]` |
| `block_type` | `string` | ⬜ | 块类型 | `title` / `paragraph` / `table` 等 |
| `source_file` | `string` | ⬜ | 来源文件 | 如 `{uuid}_content_list_v2.json` |

#### 9.3.3 `retrieval_source` 枚举

| 值 | 触发工具 | `node_id` | `block` |
|----|----------|-----------|---------|
| `entity_search` | `search_entities` | 非空 | 来自 `provenance.block` |
| `block_search` | `search_blocks` | `null` | 非空 |

### 9.4 `retrieval_trace` 追踪对象规范

| 字段 | 类型 | 必填 | 含义 | 约束 |
|------|------|------|------|------|
| `attempts` | `int` | ✅ | 问题改写次数 | 0–3；≥ 3 时停止改写循环 |
| `message_count` | `int` | ✅ | 图执行后消息总数 | ≥ 2 |

### 9.5 数据校验规则（MVP 通过标准）

| 规则 ID | 检查项 | 条件 | 失败处理 |
|---------|--------|------|----------|
| R-01 | `schema_version` | == `"1.0"` | 拒绝响应 |
| R-02 | `question` | 非空字符串 | 拒绝响应 |
| R-03 | `answer` | 长度 ≥ 10 | 测试 FAIL |
| R-04 | `answer` 语义 | 含问题相关实体名（如 MinerU/GraphRAG） | 测试 FAIL（grounded 检查） |
| R-05 | `citations` | 问答场景下 ≥ 1 条 | 警告（MVP 实测 block_search 有值） |
| R-06 | `citations[].block.bbox_norm` | 长度 == 4 | 引文高亮不可用 |
| R-07 | `retrieval_trace.attempts` | ≤ 3 | 无限循环保护失效 |

### 9.6 v1.1 规划扩展字段

| 字段 | 类型 | 含义 |
|------|------|------|
| `thread_id` | `string` | 多轮对话会话 ID |
| `document_id` | `string` | 顶层文档 ID 冗余 |
| `grade_history` | `string[]` | 评分 yes/no 审计序列 |
| `tools_called` | `string[]` | 实际调用的工具名列表 |
| `elapsed_sec` | `float` | 问答耗时（秒） |

---

## 10. MVP 测试规范

### 10.1 前置条件

| 条件 | 必填 | 说明 |
|------|------|------|
| Python 3.12+ | ✅ | 实测 3.12.8 |
| LangChain 依赖已安装 | ✅ | 见 §7.5 |
| DeepSeek API Key | ✅ | `DEEPSEEK_API_KEY` 或 langextract `.env` |
| MinerU 输出或 Bridge 产出 | ✅ | `--skip-bridge` 时可跳过 MinerU |
| Bridge/LangExtract `.venv` | ✅ | 非 skip-bridge 时子进程依赖 |

### 10.2 执行命令

```powershell
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent
$env:DEEPSEEK_API_KEY="your-api-key"
python bridge_web_demo/run_agentic_rag_mvp.py
```

### 10.3 通过标准（22 项连通性测试）

#### Bridge 索引（10 项）

| 检查项 | 条件 | sample 实测 |
|--------|------|------------|
| `bridge.*` 六文件 | 存在且非空 | ✅ |
| `bridge.manifest.mineru_uuid` | 非空 | ✅ |
| `bridge.extractions.count` | ≥ 1（实测 9） | ✅ |
| `bridge.nodes.count` | ≥ 1（实测 9） | ✅ |
| `bridge.bridge_index.schema` | `stage=graphrag_index` | ✅ |

#### KG 索引（4 项）

| 检查项 | 条件 | sample 实测 |
|--------|------|------------|
| `kg_index.exists` | 文件存在 | ✅ |
| `kg_index.stage` | `graphrag_query` | ✅ |
| `kg_index.entity_count` | > 0（实测 9） | ✅ |
| `kg_index.block_count` | > 0（实测 8） | ✅ |

#### KG 工具 Smoke Test（3 项）

| 检查项 | 条件 | sample 实测 |
|--------|------|------------|
| `kg.search_entities` | hits > 0 | ✅ hits=3 |
| `kg.search_blocks` | hits > 0 | ✅ hits=3 |
| `kg.entity_provenance` | ≥ 1 条含 `provenance.block` | ✅ |

#### LLM + Agentic-RAG（5 项）

| 检查项 | 条件 | sample 实测 |
|--------|------|------------|
| `llm.deepseek_ping` | 返回含 "OK" | ✅ |
| `rag.q0_answer` | 答案长度 > 10 | ✅ |
| `rag.q0_grounded` | 含 MinerU/GraphRAG | ✅ |
| `rag.q1_answer` | 答案长度 > 10 | ✅ |
| `rag.q1_grounded` | 含 MinerU/GraphRAG | ✅ |

**固定测试问题**：
1. `GraphRAG 使用了什么文档解析组件？`
2. `MinerU 在系统中扮演什么角色？`

### 10.4 退出码

| 退出码 | 含义 |
|--------|------|
| `0` | 全部 22 项检查通过 |
| `1` | 存在失败项或 Bridge/LLM 异常 |

---

## 11. 附录：参数与文件速查

### 11.1 端到端文件链路（sample 实测）

```
mineru-mvp/output/sample/           bridge_src/output/sample/          bridge_web_demo/kg_index/sample/
├── full.md (503B)           →     ├── lx_input.txt (434B)        →    kg_index.json
├── *_content_list.json      →     ├── manifest.json (3969B)      →    (entities + blocks 快照)
├── *_content_list_v2.json   →     ├── extractions.jsonl (2901B)  →
├── layout.json              →     ├── nodes.json (6778B)         →
└── images/                  →     ├── edges.json (2B)            →
                                   └── bridge_index.json (1826B)   →    (bridge_index_ref)
                                              ↓
                                   LangGraph Agent + DeepSeek
                                              ↓
                                   rag_response (运行时 JSON)
```

### 11.2 阶段与入口文件对照

| 阶段 | `stage` | 入口文件 | 脚本 |
|------|---------|----------|------|
| L0 MinerU | — | `full.md` | `mineru-mvp/run_mvp.py` |
| L1–L4 Bridge | `graphrag_index` | `bridge_index.json` | `bridge_src/run_bridge_mvp.py` |
| L5 KG 索引 | `graphrag_query` | `kg_index.json` | `bridge_web_demo/run_agentic_rag_mvp.py` |
| L6 Agentic 问答 | — | `rag_response` | `bridge_web_demo/run_agentic_rag_mvp.py` |

### 11.3 三规范文档关系

| 文档 | 覆盖阶段 | 与本文档关系 |
|------|----------|-------------|
| [mineru-pipeline-specification.md_v1.0.md](./mineru-pipeline-specification.md_v1.0.md) | L0 | 上游：PDF 解析 + bbox 坐标系 |
| [bridge-pipeline-specification-v1.0.md](./bridge-pipeline-specification-v1.0.md) | L1–L4 | 上游：六文件契约 + provenance |
| **本文档** | L5–L6 | 查询：KG 索引 + Agentic-RAG + rag_response |

### 11.4 已知 Gap 与 v1.1 扩展

| Gap | MVP 现状 | v1.1 规划 |
|-----|----------|----------|
| 无 Embedding | `kg_keyword_only` | `hybrid_block_entity_graph` + Chroma |
| `edges.json` 为空 | `traverse_graph` 返回 `[]` | 扩展 `relationship` 抽取 |
| 单轮问答 | 无 `thread_id` | LangGraph Checkpointer |
| 无流式 API | CLI stdout | FastAPI SSE |
| 无独立 `.venv` | 系统 Python | `agentic_rag_src/.venv` |

### 11.5 参考链接

- [BridgePipeline v1.0](./bridge-pipeline-specification-v1.0.md)
- [MinerU Pipeline v1.0](./mineru-pipeline-specification.md_v1.0.md)
- [LangExtract v1.0](./langextract_specification-v1.0.md)
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangChain DeepSeek Integration](https://docs.langchain.com/oss/python/integrations/chat/deepseek)
- [MVP 源码](../bridge_web_demo/run_agentic_rag_mvp.py)

### 11.6 版本变更记录

| 版本 | 日期 | 变更摘要 |
|------|------|---------|
| v1.0 | 2026-07-09 | 首次发布；整合 MinerU/Bridge 上游规范；定义 kg_index.json + rag_response 完整 Schema；22 项连通性测试标准；基于 `run_agentic_rag_mvp.py` 实测 |

---

**MVP 测试脚本**：[`bridge_web_demo/run_agentic_rag_mvp.py`](../bridge_web_demo/run_agentic_rag_mvp.py)  
**KG 查询索引产出**：`bridge_web_demo/kg_index/{stem}/kg_index.json`  
**上游索引入口**：`bridge_src/output/{stem}/bridge_index.json`
