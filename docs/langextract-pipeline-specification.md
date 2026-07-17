# LangExtract Pipeline 规范文档

> **最新完整版（含本地 MVP 实测校验）**：[`langextract_specification-v1.0.md`](./langextract_specification-v1.0.md)  
> **本地测试脚本**：`langextract_src/test_deepseek_mvp.py`  
> **版本依据**：LangExtract v1.6.0（源码路径：`langextract/`）  
> **文档用途**：作为多模态 RAG / GraphRAG 系统集成 LangExtract 数据抽取后端的接口规范参考  
> **最后更新**：2026-07-09

---

## 目录

1. [Pipeline 概述](#1-pipeline-概述)
2. [输入规范](#2-输入规范)
3. [文本模型接入规范](#3-文本模型接入规范)
4. [输出数据格式规范](#4-输出数据格式规范)
5. [附录：Pipeline 参数速查](#5-附录pipeline-参数速查)

---

## 1. Pipeline 概述

LangExtract 的核心 Pipeline 是一条**基于 LLM 的结构化信息抽取链路**，不包含文档解析、向量索引、图数据库或检索问答能力。

```
┌─────────────────────────────────────────────────────────────────┐
│                     LangExtract Core Pipeline                    │
├─────────────────────────────────────────────────────────────────┤
│  输入（纯文本 / Document / URL 文本）                              │
│       ↓                                                          │
│  Prompt 构建（prompt_description + examples / output_schema）     │
│       ↓                                                          │
│  文本分块（chunking，受 max_char_buffer 控制）                     │
│       ↓                                                          │
│  LLM 推理（Gemini / OpenAI / Ollama 等文本模型）                   │
│       ↓                                                          │
│  输出解析 & 原文对齐（Resolver + WordAligner）                     │
│       ↓                                                          │
│  输出（AnnotatedDocument / JSONL / HTML 可视化）                  │
└─────────────────────────────────────────────────────────────────┘
```

**入口 API**：`langextract.extract()`（别名 `lx.extract()`）

---

## 2. 输入规范

### 2.1 主输入：`text_or_documents`

`extract()` 的第一个参数 `text_or_documents` 支持以下三种形态：

| 输入类型 | Python 类型 | 返回值类型 | 说明 |
|----------|-------------|------------|------|
| 单条文本 | `str` | `AnnotatedDocument` | 最常用方式，直接传入 UTF-8 纯文本 |
| 批量文档 | `Iterable[Document]` | `list[AnnotatedDocument]` | 多文档并行/串行处理 |
| URL 文本 | `str`（http/https） | `AnnotatedDocument` | 需显式设置 `fetch_urls=True` |

#### 2.1.1 纯文本字符串（`str`）

```python
import langextract as lx

result = lx.extract(
    text_or_documents="患者张三，男，45岁，诊断为2型糖尿病。",
    prompt_description="抽取患者姓名、性别、年龄和诊断信息。",
    examples=[...],
    model_id="gemini-3.5-flash",
)
# result 类型: AnnotatedDocument
```

**约束**：
- 必须是已解码的 UTF-8 字符串
- 不支持二进制内容（PDF 字节流、图片等）
- PDF/DOCX 等格式需在外部预处理为纯文本后再传入

#### 2.1.2 Document 对象（批量输入）

```python
import langextract as lx

documents = [
    lx.data.Document(
        text="第一条文档的纯文本内容。",
        document_id="doc-001",           # 可选，不填则自动生成 doc_{uuid}
        additional_context="补充上下文",  # 可选，追加到 Prompt
    ),
    lx.data.Document(text="第二条文档的纯文本内容。"),
]

results = lx.extract(
    text_or_documents=documents,
    prompt_description="...",
    examples=[...],
    model_id="gemini-3.5-flash",
)
# results 类型: list[AnnotatedDocument]
```

**`Document` 字段规范**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `text` | `str` | ✅ | 文档纯文本内容 |
| `document_id` | `str \| None` | ❌ | 文档唯一标识；未设置时自动生成 `doc_{8位hex}` |
| `additional_context` | `str \| None` | ❌ | 附加 Prompt 上下文，用于补充领域说明 |

#### 2.1.3 URL 远程文本（可选）

```python
result = lx.extract(
    text_or_documents="https://www.gutenberg.org/files/1513/1513-0.txt",
    prompt_description="...",
    examples=[...],
    model_id="gemini-3.5-flash",
    fetch_urls=True,  # 必须显式开启，默认 False
)
```

**约束与安全说明**：
- 仅支持 `http://` 或 `https://` 协议
- 下载内容为文本（支持 utf-8 / latin-1 / ascii / utf-16 解码）
- `fetch_urls=True` 存在 SSRF 风险，**仅在 URL 来源可信且进程处于沙箱环境时启用**
- 默认行为：所有字符串均视为字面文本，不做网络请求

---

### 2.2 任务配置输入（Prompt 侧）

除文档文本外，Pipeline 还需要以下任务配置参数：

#### 2.2.1 `prompt_description`（任务指令）

| 属性 | 规范 |
|------|------|
| 类型 | `str \| None` |
| 必填 | 推荐填写 |
| 作用 | 描述抽取目标、输出规则、领域约束 |

```python
prompt_description = """
从临床文本中抽取以下信息：
1. 患者基本信息（姓名、年龄、性别）
2. 诊断结果
3. 用药信息
使用原文精确片段，不要改写或合并实体。
"""
```

#### 2.2.2 `examples`（Few-shot 示例）

| 属性 | 规范 |
|------|------|
| 类型 | `Sequence[ExampleData] \| None` |
| 必填 | 与 `output_schema` 二选一；无 schema 时**必须提供至少 1 条** |
| 作用 | 通过示例引导 LLM 输出结构与抽取风格 |

**`ExampleData` 结构**：

```python
lx.data.ExampleData(
    text="示例输入文本（纯文本）",
    extractions=[
        lx.data.Extraction(
            extraction_class="entity",       # 抽取类别（自定义字符串）
            extraction_text="原文精确片段",   # 必须来自 text 字段
            attributes={"key": "value"},     # 可选结构化属性
        ),
    ],
)
```

**最佳实践**：
- `extraction_text` 应为 `text` 中的**原文 verbatim 片段**，按出现顺序排列
- 示例不对齐时，默认触发 `PromptValidationLevel.WARNING` 警告
- 可通过 `prompt_validation_level=ERROR` 强制校验失败

#### 2.2.3 `output_schema`（可选，替代示例约束）

| 属性 | 规范 |
|------|------|
| 类型 | `JsonSchema \| None` |
| 必填 | 否（与 examples 互补或替代） |
| 支持 Provider | Gemini、OpenAI（需模型支持 Structured Output） |
| 限制 | 不可与 `fence_output=True` 同时使用；格式必须为 JSON |

```python
from langextract.schema import extractions_schema

result = lx.extract(
    text_or_documents="...",
    prompt_description="...",
    output_schema=extractions_schema(...),
    model_id="gemini-3.5-flash",
)
```

---

### 2.3 文件级输入（间接支持）

LangExtract **不直接解析** PDF/DOCX 等二进制文档，但提供以下文件辅助接口：

#### 2.3.1 CSV 批量加载（`io.Dataset`）

```python
from langextract import io
import pathlib

dataset = io.Dataset(
    input_path=pathlib.Path("documents.csv"),
    id_key="doc_id",      # CSV 中的文档 ID 列名
    text_key="content",   # CSV 中的文本内容列名
)

documents = list(dataset.load(delimiter=","))
# 产出: Iterator[Document]
```

| 文件格式 | 支持情况 | 说明 |
|----------|----------|------|
| `.csv` | ✅ | 通过 `io.Dataset.load()` 读取指定列 |
| 其他格式 | ❌ | 抛出 `NotImplementedError` |

#### 2.3.2 JSONL 结果加载（非原始输入）

```python
from langextract import io
import pathlib

for annotated_doc in io.load_annotated_documents_jsonl(
    pathlib.Path("extraction_results.jsonl")
):
    print(annotated_doc.document_id)
```

> JSONL 用于加载**已抽取的结果**，不能作为原始文档输入。

---

### 2.4 支持的输入类型汇总

| 类别 | 格式/类型 | 直接支持 | 接入方式 |
|------|-----------|----------|----------|
| 纯文本 | `str` | ✅ | `lx.extract(text_or_documents="...")` |
| 文档对象 | `Document` | ✅ | `lx.extract(text_or_documents=[Document(...)])` |
| 远程 URL 文本 | `http(s)://...` | ⚠️ | `fetch_urls=True` |
| CSV 文件 | `.csv` | ⚠️ | `io.Dataset.load()` → `Document` 列表 |
| JSONL 结果文件 | `.jsonl` | ⚠️ | 仅用于加载/可视化已有结果 |
| PDF | `.pdf` | ❌ | 需外部解析（PyMuPDF 等）→ `str` |
| DOCX | `.docx` | ❌ | 需外部解析（python-docx 等）→ `str` |
| 图片/音频/视频 | 多媒体 | ❌ | 需 OCR/ASR 预处理 → `str` |
| 二进制文件 | 任意 | ❌ | 不支持 |

---

### 2.5 不支持的输入（集成时注意）

- **多模态输入**：不接受图片、表格截图、音频等；Pipeline 内部仅传递字符串 Prompt 给 LLM
- **Embedding 向量**：无向量输入接口
- **数据库记录**：无 ORM/DB 连接器，需自行查询后转为 `str` 或 `Document`
- **PDF/DOCX 原生解析**：不在 LangExtract 职责范围内

---

## 3. 文本模型接入规范

### 3.1 模型类型要求

LangExtract **仅支持文本生成类 LLM（Text-to-Text）**，不支持多模态模型作为 Pipeline 输入端。

| 模型类型 | 是否支持 | 说明 |
|----------|----------|------|
| 文本生成 LLM | ✅ | Gemini、GPT、Ollama 本地模型等 |
| 多模态模型（Vision/Audio） | ❌ | 无 image/audio 输入路径 |
| Embedding 模型 | ❌ | 非必需，Pipeline 内无调用 |
| Reranker 模型 | ❌ | 不支持 |

底层抽象接口 `BaseLanguageModel.infer()` 的输入为 `Sequence[str]`（字符串 Prompt 批次），所有 Provider 均遵循此规范。

---

### 3.2 内置 Provider 与模型路由

LangExtract 通过 **Router 模式** 按 `model_id` 正则自动选择 Provider：

| Provider | 入口点 | 路由规则（model_id 前缀/模式） | 默认模型 |
|----------|--------|-------------------------------|----------|
| **Gemini** | `langextract.providers.gemini:GeminiLanguageModel` | `^gemini` | `gemini-3.5-flash` |
| **OpenAI** | `langextract.providers.openai:OpenAILanguageModel` | `^gpt-4`, `^gpt4.`, `^gpt-5`, `^gpt5.` | `gpt-4o-mini` |
| **Ollama** | `langextract.providers.ollama:OllamaLanguageModel` | `^gemma`, `^llama`, `^mistral`, `^qwen` 等 | 取决于本地安装 |

> Ollama 支持的完整模式列表见 `langextract/providers/patterns.py`。

---

### 3.3 三种模型接入方式

#### 方式一：简化接入（推荐）

```python
result = lx.extract(
    text_or_documents="...",
    prompt_description="...",
    examples=[...],
    model_id="gemini-3.5-flash",   # 自动路由到 Gemini Provider
    api_key="your-api-key",        # 可选，也可通过环境变量
)
```

#### 方式二：ModelConfig 显式配置

```python
from langextract.factory import ModelConfig

result = lx.extract(
    text_or_documents="...",
    prompt_description="...",
    examples=[...],
    config=ModelConfig(
        model_id="gpt-4o",
        provider="openai",                    # 显式指定 Provider
        provider_kwargs={
            "api_key": "sk-...",
            "base_url": "https://api.openai.com/v1",  # 可选，兼容端点
            "temperature": 0.0,
            "max_workers": 10,
        },
    ),
)
```

#### 方式三：预实例化 Model 对象

```python
from langextract.providers.ollama import OllamaLanguageModel

model = OllamaLanguageModel(
    model_id="qwen2.5:7b",
    model_url="http://localhost:11434",
)

result = lx.extract(
    text_or_documents="...",
    prompt_description="...",
    examples=[...],
    model=model,  # 直接传入，优先级最高
)
```

---

### 3.4 各 Provider 接入参数

#### 3.4.1 Gemini Provider

**依赖**：`google-genai>=1.39.0`（已包含在默认安装中）

**认证方式（二选一）**：

| 方式 | 参数 | 环境变量 |
|------|------|----------|
| AI Studio API Key | `api_key="..."` | `LANGEXTRACT_API_KEY` 或 `GEMINI_API_KEY` |
| Vertex AI 服务账号 | `language_model_params={"vertexai": True, "project": "...", "location": "..."}` | GCP 默认凭据链 |

```python
# AI Studio
result = lx.extract(..., model_id="gemini-3.5-flash", api_key="AIza...")

# Vertex AI
result = lx.extract(
    ...,
    model_id="gemini-3.5-flash",
    language_model_params={
        "vertexai": True,
        "project": "my-gcp-project",
        "location": "us-central1",
    },
)
```

**推荐模型**：`gemini-3.5-flash`（默认，性价比最优）

**可选高级参数**（`language_model_params`）：
- `max_retries` / `retry_delay` / `max_retry_delay`：重试策略
- `http_options`：HTTP 客户端配置
- `batch`：Vertex AI Batch API 配置（大规模离线任务，需 GCS）

#### 3.4.2 OpenAI Provider

**依赖**：`pip install langextract[openai]`（即 `openai>=1.50.0`）

```python
result = lx.extract(
    ...,
    model_id="gpt-4o",  # 或 gpt-4o-mini, gpt-5 等
    # api_key 默认读取 OPENAI_API_KEY 或 LANGEXTRACT_API_KEY
)
```

**OpenAI 兼容端点**：

```python
config = ModelConfig(
    model_id="my-custom-model",
    provider="openai",
    provider_kwargs={
        "api_key": "sk-...",
        "base_url": "https://my-compatible-api.com/v1",
    },
)
```

**Batch API（可选）**：

```python
language_model_params={
    "batch": {
        "enabled": True,
        "threshold": 50,       # 低于此数量仍走实时 API
        "poll_interval": 10,
    }
}
```

#### 3.4.3 Ollama Provider（本地部署）

**依赖**：本地运行 Ollama 服务（默认 `http://localhost:11434`）

```python
result = lx.extract(
    ...,
    model_id="qwen2.5:7b",
    language_model_params={
        "model_url": "http://localhost:11434",  # 可选
    },
)
```

**环境变量**：`OLLAMA_BASE_URL`（默认 `http://localhost:11434`）

**特点**：
- 无需 API Key
- 不支持 `output_schema` Structured Output（依赖 Prompt + 解析）
- 适合开发测试与离线场景

---

### 3.5 环境变量汇总

| 环境变量 | 适用 Provider | 说明 |
|----------|---------------|------|
| `LANGEXTRACT_API_KEY` | Gemini / OpenAI | 通用 API Key（优先级见 factory 逻辑） |
| `GEMINI_API_KEY` | Gemini | Gemini 专用 Key |
| `OPENAI_API_KEY` | OpenAI | OpenAI 专用 Key |
| `OLLAMA_BASE_URL` | Ollama | 本地 Ollama 服务地址 |

---

### 3.6 自定义 Provider 扩展

LangExtract 支持通过插件机制注册第三方 Provider，无需修改核心代码：

```python
from langextract.providers import router
from langextract.core import base_model

@router.register(r"^my-model", priority=10)
class MyProvider(base_model.BaseLanguageModel):
    def infer(self, batch_prompts, **kwargs):
        ...
```

发布时需注册 `pyproject.toml` entry point：

```toml
[project.entry-points."langextract.providers"]
myprovider = "my_package.provider:MyProvider"
```

---

### 3.7 模型能力要求

| 能力 | 是否必需 | 说明 |
|------|----------|------|
| 文本生成 | ✅ 必需 | 所有 Provider 的基础能力 |
| Structured Output / JSON Mode | 推荐 | Gemini/OpenAI 可保证输出格式；Ollama 依赖 Prompt 约束 |
| Embedding | ❌ 不需要 | Pipeline 不使用 |
| 多模态理解 | ❌ 不需要 | Pipeline 不使用 |
| 外部数据库 | ❌ 不需要 | Pipeline 不使用 |

---

## 4. 输出数据格式规范

### 4.1 Pipeline 直接返回值

#### 单文档输入 → `AnnotatedDocument`

```python
result: lx.data.AnnotatedDocument = lx.extract("文本...", ...)
```

#### 多文档输入 → `list[AnnotatedDocument]`

```python
results: list[lx.data.AnnotatedDocument] = lx.extract([doc1, doc2], ...)
```

---

### 4.2 核心数据结构

#### 4.2.1 `AnnotatedDocument`（文档级输出）

| 字段 | 类型 | 说明 |
|------|------|------|
| `document_id` | `str` | 文档唯一 ID（自动生成或来自输入） |
| `text` | `str \| None` | 原始输入文本（完整文档） |
| `extractions` | `list[Extraction] \| None` | 抽取结果列表 |

#### 4.2.2 `Extraction`（实体/关系级输出）

| 字段 | 类型 | 说明 |
|------|------|------|
| `extraction_class` | `str` | 抽取类别（如 `patient`、`diagnosis`、`relationship`） |
| `extraction_text` | `str` | 抽取的原文片段 |
| `char_interval` | `CharInterval \| None` | 在原文中的字符位置 `[start_pos, end_pos)`；`None` 表示无法在原文中定位（可能来自 LLM 幻觉） |
| `alignment_status` | `AlignmentStatus \| None` | 原文对齐状态（见下表） |
| `extraction_index` | `int \| None` | 抽取结果序号 |
| `group_index` | `int \| None` | 分组序号 |
| `description` | `str \| None` | 描述信息 |
| `attributes` | `dict[str, str \| list[str]] \| None` | 结构化属性（如关系类型、实体属性） |

**`AlignmentStatus` 枚举值**：

| 值 | 含义 |
|----|------|
| `match_exact` | 与原文完全匹配 |
| `match_greater` | 匹配范围大于抽取文本 |
| `match_lesser` | 匹配范围小于抽取文本 |
| `match_fuzzy` | 模糊匹配（LCS 算法） |

**过滤未 grounding 的结果**：

```python
grounded = [e for e in result.extractions if e.char_interval is not None]
```

#### 4.2.3 `CharInterval`（字符位置）

| 字段 | 类型 | 说明 |
|------|------|------|
| `start_pos` | `int \| None` | 起始字符索引（含） |
| `end_pos` | `int \| None` | 结束字符索引（不含） |

---

### 4.3 JSONL 持久化格式

通过 `lx.io.save_annotated_documents()` 保存，每行一个 JSON 对象：

```python
lx.io.save_annotated_documents(
    annotated_documents=[result],
    output_dir="./output",
    output_name="extraction_results.jsonl",
    show_progress=True,
)
```

**JSONL 单行 Schema 示例**：

```json
{
  "document_id": "doc-001",
  "text": "患者张三，男，45岁，诊断为2型糖尿病。",
  "extractions": [
    {
      "extraction_class": "patient_name",
      "extraction_text": "张三",
      "char_interval": {
        "start_pos": 2,
        "end_pos": 4
      },
      "alignment_status": "match_exact",
      "extraction_index": 1,
      "group_index": 0,
      "description": null,
      "attributes": {
        "gender": "男",
        "age": "45"
      }
    },
    {
      "extraction_class": "diagnosis",
      "extraction_text": "2型糖尿病",
      "char_interval": {
        "start_pos": 13,
        "end_pos": 18
      },
      "alignment_status": "match_exact",
      "extraction_index": 2,
      "group_index": 0,
      "description": null,
      "attributes": null
    }
  ]
}
```

**JSONL 字段说明**：

| 字段 | 类型 | 始终存在 | 说明 |
|------|------|----------|------|
| `document_id` | `string` | ✅ | 文档 ID |
| `text` | `string` | ✅ | 原始文本 |
| `extractions` | `array` | ✅ | 抽取列表，可为空数组 |
| `extractions[].extraction_class` | `string` | ✅ | 类别名 |
| `extractions[].extraction_text` | `string` | ✅ | 抽取文本 |
| `extractions[].char_interval` | `object \| null` | ✅ | 字符位置 |
| `extractions[].alignment_status` | `string \| null` | ✅ | 对齐状态枚举字符串 |
| `extractions[].extraction_index` | `integer \| null` | ✅ | 序号 |
| `extractions[].group_index` | `integer \| null` | ✅ | 分组 |
| `extractions[].description` | `string \| null` | ✅ | 描述 |
| `extractions[].attributes` | `object \| null` | ✅ | 键值属性 |

> 注意：`token_interval` 为内部字段，序列化时**不包含**在 JSONL 输出中。

**JSONL 读取**：

```python
for doc in lx.io.load_annotated_documents_jsonl(pathlib.Path("extraction_results.jsonl")):
    process(doc)
```

---

### 4.4 LLM 原始输出格式（中间层）

LLM 返回的原始 JSON 遵循以下信封结构（由 `FormatHandler` 解析）：

```json
{
  "extractions": [
    {
      "patient_name": "张三",
      "patient_name_attributes": {
        "gender": "男",
        "age": "45"
      }
    },
    {
      "diagnosis": "2型糖尿病"
    }
  ]
}
```

**规则**：
- 顶层键固定为 `"extractions"`（常量 `EXTRACTIONS_KEY`）
- 每个数组元素是一个对象，键为 `extraction_class` 值
- 属性字段命名规则：`{extraction_class}_attributes`（常量 `ATTRIBUTE_SUFFIX = "_attributes"`）
- 支持 JSON 或 YAML 格式（`format_type` 参数控制，默认 JSON）
- 使用 `output_schema` 时，输出必须为无 fence 的纯 JSON

---

### 4.5 HTML 可视化输出

```python
html = lx.visualize("extraction_results.jsonl")
with open("visualization.html", "w", encoding="utf-8") as f:
    content = html.data if hasattr(html, "data") else html
    f.write(content)
```

| 属性 | 说明 |
|------|------|
| 输入 | JSONL 文件路径 |
| 输出 | 自包含 HTML 字符串 |
| 功能 | 原文高亮、实体浏览、交互式导航 |
| 用途 | 人工审核与质检，非机器消费格式 |

---

### 4.6 输出格式汇总

| 输出形态 | 类型 | 产生方式 | 适用场景 |
|----------|------|----------|----------|
| `AnnotatedDocument` | Python 对象 | `lx.extract()` 直接返回 | 程序内联处理 |
| `list[AnnotatedDocument]` | Python 对象列表 | 批量 `extract()` | 批量流水线 |
| JSONL 文件 | 文件（`.jsonl`） | `lx.io.save_annotated_documents()` | 持久化、下游消费 |
| HTML 文件 | 文件（`.html`） | `lx.visualize()` | 人工审核 |
| LLM 原始 JSON | 字符串（中间态） | LLM 响应，经 Resolver 解析 | 调试 |

---

### 4.7 下游集成建议（GraphRAG 场景）

将 LangExtract 输出接入 GraphRAG 流水线时，推荐映射关系：

```
Extraction.extraction_class  →  实体类型 / 关系类型
Extraction.extraction_text   →  节点名称 / 关系主体
Extraction.attributes        →  节点/边属性
Extraction.char_interval     →  溯源引用（Source Grounding）
document_id                  →  文档来源标识
```

**质量过滤建议**：

```python
def to_graph_triples(result: lx.data.AnnotatedDocument) -> list[dict]:
    triples = []
    for e in result.extractions or []:
        if e.char_interval is None:
            continue  # 跳过无法在原文定位的结果
        if e.extraction_class == "relationship" and e.attributes:
            triples.append({
                "source_doc": result.document_id,
                "type": e.attributes.get("type"),
                "source": e.attributes.get("source"),
                "target": e.attributes.get("target"),
                "text": e.extraction_text,
                "span": (e.char_interval.start_pos, e.char_interval.end_pos),
            })
        else:
            triples.append({
                "source_doc": result.document_id,
                "entity_type": e.extraction_class,
                "entity_text": e.extraction_text,
                "attributes": e.attributes,
                "span": (e.char_interval.start_pos, e.char_interval.end_pos),
            })
    return triples
```

---

## 5. 附录：Pipeline 参数速查

### 5.1 `extract()` 关键参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `text_or_documents` | `str \| Iterable[Document]` | — | 主输入 |
| `prompt_description` | `str \| None` | `None` | 任务指令 |
| `examples` | `Sequence[ExampleData] \| None` | `None` | Few-shot 示例 |
| `model_id` | `str` | `"gemini-3.5-flash"` | 模型 ID |
| `api_key` | `str \| None` | `None` | API 密钥 |
| `max_char_buffer` | `int` | `1000` | 分块最大字符数 |
| `extraction_passes` | `int` | `1` | 多轮抽取（提高召回） |
| `max_workers` | `int` | `10` | 并行 Worker 数 |
| `batch_length` | `int` | `10` | 每批处理块数 |
| `context_window_chars` | `int \| None` | `None` | 跨块上下文窗口 |
| `fetch_urls` | `bool` | `False` | 是否拉取 URL 文本 |
| `output_schema` | `JsonSchema \| None` | `None` | 自定义输出 Schema |
| `format_type` | `FormatType` | `JSON` | 输出格式（JSON/YAML） |
| `temperature` | `float \| None` | `None` | 采样温度 |
| `show_progress` | `bool` | `True` | 显示进度条 |

### 5.2 依赖版本

| 组件 | 版本要求 |
|------|----------|
| Python | `>= 3.10` |
| langextract | `1.6.0` |
| google-genai | `>= 1.39.0`（Gemini，默认依赖） |
| openai | `>= 1.50.0`（OpenAI，可选） |
| pandas | `>= 1.3.0`（CSV 读取） |
| requests | `>= 2.25.0`（URL 下载） |

### 5.3 外部服务依赖

| 服务 | 必需性 | 场景 |
|------|--------|------|
| LLM API（Gemini/OpenAI） | 云模型必需 | 抽取推理 |
| Ollama 本地服务 | 本地模型必需 | 离线抽取 |
| Google Cloud Storage | 可选 | Vertex AI Batch API |
| 关系型/向量/图数据库 | 不需要 | — |

---

## 参考链接

- [LangExtract GitHub 仓库](https://github.com/google/langextract)
- [Provider 系统文档](../../langextract/langextract/providers/README.md)
- [Few-shot 示例：关系抽取](../../langextract/skills/langextract-usage/examples/relationship_extraction.py)
- [长文档抽取示例](../../langextract/docs/examples/longer_text_example.md)
