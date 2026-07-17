# BridgePipeline 规范文档 v1.0

> **版本**：v1.0（基于本地 MVP 实测校验）  
> **流程定位**：GraphRAG **索引阶段核心流程**（MinerU 解析 → LangExtract 抽取 → 知识图谱索引产物）  
> **上游规范**：[MinerU v1.0](./mineru-pipeline-specification.md_v1.0.md) / [LangExtract v1.0](./langextract_specification-v1.0.md)  
> **实测环境**：Python 3.12.8；MinerU `3.4.0`（`hybrid`）；LangExtract `1.6.0`；DeepSeek `deepseek-chat`  
> **最后更新**：2026-07-09

---

## 目录

1. [Pipeline 概述与完整执行流程](#1-pipeline-概述与完整执行流程)
   - [1.2 环境隔离与 Pipeline 启动说明](#12-环境隔离与-pipeline-启动说明)
2. [本地实测脚本与目录结构](#2-本地实测脚本与目录结构)
3. [MinerU Pipeline 关键参数规范](#3-mineru-pipeline-关键参数规范)
4. [LangExtract Pipeline 关键参数规范](#4-langextract-pipeline-关键参数规范)
5. [组件接口对接规范](#5-组件接口对接规范)
6. [BridgePipeline 最终输出规范](#6-bridgepipeline-最终输出规范)
7. [本地实测输出文件清单](#7-本地实测输出文件清单)
8. [MVP 测试规范](#8-mvp-测试规范)
9. [附录：参数与文件速查](#9-附录参数与文件速查)

---

## 1. Pipeline 概述与完整执行流程

BridgePipeline 是 GraphRAG-Agent 项目中衔接 **MinerU 文档解析** 与 **LangExtract 结构化抽取** 的编排层，并将二者产出合并为 GraphRAG 索引阶段可直接消费的知识图谱中间产物。

```
┌──────────────────────────────────────────────────────────────────────────┐
│                  GraphRAG 索引阶段核心流程（BridgePipeline）                 │
├──────────────────────────────────────────────────────────────────────────┤
│  原始 PDF（samples/*.pdf）                                                 │
│       ↓  [L1] MinerU 云端解析（mineru_mvp/.venv）                          │
│  mineru-mvp/output/{stem}/  →  full.md / content_list_v2 / layout.json   │
│       ↓  [L2] Bridge 适配层（bridge_src/.venv）                            │
│  bridge_src/output/{stem}/  →  manifest.json + lx_input.txt              │
│       ↓  [L3] LangExtract 抽取（langextract_src/.venv，子进程调用）         │
│  extractions.jsonl                                                         │
│       ↓  [L4] KG 构建（bridge_src/.venv）                                  │
│  nodes.json + edges.json + bridge_index.json  →  GraphRAG 索引消费         │
└──────────────────────────────────────────────────────────────────────────┘
```

**设计原则**：

| 原则 | 说明 |
|------|------|
| 文件契约驱动 | 三组件通过约定目录与 JSON 文件传递数据，不共享 Python 进程 |
| 三环境隔离 | `mineru_mvp/.venv`、`langextract_src/.venv`、`bridge_src/.venv` 各自独立 |
| 布局侧车保留 | MinerU 的 `bbox`/`page_idx` 写入 `manifest.json`，KG 层合并至 `provenance` |
| 实测为准 | 本文档所有 Schema 以 `bridge_src/output/sample/` 实测产出为唯一标准 |

### 1.1 完整 Pipeline 执行思路（本地 MVP 实测）

```mermaid
sequenceDiagram
    participant MU as MinerU (mineru_mvp/.venv)
    participant BR as Bridge (bridge_src/.venv)
    participant AD as mineru_adapter.py
    participant LX as bridge_extract.py (langextract_src/.venv)
    participant KG as kg_builder.py
    participant API as DeepSeek API

    Note over MU: 前置：MinerU 已完成解析
    MU-->>BR: mineru-mvp/output/sample/ (5类核心文件)

    BR->>AD: adapt_mineru_output(mineru_dir, stem)
    AD->>AD: 读取 full.md，HTML 表格归一化
    AD->>AD: 解析 content_list_v2 → manifest.pages
    AD-->>BR: manifest.json + lx_input.txt

    BR->>LX: subprocess(langextract_src/.venv/python bridge_extract.py)
    LX->>API: Chat Completions (deepseek-chat)
    API-->>LX: JSON 抽取结果
    LX-->>BR: extractions.jsonl

    BR->>KG: build_kg_outputs(jsonl, manifest)
    KG->>KG: 节点去重 + manifest 块级 bbox 挂接
    KG-->>BR: nodes.json + edges.json + bridge_index.json
```

**逐步说明**：

| 步骤 | 环境 | 动作 | 模块 / 接口 | 说明 |
|------|------|------|-------------|------|
| 0a | `mineru_mvp/.venv` | 激活虚拟环境 | `mineru_mvp/.venv` | MinerU 阶段（可前置执行） |
| 0b | `mineru_mvp/.venv` | PDF 解析 | `run_mvp.py` | 产出 `mineru-mvp/output/{stem}/` |
| 1 | `bridge_src/.venv` | 激活虚拟环境 | `bridge_src/.venv` | **Bridge 必做** |
| 2 | `bridge_src/.venv` | 校验 MinerU 输入 | `mineru_adapter.py` | 检查 `full.md` 等非空 |
| 3 | `bridge_src/.venv` | 文本适配 | `mineru_adapter.py` | `full.md` → `lx_input.txt`（表格 HTML 转纯文本） |
| 4 | `bridge_src/.venv` | 构建侧车 | `mineru_adapter.py` | 解析 v2/layout → `manifest.json` |
| 5 | `langextract_src/.venv` | 子进程抽取 | `bridge_extract.py` | `fence_output=True`，DeepSeek 推理 |
| 6 | `bridge_src/.venv` | KG 构建 | `kg_builder.py` | JSONL + manifest → nodes/edges |
| 7 | `bridge_src/.venv` | 索引汇总 | `kg_builder.py` | 生成 `bridge_index.json` |
| 8 | `bridge_src/.venv` | 输出校验 | `verify_bridge_output.py` | 6 个文件 + 统计项 PASS |

**实测耗时**：约 **5.25 秒**（复用已有 MinerU 输出，仅 Bridge + LangExtract + KG 阶段）。

### 1.2 环境隔离与 Pipeline 启动说明

BridgePipeline 涉及三个独立虚拟环境，**启动 Bridge 脚本前必须激活 `bridge_src/.venv`**。

#### 1.2.1 三环境职责

| 环境目录 | 管理工具 | 职责 | 禁止事项 |
|----------|----------|------|----------|
| `mineru_mvp/.venv` | uv | MinerU 云端 API 调用 | 勿安装 LangExtract 依赖 |
| `langextract_src/.venv` | uv | LangExtract + DeepSeek 推理 | 勿安装 MinerU 依赖 |
| `bridge_src/.venv` | uv | 编排、适配、KG 构建 | 勿直接 `import langextract`（通过子进程调用） |

#### 1.2.2 Bridge 环境激活（必做）

| 平台 | 激活命令 |
|------|----------|
| Windows PowerShell | `cd bridge_src` → `.\.venv\Scripts\Activate.ps1` |
| Windows CMD | `cd bridge_src` → `.venv\Scripts\activate.bat` |
| Linux / macOS | `cd bridge_src` → `source .venv/bin/activate` |

```bash
python -c "import sys; print(sys.prefix)"
# 期望输出路径包含 bridge_src\.venv
```

#### 1.2.3 配置路径

| 配置 | 路径 | 内容 |
|------|------|------|
| MinerU Token | `mineru-mvp/.env` | `MINERU_API_TOKEN` |
| LLM API Key | `langextract_src/.env` | `OPENAI_API_KEY`、`OPENAI_BASE_URL` |
| 抽取 Schema | `bridge_src/extraction_config.json` | `prompt_description` + `examples` |

#### 1.2.4 Claude Code 约束

`bridge_src/CLAUDE.md` 记录了上述硬约束，供 AI 辅助开发时自动遵循。

---

## 2. 本地实测脚本与目录结构

### 2.1 测试脚本存放路径

```
GraphRAG-Agent/
├── mineru_mvp/.venv              # MinerU 隔离环境
├── mineru-mvp/
│   ├── run_mvp.py                # MinerU MVP 入口
│   └── output/{stem}/            # MinerU 上游产出
├── langextract_src/.venv         # LangExtract 隔离环境
├── langextract_src/
│   ├── test_deepseek_mvp.py      # LangExtract 独立 MVP
│   └── .env                      # DeepSeek API Key
└── bridge_src/                   # 【BridgePipeline 主目录】
    ├── CLAUDE.md                 # Claude Code 环境约束
    ├── .venv/                    # Bridge 隔离环境
    ├── run_bridge_mvp.py         # ★ Bridge MVP 主入口
    ├── bridge_pipeline.py        # 编排核心
    ├── mineru_adapter.py         # MinerU → 适配契约
    ├── bridge_extract.py         # LangExtract 抽取（子进程执行）
    ├── kg_builder.py             # KG 索引产物构建
    ├── verify_bridge_output.py   # 输出校验
    ├── extraction_config.json    # 领域抽取 Schema
    └── output/{stem}/            # Bridge 实测产出
        ├── manifest.json
        ├── lx_input.txt
        ├── extractions.jsonl
        ├── nodes.json
        ├── edges.json
        └── bridge_index.json
```

### 2.2 运行方式

```powershell
# 前置：MinerU 已完成解析（output/sample/ 存在）
cd bridge_src
.\.venv\Scripts\Activate.ps1

python run_bridge_mvp.py --mineru-dir ../mineru-mvp/output/sample --stem sample
python verify_bridge_output.py output/sample
```

---

## 3. MinerU Pipeline 关键参数规范

> 本节摘录 Bridge 对接所需的 MinerU 参数；完整说明见 [MinerU v1.0](./mineru-pipeline-specification.md_v1.0.md)。

### 3.1 请求参数（Bridge 上游依赖）

| 参数 | 类型 | MVP 实测值 | 含义 | 使用要求 |
|------|------|-----------|------|----------|
| `model_version` | `string` | `vlm` | 解析模型 | 非 HTML 源文件推荐 `vlm` |
| `language` | `string` | `ch` | OCR/语言识别 | 中英文默认 `ch` |
| `enable_formula` | `bool` | `true` | 公式解析 | vlm 下仅影响行内公式 |
| `enable_table` | `bool` | `true` | 表格解析 | 关闭后表格退化为图片 |
| `files[].name` | `string` | `sample.pdf` | 上传文件名 | 必须带正确后缀 |
| `files[].data_id` | `string` | 可选 | 业务追踪 ID | ≤128 字符 |

### 3.2 MinerU 输出参数（Bridge 输入侧）

| 文件 / 字段 | 类型 | 实测值（sample） | 含义 | Bridge 消费方式 |
|-------------|------|-----------------|------|----------------|
| `full.md` | `string` | 503 字符 | Markdown 主输出 | 适配为 `lx_input.txt` |
| `{uuid}_content_list.json` | `array` | 8 块 | 平铺内容块 | 写入 `manifest.block_count_v1` |
| `{uuid}_content_list_v2.json` | `array[]` | 1 页 | 按页分组块 | 写入 `manifest.pages`（bbox 溯源） |
| `layout.json` | `object` | `_backend=hybrid` | 完整布局 | 写入 `manifest.layout_meta` |
| `bbox` | `[int×4]` | 0–1000 归一化 | 块边界框 | 挂接至 `nodes[].provenance.block` |
| `page_idx` | `int` | 从 0 开始 | 页码 | 挂接至 `provenance.block.page_idx` |
| `{uuid}` | `string` | `790efced-6053-...` | 任务 UUID | 用于 `document_id` 与溯源 |

---

## 4. LangExtract Pipeline 关键参数规范

> 本节摘录 Bridge 对接所需的 LangExtract 参数；完整说明见 [LangExtract v1.0](./langextract_specification-v1.0.md)。

### 4.1 `bridge_extract.py` 调用参数

| 参数 | 类型 | Bridge 实测值 | 含义 | 使用要求 |
|------|------|--------------|------|----------|
| `--input` | `path` | `lx_input.txt` | 适配后的纯文本 | 必填；UTF-8 |
| `--config` | `path` | `extraction_config.json` | 抽取 Schema | 必填 |
| `--output` | `path` | `extractions.jsonl` | 输出 JSONL | 必填 |
| `--document-id` | `string` | `sample_{uuid}` | 文档 ID | 推荐 `{stem}_{mineru_uuid}` |

### 4.2 `lx.extract()` 参数

| 参数 | 类型 | Bridge 实测值 | 含义 | 使用要求 |
|------|------|--------------|------|----------|
| `text_or_documents` | `str` | `lx_input.txt` 全文（418 字符） | 待抽取文本 | 来自适配层 |
| `prompt_description` | `str` | 见 `extraction_config.json` | 任务指令 | 定义 4 类实体 |
| `examples` | `list` | 1 条 few-shot | 输出风格引导 | 无 schema 时必填 |
| `model` | `OpenAILanguageModel` | 预实例化 | Provider 实例 | DeepSeek 必填 |
| `fence_output` | `bool` | `True` | fenced JSON 输出 | OpenAI 兼容端点**必须** |
| `use_schema_constraints` | `bool` | `False` | Structured Output | DeepSeek **必须 False** |
| `max_char_buffer` | `int` | `2000` | 分块大小 | 长文档时调整 |

### 4.3 `OpenAILanguageModel` 参数

| 参数 | 类型 | Bridge 实测值 | 含义 | 使用要求 |
|------|------|--------------|------|----------|
| `model_id` | `string` | `deepseek-chat` | 模型名 | 来自 `extraction_config.json` |
| `api_key` | `string` | `OPENAI_API_KEY` | API 密钥 | 读取 `langextract_src/.env` |
| `base_url` | `string` | `https://api.deepseek.com` | 兼容端点 | DeepSeek 必填 |
| `temperature` | `float` | `0.0` | 采样温度 | 抽取任务建议 0 |
| `max_workers` | `int` | `1` | 并行数 | Bridge MVP 串行 |

### 4.4 `extraction_config.json` 领域 Schema（Bridge 实测）

| `extraction_class` | 含义 | 实测数量 |
|--------------------|------|----------|
| `component` | 系统/工具组件 | 2（MinerU、GraphRAG） |
| `concept` | 技术概念 | 2 |
| `configuration` | 配置项 | 2（Model=vlm、Language=ch） |
| `format` | 数据格式 | 3（PDF、Markdown、JSON） |

---

## 5. 组件接口对接规范

### 5.1 对接总览

```
MinerU 输出目录                Bridge 适配层                 LangExtract              KG 构建
─────────────────────────────────────────────────────────────────────────────────────────
full.md                  →    lx_input.txt            →    text_or_documents     →    nodes.json
content_list_v2.json     →    manifest.pages[]        →    (不传入)              →    provenance.block
layout.json              →    manifest.layout_meta    →    (不传入)              →    bridge_index.mineru_summary
(无)                     →    document_id 生成        →    --document-id         →    nodes[].provenance.document_id
```

**传输方式**：本地文件系统读写（无 HTTP / 消息队列）；LangExtract 通过 `subprocess` 跨环境调用。

### 5.2 阶段一：MinerU → Bridge 适配层

#### 5.2.1 输入契约

| 项目 | 规范 |
|------|------|
| 输入路径 | `mineru-mvp/output/{stem}/`（MinerU 解压目录） |
| 必检文件 | `full.md`、`*_content_list.json`、`*_content_list_v2.json`、`layout.json` |
| 前置校验 | 建议先通过 MinerU `verify_output.py` |

#### 5.2.2 适配处理逻辑

| 步骤 | 处理 | 说明 |
|------|------|------|
| 1 | 读取 `full.md` | 保留 Markdown 结构 |
| 2 | HTML 表格归一化 | `<table>` → `行1 | 行2` 纯文本（实测 503→418 字符） |
| 3 | 解析 `content_list_v2` | 提取每页每块的 `type`、`text`、`bbox_norm` |
| 4 | 解析 `layout.json` | 提取 `_backend`、`_version_name`、`page_size` |
| 5 | 写入契约文件 | `lx_input.txt` + `manifest.json` |

#### 5.2.3 输出契约

| 文件 | 路径 | 实测大小 |
|------|------|----------|
| `lx_input.txt` | `bridge_src/output/{stem}/` | 434 B |
| `manifest.json` | `bridge_src/output/{stem}/` | 3969 B |

**`manifest.json` 关键字段**：

| 字段 | 类型 | 实测值 | 含义 |
|------|------|--------|------|
| `schema_version` | `string` | `"1.0"` | 契约版本 |
| `source_stem` | `string` | `"sample"` | 文档标识 |
| `mineru_uuid` | `string` | `790efced-6053-...` | MinerU 任务 UUID |
| `input_strategy` | `string` | `"full_md"` | 输入策略 |
| `full_md_chars_raw` | `int` | `503` | 原始字符数 |
| `full_md_chars_normalized` | `int` | `418` | 归一化后字符数 |
| `page_count_v2` | `int` | `1` | v2 页数 |
| `block_count_v1` | `int` | `8` | v1 块数 |
| `layout_meta.backend` | `string` | `"hybrid"` | 实测后端 |
| `pages[].blocks[].bbox_norm` | `[int×4]` | `[47,38,396,59]` | 0–1000 归一化坐标 |

### 5.3 阶段二：Bridge 适配层 → LangExtract

#### 5.3.1 衔接逻辑

| 项目 | 规范 |
|------|------|
| 执行环境 | `langextract_src/.venv`（子进程，非 Bridge 进程内 import） |
| 调用命令 | `{langextract_src}/.venv/Scripts/python.exe bridge_extract.py ...` |
| 文本输入 | `lx_input.txt`（**禁止**直接传 `full.md` 原始 HTML 表格） |
| 文档 ID | `{stem}_{mineru_uuid}`，实测 `sample_790efced-6053-41e5-b9bf-75c7d820026a` |
| API 配置 | 读取 `langextract_src/.env`（非 `bridge_src/.env`） |

#### 5.3.2 LangExtract 输出契约

| 文件 | 路径 | 实测大小 |
|------|------|----------|
| `extractions.jsonl` | `bridge_src/output/{stem}/` | 2901 B |

**实测抽取统计**：

| 指标 | 实测值 |
|------|--------|
| 实体总数 | 9 |
| `char_interval` 非空 | **9/9**（Bridge 实测优于独立 MVP） |
| `alignment_status` | `match_exact` 6 个、`match_fuzzy` 3 个 |
| 类别 | component(2)、concept(2)、configuration(2)、format(3) |

### 5.4 阶段三：LangExtract → KG 索引产物

#### 5.4.1 衔接逻辑

| 步骤 | 输入 | 输出 | 规则 |
|------|------|------|------|
| 节点生成 | `extractions[]`（非 relationship） | `nodes.json` | `id = "{class}:{text}"`，去重 |
| 边生成 | `extraction_class=relationship` | `edges.json` | 需 `attributes.source/target`；实测 0 条 |
| 溯源合并 | `extractions` + `manifest.pages` | `nodes[].provenance` | 子串匹配块 → 挂接 `bbox_norm` |
| 索引汇总 | 全部产出 + 统计 | `bridge_index.json` | GraphRAG 索引入口 |

#### 5.4.2 溯源合并规则（实测）

```
1. 若 extraction_text 命中 manifest.pages[].blocks[].text → 写入 provenance.block（含 page_idx、bbox_norm）
2. 否则若 extraction_text 为 source_text 子串 → provenance.grounding = "substring_match"
3. 否则 → provenance.grounding = "ungrounded"
```

实测：**9/9 节点**通过规则 1 获得块级 `bbox` 溯源。

### 5.5 接口对接约束汇总

| 约束 | 说明 |
|------|------|
| LangExtract 不接受 PDF/JSON/bbox | 布局信息仅通过 manifest 侧车传递 |
| Bridge 不可在同一进程 import langextract | 必须通过子进程 + `langextract_src/.venv` |
| `document_id` 必须跨阶段一致 | 适配层生成 → LangExtract 覆盖 → KG/bridge_index 引用 |
| 表格 HTML 必须预处理 | 否则影响 LLM 抽取质量 |
| 三环境 `.env` 不可混用 | Token 与 API Key 分文件管理 |

---

## 6. BridgePipeline 最终输出规范

> **以下 Schema 以 `bridge_src/output/sample/` 实测产出为唯一标准。**

### 6.1 输出文件总览

每个 `{stem}` 产出 **6 个文件**：

| # | 文件 | 类型 | 实测大小 | 角色 |
|---|------|------|----------|------|
| 1 | `manifest.json` | JSON | 3969 B | MinerU 布局侧车 + 适配元数据 |
| 2 | `lx_input.txt` | 纯文本 | 434 B | LangExtract 实际输入 |
| 3 | `extractions.jsonl` | JSONL | 2901 B | LangExtract 结构化抽取结果 |
| 4 | `nodes.json` | JSON 数组 | 6778 B | 知识图谱节点 |
| 5 | `edges.json` | JSON 数组 | 2 B（`[]`） | 知识图谱边 |
| 6 | `bridge_index.json` | JSON | 1826 B | **GraphRAG 索引入口文件** |

### 6.2 `bridge_index.json`（GraphRAG 索引入口）

**实测样例**：

```json
{
  "schema_version": "1.0",
  "pipeline": "BridgePipeline",
  "stage": "graphrag_index",
  "source_stem": "sample",
  "document_id": "sample_790efced-6053-41e5-b9bf-75c7d820026a",
  "mineru_uuid": "790efced-6053-41e5-b9bf-75c7d820026a",
  "input_strategy": "full_md",
  "files": { "...": "绝对路径" },
  "mineru_summary": {
    "backend": "hybrid",
    "version_name": "3.4.0",
    "page_count_v2": 1,
    "block_count_v1": 8,
    "full_md_chars_normalized": 418
  },
  "langextract_summary": {
    "extraction_count": 9,
    "text_chars": 418
  },
  "kg_summary": {
    "node_count": 9,
    "edge_count": 0,
    "grounded_node_count": 9,
    "ungrounded_node_count": 0,
    "extraction_classes": ["component", "concept", "configuration", "format"]
  },
  "pipeline_meta": {
    "elapsed_sec": 5.25,
    "langextract_python": ".../langextract_src/.venv/Scripts/python.exe",
    "config_path": ".../bridge_src/extraction_config.json"
  }
}
```

#### 6.2.1 顶层字段规范

| 字段 | 类型 | 必填 | 含义 | GraphRAG 使用场景 |
|------|------|------|------|------------------|
| `schema_version` | `string` | ✅ | 契约版本，实测 `"1.0"` | 版本兼容检查 |
| `pipeline` | `string` | ✅ | 固定 `"BridgePipeline"` | 流程识别 |
| `stage` | `string` | ✅ | 固定 `"graphrag_index"` | 索引阶段路由 |
| `source_stem` | `string` | ✅ | 源文档标识 | 索引分区键 |
| `document_id` | `string` | ✅ | `{stem}_{uuid}` | 全文溯源 ID |
| `mineru_uuid` | `string` | ✅ | MinerU 任务 UUID | 关联原始解析 |
| `input_strategy` | `string` | ✅ | 实测 `"full_md"` | 适配策略审计 |
| `files` | `object` | ✅ | 全部产出文件绝对路径 | 索引器加载路径 |
| `mineru_summary` | `object` | ✅ | MinerU 侧统计 | 解析质量监控 |
| `langextract_summary` | `object` | ✅ | 抽取侧统计 | 抽取质量监控 |
| `kg_summary` | `object` | ✅ | 图谱侧统计 | 索引规模预估 |
| `pipeline_meta` | `object` | ✅ | 运行元数据 | 调试与审计 |

### 6.3 `nodes.json` 节点规范

**单节点 Schema（实测）**：

```json
{
  "id": "component:MinerU",
  "label": "component",
  "name": "MinerU",
  "properties": { "role": "cloud parsing pipeline" },
  "provenance": {
    "document_id": "sample_790efced-6053-41e5-b9bf-75c7d820026a",
    "mineru_uuid": "790efced-6053-41e5-b9bf-75c7d820026a",
    "source_stem": "sample",
    "char_interval": { "start_pos": 3, "end_pos": 9 },
    "alignment_status": "match_exact",
    "block": {
      "page_idx": 0,
      "bbox_norm": [47, 38, 396, 59],
      "block_type": "title",
      "source_file": "790efced-..._content_list_v2.json"
    }
  }
}
```

| 字段 | 类型 | 含义 | GraphRAG 使用场景 |
|------|------|------|------------------|
| `id` | `string` | `{label}:{name}` 唯一键 | 图数据库节点 ID |
| `label` | `string` | 实体类型 | 节点 Label / 索引分类 |
| `name` | `string` | 实体名称（原文片段） | 检索词、展示名 |
| `properties` | `object` | LLM 抽取的属性 | 节点属性索引 |
| `provenance.document_id` | `string` | 文档溯源 | 引文回溯 |
| `provenance.char_interval` | `object\|null` | 字符位置 | 精确定位（实测 9/9 非空） |
| `provenance.alignment_status` | `string\|null` | 对齐状态 | 质量过滤 |
| `provenance.block` | `object\|null` | MinerU 块级溯源 | **版面级引文定位** |
| `provenance.block.bbox_norm` | `[int×4]` | 0–1000 归一化 bbox | 前端高亮 |
| `provenance.block.page_idx` | `int` | 页码（从 0） | 分页展示 |

### 6.4 `edges.json` 边规范

| 字段 | 类型 | 含义 | 使用场景 |
|------|------|------|----------|
| `source` | `string` | 源节点名称 | 图遍历起点 |
| `target` | `string` | 目标节点名称 | 图遍历终点 |
| `type` | `string` | 关系类型 | 边 Label |
| `properties` | `object` | 关系属性 | 边权重/元数据 |
| `provenance` | `object` | 溯源（同节点） | 引文回溯 |

> 实测 `edges.json` 为 `[]`（`extraction_config.json` 未定义 `relationship` 类）。需在 Schema 中增加关系抽取后方可产出边。

### 6.5 `extractions.jsonl` 规范

单行 JSON，字段与 [LangExtract v1.0 §6.4](./langextract_specification-v1.0.md) 一致。Bridge 实测差异：

| 对比项 | 独立 LangExtract MVP | Bridge 实测 |
|--------|---------------------|-------------|
| `document_id` | `doc_5be71d1a`（自动） | `sample_{uuid}`（显式） |
| `char_interval` 非空率 | 0/9 | **9/9** |
| 输入文本 | 手工模拟中文 | MinerU `full.md` 适配后英文 |

### 6.6 GraphRAG 索引消费指南

| 索引类型 | 推荐数据源 | 说明 |
|----------|-----------|------|
| 实体索引 | `nodes.json` → `id` + `name` + `properties` | 主实体库 |
| 关系索引 | `edges.json` | 图遍历（当前需扩展 relationship 抽取） |
| 全文索引 | `lx_input.txt` 或 `extractions.jsonl.text` | 语义检索 |
| 引文溯源 | `nodes[].provenance.block` | 版面级定位 |
| 流程入口 | `bridge_index.json` | 索引器首先加载此文件 |

---

## 7. 本地实测输出文件清单

### 7.1 端到端文件链路（sample 实测）

```
mineru-mvp/output/sample/          bridge_src/output/sample/
├── full.md (503B)          →     ├── lx_input.txt (434B)
├── *_content_list.json     →     ├── manifest.json (3969B)
├── *_content_list_v2.json  →     │
├── layout.json             →     │
├── *_model.json            →     ├── extractions.jsonl (2901B)
└── images/ (1张)           →     ├── nodes.json (6778B)
                                  ├── edges.json (2B)
                                  └── bridge_index.json (1826B)
```

### 7.2 统计汇总（sample 实测）

| 阶段 | 文件数 | 关键指标 |
|------|--------|----------|
| MinerU 输入 | 5+1 images | 1 页、8 块、backend=hybrid |
| Bridge 产出 | **6** | 9 节点、0 边、9/9 溯源 |
| 总耗时 | — | 5.25s（Bridge 阶段） |

---

## 8. MVP 测试规范

### 8.1 前置条件

| 条件 | 必填 | 说明 |
|------|------|------|
| `mineru-mvp/output/{stem}/` 存在 | ✅ | MinerU 已解析 |
| `bridge_src/.venv` 已创建 | ✅ | `uv venv --python 3.12` |
| `langextract_src/.venv` 已安装 LangExtract | ✅ | 子进程依赖 |
| `langextract_src/.env` 已配置 | ✅ | DeepSeek API Key |
| `bridge_src/.venv` 已激活 | ✅ | 提示符 `(.venv)` |

### 8.2 执行命令

```powershell
cd bridge_src
.\.venv\Scripts\Activate.ps1
python run_bridge_mvp.py --mineru-dir ../mineru-mvp/output/sample --stem sample
python verify_bridge_output.py output/sample
```

### 8.3 通过标准

| 检查项 | 条件 | 实测 |
|--------|------|------|
| 6 个输出文件存在且非空 | `verify_bridge_output.py` | ✅ |
| `extractions.count > 0` | ≥1 | ✅ 9 |
| `nodes.count > 0` | ≥1 | ✅ 9 |
| `bridge_index.stage` | `graphrag_index` | ✅ |
| `manifest.mineru_uuid` 非空 | 已解析 | ✅ |
| 退出码 | `0` | ✅ |

### 8.4 Web 可视化工具（实测）

单页 HTML 工具位于 `bridge_src/web/index.html`，通过 FastAPI 提供全链路可视化：

```powershell
cd bridge_src
.\.venv\Scripts\Activate.ps1
uv pip install -r requirements-web.txt   # 首次
python run_visualizer.py
# 浏览器打开 http://127.0.0.1:8766
```

| API | 方法 | 说明 |
|-----|------|------|
| `/api/pipeline/upload` | POST | 上传 PDF，自动触发全链路 |
| `/api/pipeline/jobs/{id}/events` | GET (SSE) | 实时推送解析/抽取事件 |
| `/api/pipeline/jobs/{id}/result` | GET | 获取 nodes/edges/bridge_index |

**Web 实测（sample.pdf）**：总耗时 **10.48s**，9 个实体，9 个图谱节点，SSE 事件 42 条。

---

## 9. 附录：参数与文件速查

### 9.1 三环境依赖

| 环境 | Python | 关键依赖 |
|------|--------|----------|
| `mineru_mvp/.venv` | 3.12+ | `requests` 等（见 `mineru-mvp/requirements.txt`） |
| `langextract_src/.venv` | 3.12.8 | `langextract 1.6.0`、`openai 2.44.0` |
| `bridge_src/.venv` | 3.12.8 | 标准库 only（编排脚本） |

### 9.2 参考链接

- [MinerU Pipeline v1.0](./mineru-pipeline-specification.md_v1.0.md)
- [LangExtract Pipeline v1.0](./langextract_specification-v1.0.md)
- [Bridge CLAUDE.md](../bridge_src/CLAUDE.md)
- [MinerU CLAUDE.md](../mineru_mvp/CLAUDE.md)
- [LangExtract CLAUDE.md](../langextract_src/CLAUDE.md)

### 9.3 版本变更记录

| 版本 | 日期 | 变更摘要 |
|------|------|---------|
| v1.0 | 2026-07-09 | 首次发布；基于 `bridge_src/output/sample/` 实测；明确三环境隔离、文件契约对接、6 项最终输出规范 |
| v1.0.1 | 2026-07-09 | 新增 Web 可视化工具（`bridge_src/web/index.html` + `api_server.py`） |

---

**本地 MVP 脚本**：`bridge_src/run_bridge_mvp.py`  
**Bridge 独立虚拟环境**：`bridge_src/.venv`（启动说明见 `bridge_src/CLAUDE.md`）
