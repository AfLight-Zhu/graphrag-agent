# MinerU 文档解析规范文档 v1.0

> **版本**：v1.0（基于本地 MVP 实测校验）  
> **API 依据**：MinerU 云端精准解析 API v4 / Agent 轻量解析 API v1  
> **官方文档**：[https://mineru.net/apiManage/docs](https://mineru.net/apiManage/docs)  
> **输出格式参考**：[https://opendatalab.github.io/MinerU/zh/reference/output_files/](https://opendatalab.github.io/MinerU/zh/reference/output_files/)  
> **文档用途**：作为 GraphRAG 系统集成 MinerU 云端文档解析后端的接口规范参考  
> **实测环境**：MinerU `3.4.0`，`model_version=vlm`，`language=ch`  
> **最后更新**：2026-07-09

---

## 目录

1. [Pipeline 概述与完整执行流程](#1-pipeline-概述与完整执行流程)
   - [1.2 环境隔离与 Pipeline 启动说明](#12-环境隔离与-pipeline-启动说明)
2. [本地实测脚本与目录结构](#2-本地实测脚本与目录结构)
3. [输入规范](#3-输入规范)
4. [云端 API 接入规范](#4-云端-api-接入规范)
5. [关键参数规范（详解）](#5-关键参数规范详解)
6. [输出数据格式规范](#6-输出数据格式规范)
7. [本地实测输出文件清单与官方差异](#7-本地实测输出文件清单与官方差异)
8. [布局信息与精准定位](#8-布局信息与精准定位)
9. [MVP 测试规范](#9-mvp-测试规范)
10. [附录：参数与文件速查](#10-附录参数与文件速查)

---

## 1. Pipeline 概述与完整执行流程

MinerU 是一款面向 Agent 与 RAG 的智能文档解析引擎，可将 PDF、Office 文档、图片、HTML 等原始文件转化为机器可读格式（Markdown、结构化 JSON 等）。

在本项目中，MinerU 承担 **文档解析前置层**，与 LangExtract 的分工如下：

```
┌─────────────────────────────────────────────────────────────────┐
│                     GraphRAG 文档处理链路                          │
├─────────────────────────────────────────────────────────────────┤
│  原始文档（PDF / DOCX / 图片 / …）                                 │
│       ↓                                                          │
│  MinerU 云端解析（本文档规范）                                      │
│       ↓  full.md / content_list*.json / layout.json / model.json│
│  文本切块 & 向量化 / LangExtract 结构化抽取                         │
│       ↓                                                          │
│  GraphRAG 检索 & 问答                                              │
└─────────────────────────────────────────────────────────────────┘
```

**本项目采用方案**：MinerU **云端精准解析 API**（`/api/v4/*`），使用 `vlm` 模型获取完整结构化输出。

### 1.1 完整 Pipeline 执行思路（本地 MVP 实测）

本项目已实现可运行的端到端 Pipeline，执行链路如下：

```mermaid
sequenceDiagram
    participant User as run_mvp.py
    participant Pipe as pipeline.py
    participant Client as mineru_client.py
    participant API as MinerU API v4
    participant Verify as verify_output.py

    User->>Pipe: run_pipeline(input_pdf, output_dir)
    Pipe->>Client: submit_local_file(pdf)
    Client->>API: POST /api/v4/file-urls/batch
    API-->>Client: batch_id + file_urls[]
    Client->>API: PUT file_urls[0] (二进制上传)
    Note over API: 上传完成后自动提交解析，无需额外提交接口
    loop 轮询直至 done/failed
        Client->>API: GET /api/v4/extract-results/batch/{batch_id}
        API-->>Client: extract_result[].state / extract_progress
    end
    API-->>Client: full_zip_url
    Client->>Pipe: 下载 Zip
    Pipe->>Pipe: 解压至 output/{pdf_stem}/
    Pipe->>Verify: verify_extracted_output(extract_dir)
    Verify-->>User: 必检项 PASS/FAIL 报告
```

### 1.2 环境隔离与 Pipeline 启动说明

MinerU 与 LangExtract 分属不同组件，依赖版本可能冲突。**在启动 Pipeline 或执行任何 MinerU 脚本之前，必须先进入 `mineru_mvp/` 下的独立虚拟环境**，再运行 `mineru-mvp/` 中的脚本。

#### 1.2.1 首次环境准备（仅需一次）

项目根目录下执行：

```powershell
# 进入 MinerU 隔离环境目录（虚拟环境由 uv 管理）
cd mineru_mvp

# 若 .venv 尚不存在，创建并安装依赖
uv venv
uv pip install -r ..\mineru-mvp\requirements.txt
```

> Linux / macOS 将路径分隔符改为 `/`，例如：`uv pip install -r ../mineru-mvp/requirements.txt`。

#### 1.2.2 每次运行前的虚拟环境切换（必做）

| 平台 | 激活命令 |
|------|----------|
| Windows PowerShell | `cd mineru_mvp` → `.\.venv\Scripts\Activate.ps1` |
| Windows CMD | `cd mineru_mvp` → `.venv\Scripts\activate.bat` |
| Linux / macOS | `cd mineru_mvp` → `source .venv/bin/activate` |

激活后提示符应出现 `(.venv)`。确认 Python 来自本环境：

```bash
python -c "import sys; print(sys.prefix)"
# 期望输出路径包含 mineru_mvp\.venv
```

再进入脚本目录并配置 Token：

```bash
cd ../mineru-mvp
cp .env.example .env    # 首次：填写 MINERU_API_TOKEN
python run_mvp.py
```

#### 1.2.3 注意事项

| 事项 | 说明 |
|------|------|
| 环境隔离 | **禁止**在未激活 `mineru_mvp/.venv` 时使用系统 Python 或项目根目录虚拟环境运行 MinerU 脚本 |
| 依赖安装 | 仅在本虚拟环境中执行 `uv pip install -r ../mineru-mvp/requirements.txt`，勿向 LangExtract 环境安装 MinerU 依赖 |
| 配置路径 | `.env` 仍位于 `mineru-mvp/.env`，与虚拟环境目录分离；Token 勿提交 Git |
| 退出环境 | 完成后执行 `deactivate`，避免后续误用 MinerU 环境运行其他组件 |
| Claude Code | `mineru_mvp/CLAUDE.md` 中记录了上述约束，供 AI 辅助开发时自动遵循 |

**逐步说明**（步骤 0 为环境切换，步骤 1 起为 Pipeline 逻辑）：

| 步骤 | 动作 | 接口 / 模块 | 说明 |
|------|------|-------------|------|
| 0 | 激活虚拟环境 | `mineru_mvp/.venv` | **必做**：`Activate.ps1` / `activate.bat` / `source .venv/bin/activate` |
| 1 | 加载配置 | `config.py` | 从 `mineru-mvp/.env` 读取 `MINERU_API_TOKEN` 等 |
| 2 | 校验输入 | `pipeline.py` | 确认本地 PDF 存在且后缀为 `.pdf` |
| 3 | 申请上传链接 | `POST /api/v4/file-urls/batch` | 传 `files[].name`、`model_version`、`language` 等 |
| 4 | 上传文件 | `PUT {file_urls[0]}` | **不设置** `Content-Type`；上传链接 24h 有效 |
| 5 | 自动提交解析 | （云端自动） | 无需再调提交接口 |
| 6 | 轮询结果 | `GET /api/v4/extract-results/batch/{batch_id}` | 默认间隔 3s，超时 300s |
| 7 | 下载 Zip | `full_zip_url` | 保存为 `output/{stem}_result.zip` |
| 8 | 解压 | `pipeline.py` | 解压到 `output/{stem}/` |
| 9 | 校验输出 | `verify_output.py` | 检查 `full.md`、JSON 结构、layout 元数据 |

**任务状态流转**：

```
waiting-file → pending → converting（Office）→ running → done
                                              ↘ failed
```

**URL 单文件模式**（本项目 MVP 未使用，但官方支持）：

```
POST /api/v4/extract/task  →  task_id
GET  /api/v4/extract/task/{task_id}  →  full_zip_url
```

---

## 2. 本地实测脚本与目录结构

### 2.1 测试脚本存放路径

所有 MinerU MVP 测试脚本位于项目根目录下的 **`mineru-mvp/`**：

```
GraphRAG-Agent/
├── mineru_mvp/                 # MinerU 独立虚拟环境（uv 管理，.venv/）
│   ├── CLAUDE.md               # Claude Code 环境约束说明
│   └── .venv/                  # 子虚拟环境（勿提交 Git）
└── mineru-mvp/
    ├── run_mvp.py              # CLI 入口：本地 PDF → 云端解析 → 校验
    ├── pipeline.py             # 核心 Pipeline：上传、轮询、下载、解压
    ├── mineru_client.py        # MinerU API v4 客户端封装
    ├── config.py               # 环境变量加载与校验
    ├── verify_output.py        # 解压结果必检项校验
    ├── create_sample_pdf.py    # 生成简单测试 PDF（1 页）
    ├── create_complex_pdf.py   # 生成复杂测试 PDF（2 页，多表格）
    ├── requirements.txt        # Python 依赖
    ├── .env.example            # 环境变量模板（可提交）
    ├── .env                    # 实际 Token（勿提交 Git）
    ├── samples/                # 输入 PDF 存放目录
    │   ├── sample.pdf          # 简单样例（默认输入）
    │   └── complex_sample.pdf  # 复杂样例
    └── output/                 # 解析结果输出目录
        ├── sample/             # sample.pdf 解压结果
        ├── complex_sample/     # complex_sample.pdf 解压结果
        └── *_result.zip        # 原始 Zip 包
```

### 2.2 运行方式

> **前置要求**：必须先激活 `mineru_mvp/.venv` 独立虚拟环境（详见 [§1.2 环境隔离与 Pipeline 启动说明](#12-环境隔离与-pipeline-启动说明)）。

```bash
# 1. 激活 MinerU 隔离虚拟环境（Windows PowerShell 示例）
cd mineru_mvp
.\.venv\Scripts\Activate.ps1

# 2. 进入脚本目录并配置环境变量
cd ../mineru-mvp
cp .env.example .env          # 填写 MINERU_API_TOKEN

# 3. 运行 Pipeline（须在已激活的 mineru_mvp/.venv 中执行）
# 默认：解析 samples/sample.pdf → output/sample/
python run_mvp.py

# 指定输入/输出
python run_mvp.py --input samples/complex_sample.pdf --output output/complex_sample

# 若 sample.pdf 不存在则自动生成
python run_mvp.py --ensure-sample

# 指定业务追踪 ID
python run_mvp.py --data-id graphrag-mvp-test

# 4. 完成后退出虚拟环境
deactivate
```

### 2.3 各脚本职责

| 文件 | 职责 |
|------|------|
| `run_mvp.py` | 命令行参数解析、调用 `run_pipeline()`、打印校验报告 |
| `pipeline.py` | 编排完整流程，返回 `PipelineResult`（含 batch_id、耗时、校验结果） |
| `mineru_client.py` | `apply_upload_urls`、`upload_file`、`poll_batch_until_done`、`download_zip` |
| `config.py` | 读取 `MINERU_API_TOKEN`、`MINERU_MODEL_VERSION`（默认 `vlm`）等 |
| `verify_output.py` | 校验 `full.md`、`*_content_list.json`、`*_content_list_v2.json`、`layout.json` |
| `create_sample_pdf.py` | 生成含标题、段落、表格、公式的 1 页测试 PDF |
| `create_complex_pdf.py` | 生成含 4 张表格、2 页、多公式的压力测试 PDF |

---

## 3. 输入规范

### 3.1 支持的原始输入格式

#### 3.1.1 精准解析 API（本项目采用）

| 类别 | 扩展名 | 说明 | 模型要求 |
|------|--------|------|----------|
| PDF | `.pdf` | 含扫描版；可启用 OCR | `pipeline` 或 `vlm` |
| 图片 | `.png` `.jpg` `.jpeg` `.jp2` `.webp` `.gif` `.bmp` | 走 OCR / 视觉解析 | `pipeline` 或 `vlm` |
| Word | `.doc` `.docx` | Office 文档，内部可能走 `office` 后端 | `pipeline` 或 `vlm` |
| PowerPoint | `.ppt` `.pptx` | Office 演示文稿 | `pipeline` 或 `vlm` |
| Excel | `.xls` `.xlsx` | Office 表格 | `pipeline` 或 `vlm` |
| 网页 | `.html` | 网页正文提取 | **必须** `MinerU-HTML` |

#### 3.1.2 Agent 轻量解析 API（MVP 备选，非本次主方案）

| 类别 | 扩展名 | 说明 |
|------|--------|------|
| PDF | `.pdf` | — |
| 图片 | `.png` `.jpg` `.jpeg` `.jp2` `.webp` `.gif` `.bmp` | — |
| Word | `.docx` | URL 模式亦支持 `.doc` |
| PowerPoint | `.pptx` | URL 模式亦支持 `.ppt` |
| Excel | `.xlsx` | — |

> Agent 轻量 API **不支持 HTML**，且仅输出 Markdown，不含 JSON 布局信息。

### 3.2 输入约束

| 约束项 | 精准解析 API | Agent 轻量 API |
|--------|-------------|---------------|
| 单文件大小 | ≤ 200 MB | ≤ 10 MB |
| 页数上限 | ≤ 200 页 | ≤ 20 页 |
| 批量数量 | 单次申请 ≤ 50，总量 ≤ 200 | 仅单文件 |
| 文件名要求 | **必须**带正确后缀 | **必须**带正确后缀 |
| URL 限制 | 国外 URL（GitHub、AWS 等）可能超时 | 同左 |
| 每日高优先级额度 | 每账号 1000 页/天，超出后优先级降低 | IP 限频 |

### 3.3 输入提交方式

| 方式 | 接口 | 说明 |
|------|------|------|
| 单文件 URL | `POST /api/v4/extract/task` | 传公网可访问的 `url`；**不支持** multipart 直传 |
| 本地批量上传 | `POST /api/v4/file-urls/batch` | 申请签名 URL → `PUT` 上传 → 自动提交解析（**本项目 MVP 采用**） |
| URL 批量 | `POST /api/v4/extract/task/batch` | 批量传 `files[].url` |

---

## 4. 云端 API 接入规范

### 4.1 认证

| 项目 | 说明 |
|------|------|
| 凭证类型 | Token（在 [mineru.net](https://mineru.net) → API 管理 页面创建） |
| 请求头 | `Authorization: Bearer <token>` |
| 内容类型 | `Content-Type: application/json` |

**环境变量**（`mineru-mvp/.env`）：

```bash
MINERU_API_TOKEN=your_token_here
MINERU_BASE_URL=https://mineru.net
MINERU_MODEL_VERSION=vlm
MINERU_DEFAULT_LANGUAGE=ch
MINERU_POLL_INTERVAL_SEC=3
MINERU_POLL_TIMEOUT_SEC=300
```

### 4.2 异步调用流程

所有云端精准解析 API 均为异步模式：

```
提交任务 → 获得 task_id / batch_id
    ↓
轮询结果接口
    ↓
state = done → 下载 full_zip_url（Zip 压缩包）
```

| 场景 | 轮询接口 |
|------|---------|
| 单文件 URL | `GET /api/v4/extract/task/{task_id}` |
| 批量（本地上传 / URL 批量） | `GET /api/v4/extract-results/batch/{batch_id}` |

**任务状态枚举**：

| state | 含义 |
|-------|------|
| `waiting-file` | 等待文件上传（仅批量本地上传） |
| `pending` | 排队中 |
| `running` | 正在解析 |
| `converting` | 格式转换中（Office → 内部格式） |
| `done` | 完成 |
| `failed` | 失败（见 `err_msg`） |

### 4.3 核心接口

| 接口 | 方法 | 用途 |
|------|------|------|
| `/api/v4/extract/task` | POST | 单文件 URL 解析 |
| `/api/v4/extract/task/{task_id}` | GET | 查询单任务结果 |
| `/api/v4/file-urls/batch` | POST | 申请本地上传链接 |
| `/api/v4/extract/task/batch` | POST | URL 批量解析 |
| `/api/v4/extract-results/batch/{batch_id}` | GET | 查询批量结果 |

---

## 5. 关键参数规范（详解）

本节基于官方 API 文档，并结合 `mineru-mvp/mineru_client.py` 实际传参与本地输出校验结果整理。

### 5.1 请求参数总表

| 参数 | 类型 | 默认值 | 必传 | 适用接口 | 取值范围 / 可选值 | 使用要求 |
|------|------|--------|------|---------|------------------|----------|
| `url` | `string` | — | ✅（URL 单文件） | `/extract/task` | 公网可访问 URL，后缀须正确 | 不支持直传文件体 |
| `files[].name` | `string` | — | ✅（本地上传） | `/file-urls/batch` | 含正确后缀的文件名 | 强烈建议后缀与真实格式一致 |
| `files[].url` | `string` | — | ✅（URL 批量） | `/extract/task/batch` | 公网 URL | 同 `url` 限制 |
| `files[].data_id` | `string` | — | 否 | 批量接口 | ≤128 字符；`[A-Za-z0-9_.-]` | 业务追踪标识 |
| `files[].is_ocr` | `bool` | `false` | 否 | 批量（per-file） | `true` / `false` | 扫描件建议 `true` |
| `files[].page_ranges` | `string` | 全部页 | 否 | 批量（per-file） | 如 `"2,4-6"`、`"2--2"` | 见 5.3 节 |
| `model_version` | `string` | `pipeline` | 建议必传 | 全部 v4 | `pipeline` / `vlm` / `MinerU-HTML` | HTML 源文件**必须** `MinerU-HTML`；本项目用 `vlm` |
| `is_ocr` | `bool` | `false` | 否 | 单文件 URL | `true` / `false` | 仅 `pipeline`、`vlm` 有效 |
| `enable_formula` | `bool` | `true` | 否 | 全部 v4（非 HTML） | `true` / `false` | **vlm 下仅影响行内公式** |
| `enable_table` | `bool` | `true` | 否 | 全部 v4（非 HTML） | `true` / `false` | 关闭后表格退化为图片/文本 |
| `language` | `string` | `ch` | 否 | 全部 v4（非 HTML） | 见 5.2 节 | 影响 OCR 与语言识别 |
| `data_id` | `string` | — | 否 | 单文件 URL | ≤128 字符 | 同 `files[].data_id` |
| `page_ranges` | `string` | 全部页 | 否 | 单文件 URL | 同 5.3 节 | 超 200 页须拆分 |
| `extra_formats` | `[string]` | — | 否 | 全部 v4 | `docx` / `html` / `latex` | `markdown`、`json` 为默认，无需设置 |
| `callback` | `string` | — | 否 | 全部 v4 | HTTP/HTTPS URL | 为空则必须轮询 |
| `seed` | `string` | — | 条件必传 | 全部 v4 | ≤64 字符；`[A-Za-z0-9_]` | 使用 `callback` 时**必须**提供 |
| `no_cache` | `bool` | `false` | 否 | URL 模式 | `true` / `false` | 绕过 URL 内容缓存 |
| `cache_tolerance` | `int` | `900` | 否 | URL 模式 | 正整数（秒） | `no_cache=false` 时生效 |

### 5.2 `language` 取值参考

| 值 | 说明 |
|----|------|
| `ch` | 中英文（**默认值**，本项目 MVP 使用） |
| `ch_server` | 中英文 + 日文，适合繁体、手写体 |
| `en` | 纯英文 |
| `japan` | 日文为主 |
| `korean` | 韩文 |
| `chinese_cht` | 繁体中文为主 |
| `latin` | 拉丁语系（法、德、西、葡等） |
| `arabic` | 阿拉伯语系 |
| `cyrillic` | 西里尔语系 |
| `east_slavic` | 东斯拉夫语系 |
| `devanagari` | 天城文语系（印地语等） |
| `ta` / `te` / `ka` / `el` / `th` | 泰米尔、泰卢固、卡纳达、希腊、泰文 |

### 5.3 `page_ranges` 格式说明

| 示例 | 含义 |
|------|------|
| `"2,4-6"` | 第 2 页、第 4–6 页（含 4 和 6），即 `[2,4,5,6]` |
| `"2--2"` | 从第 2 页到倒数第 2 页 |
| `"1-200"` | 第 1–200 页 |

> Agent 轻量 API 使用 `page_range`（单数），格式为 `"1-10"` 或 `"5"`，**不支持**逗号分隔。

### 5.4 `model_version` 选型说明

| 值 | 适用源文件 | 特点 | 本地实测 `_backend` |
|----|-----------|------|---------------------|
| `pipeline` | 非 HTML | 传统检测 + OCR 流水线；可产出 `span.pdf` | `pipeline` |
| `vlm` | 非 HTML | 视觉语言模型，精度更高（**推荐**） | **`hybrid`**（3.4.0 实测） |
| `MinerU-HTML` | `.html` | 网页正文提取 | — |

> **重要**：请求 `model_version=vlm` 时，输出 `layout.json` 中 `_backend` 实测为 `hybrid`，而非字面量 `vlm`。集成时应以 `_backend` 字段为准，而非请求参数。

### 5.5 `enable_formula` 在 vlm 下的特殊行为

官方文档明确：**对于 vlm 模型，`enable_formula` 仅影响行内公式的解析**。行间公式由 vlm 默认识别。本地实测中，简单公式 `E = mc^2` 被输出为 `type=text` 块而非 `type=equation`，属于行内/简单表达式场景。

### 5.6 本项目 MVP 实际请求体

```json
{
  "files": [{ "name": "sample.pdf", "data_id": "graphrag-mvp-test" }],
  "model_version": "vlm",
  "language": "ch",
  "enable_formula": true,
  "enable_table": true
}
```

---

## 6. 输出数据格式规范

### 6.1 交付形态

精准解析 API 完成后返回 `full_zip_url`，下载 Zip 压缩包后解压。

> **命名说明**：官方输出文件参考文档使用 `{原文件名}_middle.json` 等命名；**云端 API 实际 Zip 包**按官方 API 文档说明，中间结构文件名为 **`layout.json`**（等价于 `middle.json`），JSON 类文件前缀为 **任务 UUID** 而非原文件名。集成时须兼容两种命名。

### 6.2 非 HTML 源文件默认输出（以本地 vlm 实测为准）

| 文件 | 格式 | 本地实测 | 用途 |
|------|------|---------|------|
| `full.md` | Markdown | ✅ 必有 | 主阅读结果，适合 RAG 切块 |
| `{uuid}_content_list.json` | JSON 数组 | ✅ 必有 | 按阅读顺序平铺的内容块 |
| `{uuid}_content_list_v2.json` | JSON 二维数组 | ✅ 必有 | 按页分组、统一 `type+content` 结构 |
| `layout.json` | JSON 对象 | ✅ 必有 | 完整中间结构（**等价于 middle.json**） |
| `{uuid}_model.json` | JSON | ✅ 必有 | 模型原始推理结果 |
| `images/` | 图片目录 | ⚠️ 视情况 | JSON 中 `img_path` 引用存在，但 MVP 解压结果中**未观测到**该目录（见 §7） |
| `{原文件名}_layout.pdf` | PDF | ❌ 未观测 | 布局可视化（官方文档有述，vlm 实测未产出） |
| `{原文件名}_span.pdf` | PDF | ❌ 未观测 | 仅 pipeline 后端，vlm 不适用 |

#### 6.2.1 可选额外导出（`extra_formats` 参数）

| 格式 | 参数值 | 说明 |
|------|--------|------|
| Word | `"docx"` | 导出为 DOCX |
| HTML | `"html"` | 导出为 HTML |
| LaTeX | `"latex"` | 导出为 LaTeX |

> `markdown` 与 `json` 为默认格式，**无需**在 `extra_formats` 中设置。

#### 6.2.2 HTML 源文件（`model_version: "MinerU-HTML"`）

| 文件 | 格式 | 说明 |
|------|------|------|
| `full.md` | Markdown | 解析后的 Markdown |
| `main.html` | HTML | 提取后的正文 HTML |

---

### 6.3 `full.md` — Markdown 主输出

**文件命名**：`full.md`（固定，无 UUID 前缀）

**本地实测内容特征**：

- 保留文档结构：标题以 `##` 渲染（二级标题）
- 表格 → **HTML `<table>` 字符串**（非 Markdown 表格语法）
- 简单公式 → 纯文本行（如 `E = mc^2`），未强制转 LaTeX
- 复杂公式 → 转义下划线等（如 `V\_end`）
- 页眉、页脚默认剔除

**示例**（`output/sample/full.md` 节选）：

```markdown
## 2. Sample Table

<table><tr><td>Item</td><td>Value</td></tr>...</table>

## 3. Formula Example

E = mc^2
```

---

### 6.4 `{uuid}_content_list.json` — 简化内容列表

**文件命名**：`{uuid}_content_list.json`（UUID 为任务/文档标识，非原文件名）

**结构**：顶层为数组，按**阅读顺序**平铺所有内容块。

#### 6.4.1 通用字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `string` | 内容类型 |
| `page_idx` | `int` | 所在页码，从 0 开始 |
| `bbox` | `list[int]` | 边界框 `[x0, y0, x1, y1]`，**0–1000** 归一化坐标 |

#### 6.4.2 内容类型及专属字段

| type | 说明 | 专属字段 |
|------|------|----------|
| `text` | 正文 / 标题 / 简单公式 | `text`；`text_level`（标题层级，2=二级标题；无或 0=正文） |
| `image` | 图片 | `img_path`；`image_caption[]`；`image_footnote[]` |
| `table` | 表格 | `img_path`；`table_caption[]`；`table_footnote[]`；`table_body`（HTML 字符串） |
| `chart` | 图表 | `img_path`；`chart_caption[]`；`chart_footnote[]`；可选 `content` |
| `equation` | 行间公式 | `img_path`；`text`（LaTeX）；`text_format: "latex"` |
| `code` | 代码 / 算法 | `sub_type`；`code_body`；`code_caption[]` |
| `list` | 列表 | `sub_type`；`list_items[]` |
| `header` / `footer` / `page_number` 等 | 页面辅助元素 | `text` |

> **本地实测**：简单公式 `E = mc^2` 输出为 `type=text`，而非 `type=equation`。

---

### 6.5 `{uuid}_content_list_v2.json` — 统一结构化内容列表（推荐）

**文件命名**：`{uuid}_content_list_v2.json`

**结构**：顶层为**按页分组**的二维数组 `[[page0_blocks...], [page1_blocks...], ...]`

#### 6.5.1 块通用字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `string` | 内容类型 |
| `content` | `dict` | 与 `type` 对应的结构化内容 |
| `bbox` | `list[int]` | 0–1000 归一化边界框 |

> v2 块**不含** `page_idx`（页码由外层数组索引隐含）。

#### 6.5.2 本地实测 `type=table` 的 `content` 结构

```json
{
  "type": "table",
  "content": {
    "image_source": { "path": "images/7517a92c....jpg" },
    "table_caption": [],
    "table_footnote": [],
    "html": "<table><tr><td>Model</td>...</table>",
    "table_type": "simple_table",
    "table_nest_level": 1
  },
  "bbox": [45, 340, 808, 449]
}
```

| 字段 | 说明 |
|------|------|
| `image_source.path` | 表格截图路径（v1 中为 `img_path`） |
| `html` | HTML 表格字符串（v1 中为 `table_body`） |
| `table_type` | 如 `simple_table` |
| `table_nest_level` | 嵌套层级 |

#### 6.5.3 其他 type 的 content 结构

| type | content 主要字段 |
|------|-----------------|
| `title` | `title_content[]`（span 列表），`level` |
| `paragraph` | `paragraph_content[]` |
| `equation_interline` | `math_content`，`math_type` |
| `image` / `chart` | 路径、caption、footnote 等 |
| `code` / `algorithm` | `code_content` / `algorithm_content` 等 |
| `list` / `index` | `list_items[]` |
| `page_header` / `page_footer` 等 | 对应 `*_content[]` |

---

### 6.6 `layout.json` — 完整中间结构（等价 middle.json）

**文件命名**：`layout.json`（云端 API Zip 包内固定名；**非** `{原文件名}_middle.json`）

**用途**：包含完整布局层级，适合二次开发与深度结构化抽取。

#### 6.6.1 顶层结构（本地实测）

| 字段 | 类型 | 本地实测值 | 说明 |
|------|------|-----------|------|
| `pdf_info` | `list[dict]` | 每页一条 | 每一页的解析结果 |
| `_backend` | `string` | **`hybrid`** | 实际解析后端（`model_version=vlm` 时） |
| `_version_name` | `string` | **`3.4.0`** | MinerU 版本号 |
| `_effort` | `string` | `medium` | 解析力度（实测新增字段） |
| `_ocr_enable` | `bool` | `false` | 是否启用 OCR（实测新增字段） |

#### 6.6.2 页面信息（`pdf_info[]` 每项）

| 字段 | 说明 |
|------|------|
| `page_idx` | 页码，从 0 开始 |
| `page_size` | 页面尺寸 `[width, height]`（绝对像素） |
| `preproc_blocks` | 预处理后的内容块（vlm 实测以此为主） |
| `para_blocks` | 分段后的内容块（可能存在） |
| `discarded_blocks` | 被丢弃的块 |

#### 6.6.3 vlm/hybrid 后端块特征

- 所有块含 `angle`（旋转角度：0 / 90 / 180 / 270）
- 块含 `index`（阅读顺序）
- `lines` → `spans` 层级；span 含 `score`（置信度）
- span `type` 含 `text`、`inline_equation` 等

---

### 6.7 `{uuid}_model.json` — 模型原始输出

**本地实测（vlm / hybrid 后端）**：

- 结构：两层嵌套 list（外层=页面，内层=该页内容块）
- `bbox`：范围 **0–1** 百分比（相对页面尺寸）
- `type` 枚举包含：`paragraph_title`、`text`、`table` 等（**非** v1 文档中的 `title`）
- `content` 可能为 `null`（仅提供位置信息）
- 额外字段：`angle`、`merge_prev`

**示例**：

```json
{
  "type": "paragraph_title",
  "bbox": [0.048, 0.039, 0.398, 0.06],
  "angle": 0,
  "content": null
}
```

---

### 6.8 输出文件选用指南

| 目标 | 推荐文件 |
|------|---------|
| RAG 文本切块 | `full.md` |
| 带 bbox 的内容提取 | `{uuid}_content_list.json` |
| 按页结构化处理（**推荐**） | `{uuid}_content_list_v2.json` |
| 深度二次开发 / 完整布局 | `layout.json` |
| 模型原始输出 / 调试 | `{uuid}_model.json` |
| 表格 HTML 精准解析 | `content_list` → `table_body` 或 v2 → `content.html` |
| 公式 LaTeX 精准提取 | `content_list` → `equation.text` 或 `full.md` |

---

## 7. 本地实测输出文件清单与官方差异

本节以 `mineru-mvp/output/` 下两次实测为准，与官方文档对比；**存在冲突时以本地实测为准**。

### 7.1 实测用例概览

| 用例 | 输入 | 页数 | 输出目录 | `_backend` | `_version_name` |
|------|------|------|---------|-----------|----------------|
| 简单样例 | `samples/sample.pdf` | 1 | `output/sample/` | `hybrid` | `3.4.0` |
| 复杂样例 | `samples/complex_sample.pdf` | 2 | `output/complex_sample/` | `hybrid` | `3.4.0` |

### 7.2 文件清单对比

| 文件 | 官方文档 | 本地实测（vlm） | 结论 |
|------|---------|----------------|------|
| `full.md` | ✅ 默认 | ✅ 有 | 一致 |
| `{name}_content_list.json` | ✅ 默认 | ✅ 有，实际为 `{uuid}_content_list.json` | **以 UUID 前缀为准** |
| `{name}_content_list_v2.json` | ✅ 3.0+ | ✅ 有，实际为 `{uuid}_content_list_v2.json` | **以 UUID 前缀为准** |
| `{name}_middle.json` | ✅ 默认 | ❌ 无；实为 **`layout.json`** | **以 `layout.json` 为准** |
| `{name}_model.json` | ✅ 默认 | ✅ 有，实际为 `{uuid}_model.json` | **以 UUID 前缀为准** |
| `images/` | ✅ 默认 | ⚠️ JSON 引用 `images/*.jpg`，但解压目录**未见** `images/` 文件夹 | 集成时须容错；建议下载 Zip 后校验 |
| `{name}_layout.pdf` | ✅ 默认 | ❌ 未产出 | vlm 实测不保证产出 |
| `{name}_span.pdf` | pipeline 后端 | ❌ 未产出 | vlm 不适用 |

### 7.3 结构与字段差异

| 维度 | 官方文档 / 通用参考 | 本地实测（vlm 3.4.0） | 集成建议 |
|------|-------------------|---------------------|----------|
| 中间结构文件名 | `middle.json` | `layout.json` | 查找时兼容两种命名 |
| `_backend` 值 | `pipeline` / `vlm` / `office` | **`hybrid`** | 不要硬编码判断 `vlm` |
| 额外界元数据 | 未述 | `_effort`、`_ocr_enable` | 可读取但不依赖 |
| v2 表格图片路径 | 通用 `img_path` | `content.image_source.path` | 按 v2 实测字段解析 |
| v2 表格 HTML | 通用描述 | `content.html` | 等价于 v1 的 `table_body` |
| 简单公式 | `type=equation` | `type=text` | 不能仅依赖 type 判断公式 |
| `full.md` 表格 | Markdown 或 HTML | **HTML `<table>`** | 按 HTML 解析表格 |
| `model.json` type | `title` 等 | `paragraph_title` 等 | 按实测枚举处理 |

### 7.4 官方 API 文档中的命名映射（重要）

官方 API 查询结果说明中明确：

> `layout.json` 对应中间处理结果（`middle.json`）  
> `{uuid}_model.json` 对应模型推理结果（`model.json`）  
> `{uuid}_content_list.json` 对应内容列表（`content_list.json`）  
> `full.md` 为 Markdown 解析结果

---

## 8. 布局信息与精准定位

### 8.1 坐标体系统一说明

| 文件 / 层级 | 坐标系 | 格式 | 原点 |
|------------|--------|------|------|
| `content_list*.json` 的 `bbox` | 归一化 | `[x0, y0, x1, y1]`，范围 **0–1000** | 左上角 |
| `layout.json` 块 / span 的 `bbox` | 绝对像素 | `[x0, y0, x1, y1]` | 左上角 |
| `layout.json` 的 `page_size` | 绝对像素 | `[width, height]` | — |
| `model.json` 的 `bbox` | 百分比 | `[x0, y0, x1, y1]`，范围 **0–1** | 左上角 |

**坐标转换**：

```
# content_list (0-1000) → 绝对像素
x_pixel = x_norm / 1000 * page_width
y_pixel = y_norm / 1000 * page_height

# model.json (0-1) → 绝对像素
x_pixel = x_ratio * page_width
y_pixel = y_ratio * page_height
```

其中 `page_width`、`page_height` 取自 `layout.json` → `pdf_info[page_idx].page_size`。

### 8.2 布局信息消费建议（本项目）

```
精准解析 API (model_version=vlm, _backend=hybrid)
    ↓ 下载 Zip → 解压
    ├── {uuid}_content_list_v2.json  ← 主消费：按页 + type + bbox
    ├── {uuid}_content_list.json     ← 辅助：table_body HTML
    ├── layout.json                  ← 深度：span 级定位、page_size
    ├── full.md                      ← RAG 切块
    └── {uuid}_model.json            ← 调试
```

---

## 9. MVP 测试规范

### 9.1 MVP 目标

验证 MinerU 云端精准解析 API 对项目典型文档（PDF）的解析能力，确认：

1. 本地上传 → 轮询 → Zip 下载链路通畅
2. `full.md` 文本质量满足 RAG 切块要求
3. `content_list_v2.json` 结构化块与 bbox 可用于后续精准抽取
4. 表格 HTML（`table_body` / `content.html`）可正确解析

### 9.2 前置条件

| 项目 | 是否必须 | 说明 |
|------|---------|------|
| MinerU 账号 | ✅ | 在 [mineru.net](https://mineru.net) 注册 |
| API Token | ✅ | API 管理页面创建，写入 `mineru-mvp/.env` |
| Python 3.10+ | ✅ | 运行 MVP 脚本 |
| `mineru_mvp/.venv` | ✅ | 已激活的 MinerU 独立虚拟环境（uv 创建） |
| 测试文档 | ✅ | ≤ 200 MB、≤ 200 页，带正确后缀 |
| 网络 | ✅ | 可访问 `https://mineru.net` |

### 9.3 必检响应字段

#### 9.3.1 批量上传响应

| 字段 | 说明 | 必检 |
|------|------|------|
| `code` | `0` = 成功 | ✅ |
| `data.batch_id` | 批量任务 ID | ✅ |
| `data.file_urls[]` | 上传签名 URL | ✅ |

#### 9.3.2 轮询响应（`extract_result[]`）

| 字段 | 说明 | 必检 |
|------|------|------|
| `state` | 任务状态 | ✅ |
| `full_zip_url` | Zip 下载链接（`state=done`） | ✅ |
| `err_msg` | 失败原因（`state=failed`） | ✅ |
| `extract_progress.extracted_pages` | 已解析页数（`running`） | 可选 |
| `extract_progress.total_pages` | 总页数（`running`） | 可选 |

#### 9.3.3 Zip 包内必检文件（`verify_output.py` 逻辑）

| 文件 | 必检 | 验证内容 |
|------|------|---------|
| `full.md` | ✅ | 非空 |
| `*_content_list.json` | ✅ | 数组非空，含 `type`/`page_idx`/`bbox` |
| `*_content_list_v2.json` | ✅ | 二维数组，外层按页分组 |
| `layout.json` 或 `*_middle.json` | ✅ | 含 `pdf_info`、`_backend`、`_version_name` |
| `images/` | 视文档 | 有图片/表格块时 JSON 应有 `img_path` 引用 |

### 9.4 MVP 测试流程

```
1. cd mineru_mvp && 激活 .venv（Activate.ps1 / source .venv/bin/activate）
2. cd ../mineru-mvp && 配置 .env 中 MINERU_API_TOKEN
3. python run_mvp.py --ensure-sample
   或 python run_mvp.py --input samples/complex_sample.pdf --output output/complex_sample
4. 观察控制台：
   - batch_id
   - 轮询状态 running → done
   - 校验 PASS/FAIL
5. 检查 output/{stem}/ 下文件清单（§7.2）
6. 记录 _backend、_version_name、耗时、表格/公式质量
7. deactivate 退出 MinerU 虚拟环境
```

### 9.5 常见错误码

| 错误码 | 说明 | MVP 应对 |
|--------|------|---------|
| `A0202` | Token 错误 | 检查 Bearer 前缀与 Token 值 |
| `A0211` | Token 过期 | 重新创建 Token |
| `-60002` | 文件格式检测失败 | 确认文件名后缀正确 |
| `-60005` | 文件超限 200MB | 拆分或压缩 |
| `-60006` | 页数超限 200 页 | 用 `page_ranges` 拆分 |
| `-60010` | 解析失败 | 换文件重试或联系支持 |
| `-60011` | 获取有效文件失败 | 确认 PUT 上传返回 200 |
| `-60015` | Office 转换失败 | 手动转 PDF 后重试 |
| `-60018` | 每日任务数达上限 | 次日重试 |

---

## 10. 附录：参数与文件速查

### 10.1 输出文件速查（本地实测版）

| 文件 | 格式 | 坐标系 | 粒度 | 推荐用途 |
|------|------|--------|------|---------|
| `full.md` | Markdown/HTML 混排 | — | 文档级 | RAG 切块 |
| `{uuid}_content_list.json` | JSON 数组 | 0–1000 | 块级 | 内容提取 + bbox |
| `{uuid}_content_list_v2.json` | JSON 二维数组 | 0–1000 | 块级（按页） | 结构化预处理 |
| `layout.json` | JSON 对象 | 绝对像素 | span 级 | 深度开发 |
| `{uuid}_model.json` | JSON | 0–1 | 检测框级 | 模型调试 |
| `images/*` | 图片 | — | — | 多模态资源（视 Zip 内容） |

### 10.2 与 LangExtract 的衔接

> **完整对接规范**（含适配层、KG 产物、三环境编排）见 [BridgePipeline v1.0](./bridge-pipeline-specification-v1.0.md)。

| MinerU 输出 | LangExtract 输入 | 转换方式 |
|------------|-----------------|----------|
| `full.md` | `text_or_documents: str` | 直接传入 Markdown 文本 |
| `{uuid}_content_list_v2.json` | `Document(text=...)` | 按块拼接或逐块抽取 |
| `content.html` / `table_body` | 外部表格解析 | HTML → 结构化数值 |
| `bbox` + `page_idx` | LangExtract 不支持 | 保留在元数据中供 GraphRAG 引用 |

> LangExtract 仅接受 UTF-8 纯文本，PDF/DOCX 等二进制格式**必须**经 MinerU 预处理后传入。

### 10.3 版本变更记录

| 版本 | 日期 | 变更摘要 |
|------|------|---------|
| v1.0 | 2026-07-09 | 基于 `mineru-mvp/` 本地实测校验；补充完整 Pipeline 流程、脚本路径、参数详解；以本地输出修正文件命名（`layout.json`、UUID 前缀）、`_backend=hybrid`、v2 表格字段等 |
| v1.0.1 | 2026-07-09 | 新增 `mineru_mvp/` uv 独立虚拟环境；补充 §1.2 环境隔离与 Pipeline 启动说明、`CLAUDE.md` 约束 |

---

**参考链接**

- MinerU 云端 API 文档：https://mineru.net/apiManage/docs
- MinerU 输出文件格式：https://opendatalab.github.io/MinerU/zh/reference/output_files/
- MinerU 项目主页：https://mineru.net/
- LangExtract 规范（本项目）：`docs/langextract-pipeline-specification.md`
- 本地 MVP 脚本：`mineru-mvp/`
- MinerU 独立虚拟环境：`mineru_mvp/.venv`（启动说明见 `mineru_mvp/CLAUDE.md`）
