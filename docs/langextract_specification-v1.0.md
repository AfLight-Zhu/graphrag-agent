# LangExtract 结构化抽取规范文档 v1.0

> **版本**：v1.0（基于本地 MVP 实测校验）  
> **库版本依据**：LangExtract v1.6.0（源码路径：`../../langextract/`）  
> **官方仓库**：[https://github.com/google/langextract](https://github.com/google/langextract)  
> **DeepSeek 接入参考**：[思考模式](https://api-docs.deepseek.com/zh-cn/guides/thinking_mode) / [工具调用](https://api-docs.deepseek.com/zh-cn/guides/tool_calls)  
> **文档用途**：作为 GraphRAG 系统集成 LangExtract 结构化抽取后端的接口规范参考  
> **实测环境**：Python 3.12.8，`deepseek-chat`，OpenAI Provider 兼容接入  
> **最后更新**：2026-07-09

---

## 目录

1. [Pipeline 概述与完整执行流程](#1-pipeline-概述与完整执行流程)
   - [1.2 环境隔离与 Pipeline 启动说明](#12-环境隔离与-pipeline-启动说明)
2. [本地实测脚本与目录结构](#2-本地实测脚本与目录结构)
3. [输入规范](#3-输入规范)
4. [文本模型接入规范](#4-文本模型接入规范)
5. [关键参数规范（详解）](#5-关键参数规范详解)
6. [输出数据格式规范](#6-输出数据格式规范)
7. [本地实测输出文件清单](#7-本地实测输出文件清单)
8. [MVP 测试规范](#8-mvp-测试规范)
9. [附录：参数与文件速查](#9-附录参数与文件速查)

---

## 1. Pipeline 概述与完整执行流程

LangExtract 的核心 Pipeline 是一条**基于 LLM 的结构化信息抽取链路**，不包含文档解析、向量索引、图数据库或检索问答能力。

在本项目中，LangExtract 承担 **结构化抽取层**，与 MinerU 的分工如下：

```
┌─────────────────────────────────────────────────────────────────┐
│                     GraphRAG 文档处理链路                          │
├─────────────────────────────────────────────────────────────────┤
│  原始文档（PDF / DOCX / 图片 / …）                                 │
│       ↓                                                          │
│  MinerU 云端解析 → full.md / content_list*.json                   │
│       ↓                                                          │
│  LangExtract 结构化抽取（本文档规范）                               │
│       ↓  AnnotatedDocument / JSONL                               │
│  GraphRAG 检索 & 问答                                              │
└─────────────────────────────────────────────────────────────────┘
```

**入口 API**：`langextract.extract()`（别名 `lx.extract()`）

### 1.1 完整 Pipeline 执行思路（本地 MVP 实测）

本项目已实现可运行的端到端抽取 Pipeline（DeepSeek + OpenAI Provider），执行链路如下：

```mermaid
sequenceDiagram
    participant User as test_deepseek_mvp.py
    participant Env as .env
    participant Model as OpenAILanguageModel
    participant LX as lx.extract()
    participant API as DeepSeek API
    participant IO as lx.io.save_annotated_documents

    User->>Env: load_dotenv() 读取 OPENAI_API_KEY / OPENAI_BASE_URL
    User->>User: 构造模拟文本 test_text
    User->>User: 定义 prompt_description + examples
    User->>Model: OpenAILanguageModel(deepseek-chat, base_url)
    User->>LX: extract(text, prompt, examples, model, fence_output=True)
    LX->>LX: Prompt 构建 + 文本分块
    LX->>API: Chat Completions（OpenAI 兼容）
    API-->>LX: JSON 抽取结果
    LX->>LX: Resolver 解析 + WordAligner 对齐
    LX-->>User: AnnotatedDocument
    User->>IO: save_annotated_documents → output/deepseek_mvp_results.jsonl
    User-->>User: 控制台输出分类统计
```

**逐步说明**（步骤 0 为环境切换，步骤 1 起为 Pipeline 逻辑）：

| 步骤 | 动作 | 模块 / 接口 | 说明 |
|------|------|-------------|------|
| 0 | 激活虚拟环境 | `langextract_src/.venv` | **必做**：`Activate.ps1` / `activate.bat` / `source .venv/bin/activate` |
| 1 | 加载配置 | `test_deepseek_mvp.py` + `.env` | 读取 `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`DEEPSEEK_MODEL` |
| 2 | 校验 API Key | `test_deepseek_mvp.py` | 未配置则终止，提示编辑 `langextract_src/.env` |
| 3 | 构造输入文本 | 脚本内 `test_text` | UTF-8 纯文本字符串（实测 132 字符） |
| 4 | 定义抽取任务 | `prompt_description` + `examples` | Few-shot 引导输出结构与类别 |
| 5 | 实例化 Provider | `OpenAILanguageModel` | DeepSeek 经 OpenAI 兼容端点接入，**不可**依赖 `model_id` 自动路由 |
| 6 | 调用抽取 | `lx.extract()` | 传入 `model` 实例、`fence_output=True`、`use_schema_constraints=False` |
| 7 | LLM 推理 | `POST https://api.deepseek.com/chat/completions` | 模型 `deepseek-chat`，temperature=0.0 |
| 8 | 解析与对齐 | Resolver + WordAligner | 将 LLM JSON 转为 `Extraction` 列表 |
| 9 | 持久化 | `lx.io.save_annotated_documents()` | 写入 `output/deepseek_mvp_results.jsonl` |
| 10 | 结果展示 | 控制台 | 按 `extraction_class` 分组打印实体与属性 |

**LangExtract 内部处理链路**（与官方架构一致）：

```
输入（纯文本 str）
    ↓
Prompt 构建（prompt_description + examples）
    ↓
文本分块（chunking，受 max_char_buffer 控制；短文本通常单块）
    ↓
LLM 推理（Provider.infer → Chat Completions）
    ↓
输出解析 & 原文对齐（Resolver + WordAligner）
    ↓
输出 AnnotatedDocument → 可选 JSONL / HTML 可视化
```

### 1.2 环境隔离与 Pipeline 启动说明

MinerU 与 LangExtract 分属不同组件，依赖版本可能冲突。**在启动 Pipeline 或执行任何 LangExtract 脚本之前，必须先进入 `langextract_src/` 下的独立虚拟环境**，再运行测试脚本。

#### 1.2.1 首次环境准备（仅需一次）

```powershell
# 进入 LangExtract 隔离环境目录（虚拟环境由 uv 管理）
cd langextract_src

# 若 .venv 尚不存在，创建并安装依赖
uv venv --python 3.12
uv pip install -e "E:\20260409project\GraphRAG-Agent1\langextract[all,test]"
```

> Linux / macOS 将路径改为相对路径，例如：`uv pip install -e "../../langextract[all,test]"`。

#### 1.2.2 每次运行前的虚拟环境切换（必做）

| 平台 | 激活命令 |
|------|----------|
| Windows PowerShell | `cd langextract_src` → `.\.venv\Scripts\Activate.ps1` |
| Windows CMD | `cd langextract_src` → `.venv\Scripts\activate.bat` |
| Linux / macOS | `cd langextract_src` → `source .venv/bin/activate` |

激活后提示符应出现 `(.venv)`。确认 Python 来自本环境：

```bash
python -c "import sys; print(sys.prefix)"
# 期望输出路径包含 langextract_src\.venv
```

再配置 API Key 并运行 MVP：

```powershell
copy .env.example .env    # 首次：填写 OPENAI_API_KEY 等
python test_deepseek_mvp.py
```

#### 1.2.3 注意事项

| 事项 | 说明 |
|------|------|
| 环境隔离 | **禁止**在未激活 `langextract_src/.venv` 时使用系统 Python 运行 LangExtract 脚本 |
| 依赖安装 | 仅在本虚拟环境中安装 LangExtract 依赖，勿向 MinerU 环境安装 |
| 配置路径 | `.env` 位于 `langextract_src/.env`，与虚拟环境目录同级；API Key 勿提交 Git |
| 退出环境 | 完成后执行 `deactivate`，避免后续误用 LangExtract 环境运行其他组件 |
| Claude Code | `langextract_src/CLAUDE.md` 中记录了上述约束，供 AI 辅助开发时自动遵循 |

---

## 2. 本地实测脚本与目录结构

### 2.1 测试脚本存放路径

所有 LangExtract MVP 测试脚本与隔离环境位于项目根目录下的 **`langextract_src/`**：

```
GraphRAG-Agent/
├── docs/
│   ├── langextract-pipeline-specification.md   # 初版规范（接口参考）
│   └── langextract_specification-v1.0.md       # 本文档（本地实测校验版）
└── langextract_src/                            # LangExtract 独立虚拟环境与 MVP 脚本
    ├── CLAUDE.md                               # Claude Code 环境约束说明
    ├── .venv/                                  # 子虚拟环境（uv 管理，勿提交 Git）
    ├── .env.example                            # 环境变量模板（可提交）
    ├── .env                                    # 实际 API Key（勿提交 Git）
    ├── .gitignore
    ├── verify_env.py                           # 环境依赖与外部服务连通性验证
    ├── test_deepseek_mvp.py                    # MVP 入口：模拟文本 → DeepSeek → JSONL
    └── output/                                 # 抽取结果输出目录
        └── deepseek_mvp_results.jsonl          # MVP 实测输出（1 个文件）
```

LangExtract 源码（可编辑安装源）位于项目上级目录：

```
GraphRAG-Agent1/
└── langextract/                                # LangExtract v1.6.0 源码
    ├── langextract/
    ├── pyproject.toml
    └── tests/
```

### 2.2 运行方式

> **前置要求**：必须先激活 `langextract_src/.venv` 独立虚拟环境（详见 [§1.2](#12-环境隔离与-pipeline-启动说明)）。

```powershell
# 1. 激活 LangExtract 隔离虚拟环境
cd langextract_src
.\.venv\Scripts\Activate.ps1

# 2. 验证环境（可选）
python verify_env.py

# 3. 运行 DeepSeek MVP 测试
python test_deepseek_mvp.py

# 4. 运行单元测试（无需 API Key）
python -m pytest ..\..\langextract\tests -m "not live_api and not vertex_ai and not requires_pip" -q
```

---

## 3. 输入规范

### 3.1 主输入：`text_or_documents`

| 输入类型 | Python 类型 | 返回值类型 | MVP 实测 |
|----------|-------------|------------|----------|
| 单条文本 | `str` | `AnnotatedDocument` | ✅ 使用 `test_text`（132 字符） |
| 批量文档 | `Iterable[Document]` | `list[AnnotatedDocument]` | 未在本次 MVP 验证 |
| URL 文本 | `str`（http/https） | `AnnotatedDocument` | 未在本次 MVP 验证 |

**约束**：
- 必须是已解码的 UTF-8 字符串
- 不支持二进制内容（PDF 字节流、图片等）
- PDF/DOCX 等需经 MinerU 等外部组件预处理为纯文本

### 3.2 任务配置输入（Prompt 侧）

#### 3.2.1 `prompt_description`（任务指令）

MVP 实测定义了 4 类抽取目标：`person`、`organization`、`location`、`skill`，并明确要求使用原文精确片段。

#### 3.2.2 `examples`（Few-shot 示例）

MVP 实测提供 **1 条** `ExampleData`，包含 3 个 `Extraction` 示例（person / location / skill）。

| 属性 | MVP 实测值 |
|------|-----------|
| 示例数量 | 1 |
| `extraction_class` 示例 | `person`、`location`、`skill` |
| `attributes` | 如 `{"role": "数据科学家"}`、`{"type": "工作地点"}` |

> 实测启动时出现 Prompt alignment 警告（示例文本编码相关），不影响抽取成功；生产环境应确保 `extraction_text` 为 `text` 中的 verbatim 片段。

### 3.3 支持的输入类型汇总

| 类别 | 格式/类型 | 直接支持 | MVP 实测 |
|------|-----------|----------|----------|
| 纯文本 | `str` | ✅ | ✅ |
| 文档对象 | `Document` | ✅ | — |
| CSV 文件 | `.csv` | ⚠️ 经 `io.Dataset` | — |
| PDF / DOCX | 二进制 | ❌ 需 MinerU 预处理 | — |

---

## 4. 文本模型接入规范

### 4.1 MVP 实测方案：DeepSeek via OpenAI Provider

DeepSeek 提供 [OpenAI 兼容 API](https://api-docs.deepseek.com/zh-cn/)，本项目通过 `OpenAILanguageModel` 接入。

| 配置项 | MVP 实测值 | 说明 |
|--------|-----------|------|
| Provider 类 | `langextract.providers.openai.OpenAILanguageModel` | 必须显式实例化 |
| `model_id` | `deepseek-chat` | 环境变量 `DEEPSEEK_MODEL` 可覆盖 |
| `base_url` | `https://api.deepseek.com` | 环境变量 `OPENAI_BASE_URL` |
| `api_key` | `OPENAI_API_KEY` | 存放于 `langextract_src/.env` |
| `temperature` | `0.0` | 确定性抽取 |
| `max_workers` | `1` | MVP 单文档串行 |

> **为何不能仅用 `model_id="deepseek-chat"` 自动路由？**  
> LangExtract Router 按 `model_id` 正则匹配 Provider：`deepseek-chat` 不匹配 `^gpt-` 等 OpenAI 模式，因此 MVP **必须**通过方式三（预实例化 `OpenAILanguageModel`）接入。

> **思考模式说明**：DeepSeek 思考模式（`deepseek-v4-pro` + `extra_body.thinking`）面向 `reasoning_content` 与工具调用场景；LangExtract 结构化抽取 MVP 使用 **`deepseek-chat`** 标准对话模型，配合 `fence_output=True` 获取 fenced JSON。

### 4.2 环境变量（MVP 实测）

| 环境变量 | 必填（DeepSeek MVP） | MVP 实测值 | 说明 |
|----------|---------------------|-----------|------|
| `OPENAI_API_KEY` | ✅ | 已配置于 `.env` | DeepSeek API Key |
| `OPENAI_BASE_URL` | 推荐 | `https://api.deepseek.com` | OpenAI 兼容端点 |
| `DEEPSEEK_MODEL` | 可选 | `deepseek-chat` | 模型名称 |
| `GEMINI_API_KEY` | — | — | Gemini 路线时使用 |
| `OLLAMA_BASE_URL` | — | — | 本地 Ollama 路线时使用 |

`.env` 模板见 `langextract_src/.env.example`。

### 4.3 其他 Provider（参考，非 MVP 实测）

| Provider | 路由规则 | 默认模型 |
|----------|----------|----------|
| Gemini | `^gemini` | `gemini-3.5-flash` |
| OpenAI | `^gpt-4`、`^gpt-5` 等 | `gpt-4o-mini` |
| Ollama | `^qwen`、`^llama` 等 | 取决于本地安装 |

---

## 5. 关键参数规范（详解）

本节参数均来自 **`test_deepseek_mvp.py` 实测调用**，为 DeepSeek + OpenAI Provider 集成的权威参考。

### 5.1 `lx.extract()` 参数

| 参数 | 类型 | MVP 实测值 | 含义 | 使用要求 |
|------|------|-----------|------|----------|
| `text_or_documents` | `str` | `test_text`（132 字符） | 待抽取的纯文本输入 | 必填；UTF-8 字符串 |
| `prompt_description` | `str` | 192 字符任务指令 | 描述抽取目标、类别、输出规则 | 强烈推荐填写 |
| `examples` | `list[ExampleData]` | 1 条 few-shot | 引导 LLM 输出结构与风格 | 无 `output_schema` 时**必须**提供 |
| `model` | `OpenAILanguageModel` | 预实例化对象 | 指定 LLM Provider 实例 | DeepSeek 接入时**必填**（优先级最高） |
| `fence_output` | `bool` | `True` | 要求 LLM 输出带 markdown fence 的 JSON | OpenAI 兼容端点**必须**设为 `True` |
| `use_schema_constraints` | `bool` | `False` | 是否启用 Structured Output Schema | DeepSeek 兼容模式**必须**设为 `False` |
| `model_id` | — | 未使用 | 简化接入时的模型 ID | DeepSeek 场景由 `model` 参数替代 |
| `api_key` | — | 未使用 | 简化接入时的密钥 | 已在 `OpenAILanguageModel` 中传入 |
| `max_char_buffer` | `int` | 默认 `1000` | 单块最大字符数 | 短文本无需调整 |
| `extraction_passes` | `int` | 默认 `1` | 多轮抽取提高召回 | MVP 保持默认 |
| `show_progress` | `bool` | 默认 `True` | 终端进度条 | 实测显示 LangExtract 进度 |

**MVP 核心调用代码**：

```python
openai_model = OpenAILanguageModel(
    model_id="deepseek-chat",
    api_key=api_key,
    base_url="https://api.deepseek.com",
    temperature=0.0,
    max_workers=1,
)

result = lx.extract(
    text_or_documents=test_text,
    prompt_description=prompt_description,
    examples=examples,
    model=openai_model,
    fence_output=True,
    use_schema_constraints=False,
)
```

### 5.2 `OpenAILanguageModel` 构造参数

| 参数 | 类型 | MVP 实测值 | 含义 | 使用要求 |
|------|------|-----------|------|----------|
| `model_id` | `str` | `deepseek-chat` | 发给 API 的模型名 | 必填 |
| `api_key` | `str` | 来自 `OPENAI_API_KEY` | API 认证密钥 | 必填 |
| `base_url` | `str` | `https://api.deepseek.com` | OpenAI 兼容端点根 URL | DeepSeek 必填 |
| `temperature` | `float` | `0.0` | 采样温度 | 抽取任务建议 `0.0` |
| `max_workers` | `int` | `1` | 并行 API 调用数 | MVP 单文档用 `1` |

### 5.3 `lx.io.save_annotated_documents()` 参数

| 参数 | 类型 | MVP 实测值 | 含义 | 使用要求 |
|------|------|-----------|------|----------|
| `annotated_documents` | `list[AnnotatedDocument]` | `[result]` | 待保存的抽取结果 | 必填 |
| `output_dir` | `str` | `"output"` | 输出目录（相对脚本目录） | 目录不存在时自动创建 |
| `output_name` | `str` | `"deepseek_mvp_results.jsonl"` | 输出文件名 | 扩展名 `.jsonl` |
| `show_progress` | `bool` | `False` | 保存进度条 | MVP 关闭 |

### 5.4 参数组合约束（DeepSeek 集成必读）

| 组合 | 是否允许 | 说明 |
|------|----------|------|
| `fence_output=True` + `use_schema_constraints=False` | ✅ MVP 实测 | OpenAI 兼容端点推荐组合 |
| `fence_output=True` + `use_schema_constraints=True` | ❌ | Schema 约束与 fence 冲突 |
| `model=OpenAILanguageModel(...)` + `model_id="deepseek-chat"` | ⚠️ 冗余 | 仅需 `model` 参数 |
| `model_id` 自动路由 + `deepseek-chat` | ❌ | Router 无法匹配，会报错 |

---

## 6. 输出数据格式规范

> **以下 Schema 以本地实测文件 `langextract_src/output/deepseek_mvp_results.jsonl` 为唯一标准。**

### 6.1 Pipeline 直接返回值

MVP 实测返回单个 `AnnotatedDocument` 对象：

| 字段 | MVP 实测值 | 说明 |
|------|-----------|------|
| `document_id` | `doc_5be71d1a` | 自动生成（`doc_{8位hex}`） |
| `text` | 132 字符原始输入（含首尾空白） | 完整保留输入文本 |
| `extractions` | 9 条记录 | 抽取实体列表 |

### 6.2 抽取结果统计（MVP 实测）

| 指标 | 实测值 |
|------|--------|
| 实体总数 | **9** |
| 类别数 | **4**（`person`、`location`、`organization`、`skill`） |
| 推理耗时 | 约 **3 秒** |
| `char_interval` 非空数 | **0**（全部为 `null`） |
| `alignment_status` 非空数 | **0**（全部为 `null`） |

**按类别分布**：

| `extraction_class` | 数量 | 示例 `extraction_text` |
|--------------------|------|------------------------|
| `person` | 2 | 张伟、李娜 |
| `location` | 1 | 北京 |
| `organization` | 1 | 一家科技公司 |
| `skill` | 5 | 人工智能、机器学习、前端开发、大语言模型、智能问答系统 |

### 6.3 JSONL 文件格式（实测样例）

文件：`output/deepseek_mvp_results.jsonl`  
大小：**2389 字节**  
行数：**1 行**（单文档单条 JSON）

```json
{
  "extractions": [
    {
      "extraction_class": "person",
      "extraction_text": "张伟",
      "char_interval": null,
      "alignment_status": null,
      "extraction_index": 1,
      "group_index": 0,
      "description": null,
      "attributes": {"role": "资深的软件工程师"}
    },
    {
      "extraction_class": "location",
      "extraction_text": "北京",
      "char_interval": null,
      "alignment_status": null,
      "extraction_index": 2,
      "group_index": 1,
      "description": null,
      "attributes": {"type": "工作地点"}
    },
    {
      "extraction_class": "organization",
      "extraction_text": "一家科技公司",
      "char_interval": null,
      "alignment_status": null,
      "extraction_index": 3,
      "group_index": 2,
      "description": null,
      "attributes": {"type": "雇主"}
    },
    {
      "extraction_class": "skill",
      "extraction_text": "人工智能",
      "char_interval": null,
      "alignment_status": null,
      "extraction_index": 4,
      "group_index": 3,
      "description": null,
      "attributes": {"category": "技术领域"}
    }
  ],
  "text": "\n    张伟是一位资深的软件工程师，他在北京的一家科技公司工作。\n    ...",
  "document_id": "doc_5be71d1a"
}
```

> 完整文件含 9 条 `extractions`，此处截取前 4 条示意结构。

### 6.4 JSONL 字段说明（以实测为准）

| 字段 | 类型 | 实测是否出现 | 说明 |
|------|------|-------------|------|
| `document_id` | `string` | ✅ | 文档唯一 ID |
| `text` | `string` | ✅ | 原始输入文本（保留换行与缩进） |
| `extractions` | `array` | ✅ | 抽取列表，实测长度 9 |
| `extractions[].extraction_class` | `string` | ✅ | 类别：`person` / `location` / `organization` / `skill` |
| `extractions[].extraction_text` | `string` | ✅ | 抽取的原文片段 |
| `extractions[].char_interval` | `object \| null` | ✅ 均为 `null` | 字符位置；`null` 表示未对齐到原文 |
| `extractions[].alignment_status` | `string \| null` | ✅ 均为 `null` | 对齐状态枚举 |
| `extractions[].extraction_index` | `integer` | ✅ | 从 1 递增 |
| `extractions[].group_index` | `integer` | ✅ | 从 0 递增 |
| `extractions[].description` | `null` | ✅ 均为 `null` | 描述信息 |
| `extractions[].attributes` | `object` | ✅ | 键值属性，如 `{"role": "同事"}` |

### 6.5 输出形态汇总

| 输出形态 | MVP 实测 | 产生方式 |
|----------|----------|----------|
| `AnnotatedDocument` | ✅ | `lx.extract()` 返回值 |
| JSONL 文件 | ✅ 1 个 | `lx.io.save_annotated_documents()` |
| HTML 可视化 | ❌ 未生成 | `lx.visualize()` 可选 |
| 控制台分类报告 | ✅ | `test_deepseek_mvp.py` 打印 |

### 6.6 下游集成建议（GraphRAG 场景）

```
extraction_class  →  实体类型 / 关系类型
extraction_text   →  节点名称
attributes        →  节点属性
document_id       →  文档来源标识
char_interval     →  溯源引用（实测为 null 时需降级处理）
```

**质量过滤**（实测场景）：

```python
# 实测 char_interval 均为 null，可按 extraction_text 做子串校验
grounded = [
    e for e in result.extractions
    if e.extraction_text and e.extraction_text in (result.text or "")
]
```

---

## 7. 本地实测输出文件清单

### 7.1 MVP 运行产出（`output/` 目录）

| # | 文件路径 | 类型 | 大小 | 说明 |
|---|----------|------|------|------|
| 1 | `langextract_src/output/deepseek_mvp_results.jsonl` | JSONL | 2389 B | 结构化抽取结果（唯一输出文件） |

**合计**：**1 个文件**，类型为 **JSONL**。

### 7.2 `langextract_src/` 工程文件（不含 `.venv`）

| # | 文件 | 类型 | 说明 |
|---|------|------|------|
| 1 | `CLAUDE.md` | 文档 | Claude Code 环境约束 |
| 2 | `.env.example` | 配置模板 | 环境变量示例（可提交） |
| 3 | `.env` | 配置 | 实际 API Key（勿提交） |
| 4 | `.gitignore` | 配置 | 忽略 `.venv`、`.env` |
| 5 | `verify_env.py` | 脚本 | 环境验证 |
| 6 | `test_deepseek_mvp.py` | 脚本 | **MVP 主入口** |
| 7 | `output/deepseek_mvp_results.jsonl` | 数据 | MVP 抽取结果 |

**合计**：**7 个文件**（含 1 个输出数据文件；`.venv/` 目录不计入）。

---

## 8. MVP 测试规范

### 8.1 MVP 目标

验证 LangExtract 在 GraphRAG-Agent 项目中的最小可用链路：

```
激活虚拟环境 → 加载 .env → 构造文本 → DeepSeek 推理 → JSONL 输出
```

### 8.2 前置条件

| 条件 | 必填 | 说明 |
|------|------|------|
| `langextract_src/.venv` 已创建 | ✅ | `uv venv` + `uv pip install -e ...` |
| `langextract_src/.env` 已配置 | ✅ | 含 `OPENAI_API_KEY`、`OPENAI_BASE_URL` |
| DeepSeek API 可访问 | ✅ | 网络连通 `https://api.deepseek.com` |
| 虚拟环境已激活 | ✅ | 提示符显示 `(.venv)` |

### 8.3 执行命令

```powershell
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\langextract_src
.\.venv\Scripts\Activate.ps1
python test_deepseek_mvp.py
```

### 8.4 通过标准（实测基准）

| 检查项 | 通过条件 | 实测结果 |
|--------|----------|----------|
| API Key 加载 | 控制台 `[PASS] API Key` | ✅ |
| 模型调用 | 控制台 `[PASS] 模型调用成功` | ✅ |
| 实体抽取 | `len(extractions) > 0` | ✅ 9 个 |
| 文件输出 | `output/deepseek_mvp_results.jsonl` 存在 | ✅ 2389 B |
| 退出码 | `0` | ✅ |
| 总结 | `[SUCCESS] MVP 测试完成` | ✅ |

### 8.5 已知现象

| 现象 | 影响 | 处理建议 |
|------|------|----------|
| Prompt alignment 警告 | 不影响抽取 | 确保 few-shot 示例 `extraction_text` 为 verbatim |
| `char_interval` 全为 `null` | 无法做字符级溯源 | 下游用子串匹配或启用 Gemini Structured Output |
| `deepseek-chat` 无自动路由 | 必须显式 `OpenAILanguageModel` | 见 §5.4 |

---

## 9. 附录：参数与文件速查

### 9.1 依赖版本（实测环境）

| 组件 | 版本 |
|------|------|
| Python | 3.12.8 |
| langextract | 1.6.0 |
| openai | 2.44.0 |
| google-genai | 2.10.0 |
| python-dotenv | 1.2.2 |
| pytest | 9.1.1 |

### 9.2 外部服务依赖

| 服务 | MVP 必需 | 说明 |
|------|----------|------|
| DeepSeek API | ✅ | `https://api.deepseek.com` |
| Gemini API | — | 备选 Provider |
| Ollama 本地服务 | — | 离线备选 |
| MinerU | — | 上游文档解析，经 [BridgePipeline v1.0](./bridge-pipeline-specification-v1.0.md) 对接 |

### 9.3 参考链接

- [BridgePipeline v1.0](./bridge-pipeline-specification-v1.0.md)

- [LangExtract GitHub](https://github.com/google/langextract)
- [DeepSeek API 文档](https://api-docs.deepseek.com/zh-cn/)
- [DeepSeek 思考模式](https://api-docs.deepseek.com/zh-cn/guides/thinking_mode)
- [DeepSeek 工具调用](https://api-docs.deepseek.com/zh-cn/guides/tool_calls)
- [初版 Pipeline 规范](./langextract-pipeline-specification.md)
- [Claude Code 环境说明](../langextract_src/CLAUDE.md)
