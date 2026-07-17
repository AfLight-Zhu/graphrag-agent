# MinerU 文档解析规范文档

> **最新完整版（含本地 MVP 实测校验）**：[`mineru-pipeline-specification.md_v1.0.md`](./mineru-pipeline-specification.md_v1.0.md)  
> **版本依据**：MinerU 云端 API v4（精准解析）/ v1（Agent 轻量解析）  
> **官方文档**：[https://mineru.net/apiManage/docs](https://mineru.net/apiManage/docs)  
> **输出格式参考**：[https://opendatalab.github.io/MinerU/zh/reference/output_files/](https://opendatalab.github.io/MinerU/zh/reference/output_files/)  
> **本地测试脚本**：`mineru-mvp/`（入口 `run_mvp.py`）  
> **文档用途**：作为 GraphRAG 系统集成 MinerU 云端文档解析后端的接口规范参考  
> **最后更新**：2026-07-09

---

## 目录

1. [Pipeline 概述](#1-pipeline-概述)
2. [输入规范](#2-输入规范)
3. [云端 API 接入规范](#3-云端-api-接入规范)
4. [输出数据格式规范](#4-输出数据格式规范)
5. [布局信息与精准定位](#5-布局信息与精准定位)
6. [MVP 测试规范](#6-mvp-测试规范)
7. [附录：参数与文件速查](#7-附录参数与文件速查)

---

## 1. Pipeline 概述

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

**本次采用方案**：MinerU **云端精准解析 API**（`/api/v4/*`），使用 `vlm` 模型获取完整结构化输出。

---

## 2. 输入规范

### 2.1 支持的原始输入格式

#### 2.1.1 精准解析 API（本项目采用）

| 类别 | 扩展名 | 说明 | 模型要求 |
|------|--------|------|----------|
| PDF | `.pdf` | 含扫描版；可启用 OCR | `pipeline` 或 `vlm` |
| 图片 | `.png` `.jpg` `.jpeg` `.jp2` `.webp` `.gif` `.bmp` | 走 OCR / 视觉解析 | `pipeline` 或 `vlm` |
| Word | `.doc` `.docx` | Office 文档，内部可能走 `office` 后端 | `pipeline` 或 `vlm` |
| PowerPoint | `.ppt` `.pptx` | Office 演示文稿 | `pipeline` 或 `vlm` |
| Excel | `.xls` `.xlsx` | Office 表格 | `pipeline` 或 `vlm` |
| 网页 | `.html` | 网页正文提取 | **必须** `MinerU-HTML` |

#### 2.1.2 Agent 轻量解析 API（MVP 备选，非本次主方案）

| 类别 | 扩展名 | 说明 |
|------|--------|------|
| PDF | `.pdf` | — |
| 图片 | `.png` `.jpg` `.jpeg` `.jp2` `.webp` `.gif` `.bmp` | — |
| Word | `.docx` | URL 模式亦支持 `.doc` |
| PowerPoint | `.pptx` | URL 模式亦支持 `.ppt` |
| Excel | `.xlsx` | — |

> Agent 轻量 API **不支持 HTML**，且仅输出 Markdown，不含 JSON 布局信息。

### 2.2 输入约束

| 约束项 | 精准解析 API | Agent 轻量 API |
|--------|-------------|---------------|
| 单文件大小 | ≤ 200 MB | ≤ 10 MB |
| 页数上限 | ≤ 200 页 | ≤ 20 页 |
| 批量数量 | 单次申请 ≤ 50，总量 ≤ 200 | 仅单文件 |
| 文件名要求 | **必须**带正确后缀 | **必须**带正确后缀 |
| URL 限制 | 国外 URL（GitHub、AWS 等）可能超时 | 同左 |

### 2.3 输入提交方式

| 方式 | 接口 | 说明 |
|------|------|------|
| 单文件 URL | `POST /api/v4/extract/task` | 传公网可访问的 `url`；**不支持** multipart 直传 |
| 本地批量上传 | `POST /api/v4/file-urls/batch` | 申请签名 URL → `PUT` 上传 → 自动提交解析 |
| URL 批量 | `POST /api/v4/extract/task/batch` | 批量传 `files[].url` |

---

## 3. 云端 API 接入规范

### 3.1 认证

| 项目 | 说明 |
|------|------|
| 凭证类型 | Token（在 [mineru.net](https://mineru.net) → API 管理 页面创建） |
| 请求头 | `Authorization: Bearer <token>` |
| 内容类型 | `Content-Type: application/json` |

**环境变量建议**（非官方强制，工程实践推荐）：

```bash
MINERU_API_TOKEN=your_token_here
MINERU_BASE_URL=https://mineru.net
MINERU_MODEL_VERSION=vlm
MINERU_DEFAULT_LANGUAGE=ch
```

### 3.2 异步调用流程

所有云端 API 均为异步模式：

```
提交任务 → 获得 task_id / batch_id
    ↓
轮询 GET /api/v4/extract/task/{task_id}
    ↓
state = done → 下载 full_zip_url（Zip 压缩包）
```

**任务状态枚举**：

| state | 含义 |
|-------|------|
| `pending` | 排队中 |
| `running` | 正在解析 |
| `converting` | 格式转换中（Office → 内部格式） |
| `done` | 完成 |
| `failed` | 失败（见 `err_msg`） |

批量上传额外状态：`waiting-file`（等待文件上传）

### 3.3 核心接口

| 接口 | 方法 | 用途 |
|------|------|------|
| `/api/v4/extract/task` | POST | 单文件 URL 解析 |
| `/api/v4/extract/task/{task_id}` | GET | 查询单任务结果 |
| `/api/v4/file-urls/batch` | POST | 申请本地上传链接 |
| `/api/v4/extract/task/batch` | POST | URL 批量解析 |
| `/api/v4/extract-results/batch/{batch_id}` | GET | 查询批量结果 |

---

## 4. 输出数据格式规范

### 4.1 交付形态

精准解析 API 完成后返回 `full_zip_url`，下载 Zip 压缩包。包内文件因**源文件类型**和**后端类型**（`pipeline` / `vlm` / `office`）略有差异。

#### 4.1.1 非 HTML 源文件（PDF / 图片 / Office）— 默认输出

| 文件 | 格式 | 默认包含 | 用途 |
|------|------|---------|------|
| `full.md` | Markdown | ✅ | 主阅读结果，适合 RAG 切块 |
| `{原文件名}_content_list.json` | JSON | ✅ | 按阅读顺序平铺的内容块（简化版） |
| `{原文件名}_content_list_v2.json` | JSON | ✅（3.0+） | 按页分组、统一 `type+content` 结构 |
| `layout.json`（等价 `{原文件名}_middle.json`） | JSON | ✅ | 完整中间结构（含布局层级）；云端 Zip 内固定为 `layout.json` |
| `{原文件名}_model.json` | JSON | ✅ | 模型原始推理结果 |
| `images/` | 图片目录 | ✅ | 提取的图片、公式截图等 |
| `{原文件名}_layout.pdf` | PDF | ✅ | 布局可视化（调试用） |
| `{原文件名}_span.pdf` | PDF | 视后端 | 文本片段可视化（仅 pipeline 后端） |

#### 4.1.2 可选额外导出（`extra_formats` 参数）

| 格式 | 参数值 | 说明 |
|------|--------|------|
| Word | `"docx"` | 导出为 DOCX |
| HTML | `"html"` | 导出为 HTML |
| LaTeX | `"latex"` | 导出为 LaTeX |

> `markdown` 与 `json` 为默认格式，**无需**在 `extra_formats` 中设置。`extra_formats` 对 HTML 源文件无效。

#### 4.1.3 HTML 源文件（`model_version: "MinerU-HTML"`）

| 文件 | 格式 | 说明 |
|------|------|------|
| `full.md` | Markdown | 解析后的 Markdown |
| `main.html` | HTML | 提取后的正文 HTML |

> HTML 源文件的输出结构与非 HTML 不同，不含 `middle.json` / `content_list.json` 等标准 JSON 布局文件。

---

### 4.2 `full.md` — Markdown 主输出

**文件命名**：`full.md`

**内容特征**：

- 保留文档结构：标题（`#` ~ `######`）、段落、有序/无序列表
- 行间公式 → LaTeX 块（`$$...$$`）
- 行内公式 → LaTeX 内联（`$...$`）
- 表格 → Markdown 表格或 HTML（视内容复杂度）
- 图片/图表 → 引用 `images/` 目录下资源
- 页眉、页脚、页码等辅助元素默认剔除，保证语义连贯
- 多模态 Markdown 中，`image`/`chart` 默认以截图为主；若块内存在 `content`，会在图片后追加折叠 HTML 块

**适用场景**：RAG 文本切块、人工阅读、LangExtract 纯文本输入预处理。

---

### 4.3 `{原文件名}_content_list.json` — 简化内容列表

**文件命名**：`{原文件名}_content_list.json`

**结构**：顶层为数组，按**阅读顺序**平铺所有内容块，去除复杂布局嵌套。

#### 4.3.1 通用字段（所有块均包含）

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `string` | 内容类型（见下表） |
| `page_idx` | `int` | 所在页码，从 0 开始 |
| `bbox` | `list[int]` | 边界框 `[x0, y0, x1, y1]`，映射在 **0–1000** 范围 |

#### 4.3.2 内容类型（`type`）及专属字段

| type | 说明 | 专属字段 |
|------|------|----------|
| `text` | 正文 / 标题 | `text`（文本内容）；`text_level`（标题层级，1=一级标题，无或 0=正文） |
| `image` | 图片 | `img_path`；`image_caption[]`；`image_footnote[]`；可选 `sub_type`（如 `"seal"` 表示印章） |
| `table` | 表格 | `img_path`（表格截图）；`table_caption[]`；`table_footnote[]`；`table_body`（**HTML 表格字符串**） |
| `chart` | 图表 | `img_path`；`chart_caption[]`；`chart_footnote[]`；可选 `content`（Markdown 表格文本）；可选 `sub_type` |
| `equation` | 行间公式 | `img_path`（公式截图）；`text`（LaTeX 字符串）；`text_format`（`"latex"`） |
| `code` | 代码 / 算法 | `sub_type`（`"code"` 或 `"algorithm"`）；`code_body`；可选 `code_caption[]` |
| `list` | 列表 / 参考文献 | `sub_type`（`"text"` 或 `"ref_text"`）；`list_items[]` |
| `header` | 页眉 | `text` |
| `footer` | 页脚 | `text` |
| `page_number` | 页码 | `text` |
| `aside_text` | 装订线旁注 | `text` |
| `page_footnote` | 页面脚注 | `text` |

#### 4.3.3 示例片段

```json
[
  {
    "type": "text",
    "text": "The response of flow duration curves to afforestation",
    "text_level": 1,
    "bbox": [62, 480, 946, 904],
    "page_idx": 0
  },
  {
    "type": "table",
    "img_path": "images/e3cb4133....jpg",
    "table_caption": ["Table 2 Significance of the rainfall and time terms"],
    "table_footnote": ["* represents significance at the 10% level..."],
    "table_body": "<html><body><table>...</table></body></html>",
    "bbox": [62, 480, 946, 904],
    "page_idx": 5
  },
  {
    "type": "equation",
    "img_path": "images/181ea56e....jpg",
    "text": "$$Q_{\\%} = f(P) + g(T)$$",
    "text_format": "latex",
    "bbox": [62, 480, 946, 904],
    "page_idx": 2
  }
]
```

**适用场景**：内容提取、按块消费、带 bbox 的轻量级结构化处理。

---

### 4.4 `{原文件名}_content_list_v2.json` — 统一结构化内容列表（推荐）

**文件命名**：`{原文件名}_content_list_v2.json`

**结构**：顶层为**按页分组**的二维数组 `[[page0_blocks...], [page1_blocks...], ...]`

> 3.0 起所有后端均额外输出此文件；格式仍在演进中，集成时需关注版本变更。

#### 4.4.1 块通用字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `string` | 内容类型 |
| `content` | `dict` | 与 `type` 对应的结构化内容 |
| `bbox` | `list[int]` | 可选，0–1000 范围边界框 |
| `anchor` | `string` | 可选，部分 DOCX 标题或索引项携带锚点 |
| `sub_type` | `string` | 可选，仅 `image`/`chart` 类型，表示视觉子类型 |

#### 4.4.2 内容类型（`type`）及 `content` 结构

| type | content 主要字段 | 说明 |
|------|-----------------|------|
| `title` | `title_content[]`, `level` | 标题块；`title_content` 为 span 列表 |
| `paragraph` | `paragraph_content[]` | 段落块 |
| `equation_interline` | `math_content`, `math_type` | 行间公式 |
| `image` | 图片路径、说明文字等 | 印章：`sub_type: "seal"` |
| `table` | 表格路径、caption、footnote 等 | 含 HTML 表格体 |
| `chart` | 图表路径、caption、footnote 等 | 可选 Markdown 表格 `content` |
| `code` | `code_content`, `code_caption`, `code_footnote`, `code_language` | 代码块 |
| `algorithm` | `algorithm_content`, `algorithm_caption`, `algorithm_footnote` | 算法块 |
| `list` | `list_items[]` | 列表 |
| `index` | `list_items[]` | 目录 / 索引 |
| `page_header` | `page_header_content[]` | 页眉 |
| `page_footer` | `page_footer_content[]` | 页脚 |
| `page_number` | 页码内容 | — |
| `page_aside_text` | 旁注内容 | — |
| `page_footnote` | `page_footnote_content[]` | 页面脚注 |

#### 4.4.3 行内 Span 结构

`title_content`、`paragraph_content` 等行内内容由 span 列表组成：

| span type | 字段 | 说明 |
|-----------|------|------|
| `text` | `content` | 纯文本 |
| `hyperlink` | `content`, `url` | 超链接；多段样式时含 `children[]`，精确样式以 children 中 `text` span 为准 |

#### 4.4.4 示例片段

```json
[
  [
    {
      "type": "title",
      "content": {
        "title_content": [{ "type": "text", "content": "1 Introduction" }],
        "level": 1
      },
      "bbox": [83, 121, 917, 156]
    },
    {
      "type": "paragraph",
      "content": {
        "paragraph_content": [{ "type": "text", "content": "This paper presents..." }]
      },
      "bbox": [83, 160, 917, 200]
    }
  ]
]
```

**适用场景**：按页消费、程序化处理、对接 LangExtract 前的结构化预处理（**本项目推荐优先消费此文件**）。

---

### 4.5 `{原文件名}_middle.json` — 完整中间结构

**文件命名**：`{原文件名}_middle.json`

**用途**：包含完整布局层级，适合二次开发与深度结构化抽取。

#### 4.5.1 顶层结构

| 字段 | 类型 | 说明 |
|------|------|------|
| `pdf_info` | `list[dict]` | 每一页的解析结果数组 |
| `_backend` | `string` | 解析模式：`pipeline`、`vlm` 或 `office` |
| `_version_name` | `string` | MinerU 版本号 |

#### 4.5.2 页面信息（`pdf_info[]` 每项）

| 字段 | 说明 |
|------|------|
| `page_idx` | 页码，从 0 开始 |
| `page_size` | 页面尺寸 `[width, height]`（绝对像素） |
| `preproc_blocks` | PDF 预处理后的未分段中间结果 |
| `para_blocks` | 分段后的内容块结果 |
| `layout_bboxes` | 布局区域边界框列表 |
| `_layout_tree` | 布局树结构 |
| `images` | 图片块信息列表 |
| `tables` | 表格块信息列表 |
| `interline_equations` | 行间公式块信息列表 |
| `discarded_blocks` | 被丢弃的块（页眉、页脚、页码等） |

#### 4.5.3 块结构层次

```
一级块 (table | image | chart)
└── 二级块 (text | title | image_body | table_body | ...)
    └── 行 (line)
        └── 片段 (span)
```

**一级块字段**：

| 字段 | 说明 |
|------|------|
| `type` | `table`、`image` 或 `chart` |
| `bbox` | 矩形框坐标 `[x0, y0, x1, y1]`（**绝对像素**） |
| `blocks` | 包含的二级块列表 |

**二级块类型**：

| type | 说明 |
|------|------|
| `text` | 文本块 |
| `title` | 标题块 |
| `index` | 目录块 |
| `list` | 列表块 |
| `interline_equation` | 行间公式块 |
| `image_body` / `image_caption` / `image_footnote` | 图像本体 / 描述 / 脚注 |
| `table_body` / `table_caption` / `table_footnote` | 表格本体 / 描述 / 脚注 |
| `chart_body` / `chart_caption` / `chart_footnote` | 图表本体 / 描述 / 脚注 |

**行（line）字段**：`bbox`、`spans[]`

**片段（span）字段**：

| 字段 | 说明 |
|------|------|
| `bbox` | 片段矩形框（绝对像素） |
| `type` | `text`、`image`、`table`、`chart`、`inline_equation`、`interline_equation` |
| `content` | 文本内容（text 类型） |
| `image_path` | 图片路径（image 类型） |
| `score` | 置信度（pipeline 后端） |

**VLM 后端额外字段**：所有 block 增加 `angle`（旋转角度：0 / 90 / 180 / 270）；list 块增加 `sub_type`（`text` / `ref_text`）；code 块增加 `sub_type`（`code` / `algorithm`）。

---

### 4.6 `{原文件名}_model.json` — 模型原始输出

**文件命名**：`{原文件名}_model.json`

#### 4.6.1 Pipeline 后端

顶层为检测框数组，每项字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `cls_id` | `int` | 类别 ID |
| `label` | `string` | 类别标签（如 `header`、`doc_title`、`text`） |
| `score` | `float` | 置信度 |
| `bbox` | `list[int]` | 边界框（绝对像素） |
| `index` | `int` | 阅读顺序索引 |

#### 4.6.2 VLM 后端

两层嵌套 list：外层=页面，内层=该页内容块。每块字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `string` | 内容类型（见下表） |
| `bbox` | `list[float]` | 边界框 `[x0, y0, x1, y1]`，**0–1 百分比**（相对页面尺寸） |
| `angle` | `int` | 旋转角度 |
| `content` | `string` | 文本内容 |
| `score` | `float \| null` | 置信度 |
| `format` | `string \| null` | 格式信息 |
| `block_tags` | — | 块标签 |
| `content_tags` | — | 内容标签 |

**VLM 支持的 type 枚举**：

`text`、`title`、`equation`、`image`、`image_caption`、`image_footnote`、`table`、`table_caption`、`table_footnote`、`phonetic`、`code`、`code_caption`、`ref_text`、`algorithm`、`list`、`header`、`footer`、`page_number`、`aside_text`、`page_footnote`

---

### 4.7 可视化调试文件

| 文件 | 后端 | 说明 |
|------|------|------|
| `{原文件名}_layout.pdf` | 全部 | 每页布局分析可视化；检测框右上角数字=阅读顺序；不同色块区分内容类型 |
| `{原文件名}_span.pdf` | 仅 pipeline | 按 span 类型用不同颜色线框标注，用于排查文本丢失 |

---

### 4.8 `images/` 目录

提取的图片、公式截图、表格截图等资源，路径在 JSON 中以相对路径引用（如 `images/a8ecda1c....jpg`）。

---

### 4.9 输出文件选用指南

| 目标 | 推荐文件 |
|------|---------|
| RAG 文本切块 | `full.md` |
| 带 bbox 的内容提取 | `content_list.json` |
| 按页结构化处理（推荐） | `content_list_v2.json` |
| 深度二次开发 / 完整布局 | `middle.json` |
| 模型原始输出 / 调试 | `model.json` |
| 布局质检 | `layout.pdf` |
| 表格 HTML 精准解析 | `content_list.json` → `table_body` |
| 公式 LaTeX 精准提取 | `content_list.json` → `equation.text` 或 `full.md` |

---

## 5. 布局信息与精准定位

本节梳理 MinerU 输出中的布局信息，为后续**精准提取数值、表格单元格、公式**等提供支撑。

### 5.1 坐标体系统一说明

MinerU 在不同文件中使用**不同坐标系**，集成时必须区分：

| 文件 / 层级 | 坐标系 | 格式 | 原点 |
|------------|--------|------|------|
| `content_list.json` / `content_list_v2.json` 的 `bbox` | 归一化 | `[x0, y0, x1, y1]`，范围 **0–1000** | 左上角 |
| `middle.json` 块 / span 的 `bbox` | 绝对像素 | `[x0, y0, x1, y1]` | 左上角 |
| `middle.json` 的 `page_size` | 绝对像素 | `[width, height]` | — |
| VLM `model.json` 的 `bbox` | 百分比 | `[x0, y0, x1, y1]`，范围 **0–1** | 左上角 |

**坐标转换公式**：

```
# content_list (0-1000) → 绝对像素
x_pixel = x_norm / 1000 * page_width
y_pixel = y_norm / 1000 * page_height

# VLM model.json (0-1) → 绝对像素
x_pixel = x_ratio * page_width
y_pixel = y_ratio * page_height
```

其中 `page_width`、`page_height` 取自 `middle.json` → `pdf_info[page_idx].page_size`。

### 5.2 布局层级与阅读顺序

```
文档
└── 页 (page_idx, page_size)
    └── 一级块 (table | image | chart)          ← middle.json 顶层块
        └── 二级块 (text | title | table_body …)  ← 语义单元
            └── 行 (line)                          ← 行级定位
                └── 片段 (span)                    ← 最细粒度文本定位
```

**阅读顺序确定方式**：

1. `content_list.json`：数组顺序即为阅读顺序
2. `middle.json`：`para_blocks` 数组顺序 + 块内 `index` 字段
3. `model.json`（pipeline）：`index` 字段
4. `layout.pdf`：检测框右上角数字

### 5.3 精准提取场景与字段映射

#### 5.3.1 文本 / 标题精准定位

| 需求 | 数据源 | 关键字段 |
|------|--------|----------|
| 文本内容 | `content_list.json` | `type=text` → `text` |
| 标题层级 | `content_list.json` | `type=text` → `text_level` |
| 标题结构化 | `content_list_v2.json` | `type=title` → `content.level`, `content.title_content` |
| 最细粒度文本 | `middle.json` | `para_blocks` → `lines` → `spans` → `content` |
| 页码 + 位置 | 通用 | `page_idx` + `bbox` |

#### 5.3.2 表格精准提取

| 需求 | 数据源 | 关键字段 |
|------|--------|----------|
| HTML 表格结构 | `content_list.json` | `type=table` → `table_body`（HTML 字符串，可直接解析 DOM） |
| 表格截图 | `content_list.json` | `type=table` → `img_path` |
| 表格标题 / 脚注 | `content_list.json` | `table_caption[]`, `table_footnote[]` |
| 表格空间位置 | 通用 | `bbox` + `page_idx` |
| 表格内部单元格 | `middle.json` | `tables` → 二级块 `table_body` → spans（含单元格级 bbox） |

> **推荐路径**：先用 `table_body` HTML 解析获取单元格数值，用 `bbox` 关联回 PDF 页面位置做可视化或校验。

#### 5.3.3 公式精准提取

| 需求 | 数据源 | 关键字段 |
|------|--------|----------|
| LaTeX 字符串 | `content_list.json` | `type=equation` → `text`（`text_format: "latex"`） |
| 公式截图 | `content_list.json` | `type=equation` → `img_path` |
| 行内公式 | `middle.json` | span `type=inline_equation` → `content` |
| 行间公式 | `content_list_v2.json` | `type=equation_interline` → `content.math_content` |

#### 5.3.4 图片 / 图表精准定位

| 需求 | 数据源 | 关键字段 |
|------|--------|----------|
| 图片文件 | `content_list.json` | `type=image` → `img_path` |
| 图片描述 | `content_list.json` | `image_caption[]`, `image_footnote[]` |
| 图表数据文本 | `content_list.json` | `type=chart` → `content`（Markdown 表格） |
| 空间位置 | 通用 | `bbox` + `page_idx` |
| 印章识别 | `content_list.json` | `type=image`, `sub_type: "seal"` |

#### 5.3.5 代码 / 算法块

| 需求 | 数据源 | 关键字段 |
|------|--------|----------|
| 代码正文 | `content_list.json` | `type=code`, `sub_type: "code"` → `code_body` |
| 算法伪代码 | `content_list.json` | `type=code`, `sub_type: "algorithm"` → `code_body` |
| 结构化代码 | `content_list_v2.json` | `type=code` / `type=algorithm` → `content.*_content` |

### 5.4 布局信息消费建议（本项目）

```
精准解析 API (vlm)
    ↓ 下载 Zip
    ├── content_list_v2.json  ← 主消费：按页 + type + bbox 结构化块
    ├── content_list.json     ← 辅助：table_body HTML、equation LaTeX
    ├── middle.json           ← 深度：span 级定位、page_size 坐标转换
    ├── full.md               ← RAG 切块
    └── images/               ← 多模态引用
```

---

## 6. MVP 测试规范

### 6.1 MVP 目标

验证 MinerU 云端精准解析 API 对项目典型文档（PDF / DOCX）的解析能力，确认：

1. 任务提交 → 轮询 → Zip 下载链路通畅
2. `full.md` 文本质量满足 RAG 切块要求
3. `content_list_v2.json` 结构化块与 bbox 可用于后续精准抽取
4. 表格 `table_body`、公式 LaTeX 可正确解析

### 6.2 前置条件

| 项目 | 是否必须 | 说明 |
|------|---------|------|
| MinerU 账号 | ✅ | 在 [mineru.net](https://mineru.net) 注册 |
| API Token | ✅ | API 管理页面创建 |
| `.env` 配置文件 | 建议 | 存放 `MINERU_API_TOKEN`，不提交 Git |
| 测试文档 | ✅ | ≤ 200 MB、≤ 200 页，带正确后缀 |
| 网络 | ✅ | 可访问 `https://mineru.net` |

> Agent 轻量 API 无需 Token，但仅输出 Markdown，**不满足本项目 MVP 对布局 JSON 的验证需求**。

### 6.3 必传参数

#### 6.3.1 单文件 URL 解析 — `POST /api/v4/extract/task`

| 参数 | 类型 | 必传 | MVP 推荐值 | 说明 |
|------|------|------|-----------|------|
| `url` | `string` | ✅ | 测试文件公网 URL | 文件 URL，须带正确后缀 |
| `model_version` | `string` | 建议必传 | `"vlm"` | `pipeline` / `vlm` / `MinerU-HTML` |

**请求头必传**：

| Header | 值 |
|--------|-----|
| `Authorization` | `Bearer <MINERU_API_TOKEN>` |
| `Content-Type` | `application/json` |

#### 6.3.2 本地文件上传 — `POST /api/v4/file-urls/batch`

| 参数 | 类型 | 必传 | MVP 推荐值 | 说明 |
|------|------|------|-----------|------|
| `files[].name` | `string` | ✅ | `"test.pdf"` | 文件名，**必须**带正确后缀 |
| `model_version` | `string` | 建议必传 | `"vlm"` | 同单文件 |

上传流程：`POST` 申请签名 URL → `PUT` 文件到 `file_urls[]` → 自动提交 → 用 `batch_id` 轮询。

#### 6.3.3 MVP 可选参数（建议保持默认）

| 参数 | 默认值 | MVP 是否调整 | 说明 |
|------|--------|-------------|------|
| `enable_formula` | `true` | 否 | 公式识别 |
| `enable_table` | `true` | 否 | 表格识别 |
| `language` | `"ch"` | 否 | 文档语言 |
| `is_ocr` | `false` | 扫描件时改 `true` | OCR 开关 |
| `extra_formats` | 无 | 否 | 默认已含 md + json |
| `page_ranges` | 全部 | 否 | 页码范围 |
| `data_id` | 无 | 可选 | 业务标识，便于追踪 |
| `callback` + `seed` | 无 | 否 | MVP 用轮询即可 |

### 6.4 必检响应字段

#### 6.4.1 提交响应

| 字段 | 说明 | 必检 |
|------|------|------|
| `code` | `0` = 成功 | ✅ |
| `data.task_id` | 任务 ID，用于轮询 | ✅ |
| `msg` | 处理信息 | ✅ |

#### 6.4.2 轮询响应

| 字段 | 说明 | 必检 |
|------|------|------|
| `data.state` | 任务状态 | ✅ |
| `data.full_zip_url` | Zip 下载链接（`state=done` 时） | ✅ |
| `data.err_msg` | 失败原因（`state=failed` 时） | ✅ |
| `data.extract_progress.extracted_pages` | 已解析页数（`state=running` 时） | 可选 |
| `data.extract_progress.total_pages` | 总页数（`state=running` 时） | 可选 |

#### 6.4.3 Zip 包内必检文件

| 文件 | 必检 | 验证内容 |
|------|------|---------|
| `full.md` | ✅ | 非空、结构完整、中文/公式/表格可读 |
| `{name}_content_list.json` | ✅ | 数组非空、含 `type`/`page_idx`/`bbox` |
| `{name}_content_list_v2.json` | ✅ | 按页分组、块结构正确 |
| `{name}_middle.json` | ✅ | 含 `pdf_info`、`_backend`、`_version_name` |
| `images/` | 视文档 | 含图片/表格/公式时应有资源 |

### 6.5 MVP 环境变量模板

```bash
# .env（加入 .gitignore，勿提交）
MINERU_API_TOKEN=your_token_here

# 可选
MINERU_MODEL_VERSION=vlm
MINERU_DEFAULT_LANGUAGE=ch
MINERU_POLL_INTERVAL_SEC=3
MINERU_POLL_TIMEOUT_SEC=300
```

```bash
# .env.example（可提交，不含真实 Token）
MINERU_API_TOKEN=
MINERU_MODEL_VERSION=vlm
MINERU_DEFAULT_LANGUAGE=ch
MINERU_POLL_INTERVAL_SEC=3
MINERU_POLL_TIMEOUT_SEC=300
```

### 6.6 MVP 测试流程

**推荐：使用项目内置脚本**（`mineru-mvp/`）

```
1. cd mineru-mvp && 配置 .env 中 MINERU_API_TOKEN
2. python run_mvp.py --ensure-sample
3. 观察 batch_id、轮询状态、校验 PASS/FAIL
4. 检查 output/sample/ 下文件（详见 v1.0 文档 §7）
```

**备选：URL 单文件模式**

```
1. 配置 MINERU_API_TOKEN
2. 准备测试 PDF（官方 demo：https://cdn-mineru.openxlab.org.cn/demo/example.pdf）
3. POST /api/v4/extract/task  body: { "url": "...", "model_version": "vlm" }
4. 轮询 GET /api/v4/extract/task/{task_id}，间隔 3s，超时 300s
5. state=done → 下载 full_zip_url → 解压校验
```

### 6.7 常见错误码

| 错误码 | 说明 | MVP 应对 |
|--------|------|---------|
| `A0202` | Token 错误 | 检查 Bearer 前缀与 Token 值 |
| `A0211` | Token 过期 | 重新创建 Token |
| `-60002` | 文件格式检测失败 | 确认文件名后缀正确 |
| `-60005` | 文件超限 200MB | 拆分或压缩 |
| `-60006` | 页数超限 200 页 | 用 `page_ranges` 拆分 |
| `-60010` | 解析失败 | 换文件重试或联系支持 |
| `-60015` | Office 转换失败 | 手动转 PDF 后重试 |

---

## 7. 附录：参数与文件速查

### 7.1 请求参数完整列表

| 参数 | 类型 | 默认 | 适用接口 | 说明 |
|------|------|------|---------|------|
| `url` | `string` | — | 单文件 URL | 文件 URL |
| `files[].name` | `string` | — | 批量上传 | 文件名 |
| `files[].url` | `string` | — | URL 批量 | 文件 URL |
| `model_version` | `string` | `pipeline` | 全部 | `pipeline` / `vlm` / `MinerU-HTML` |
| `is_ocr` | `bool` | `false` | 全部 | OCR 开关 |
| `enable_formula` | `bool` | `true` | 全部 | 公式识别 |
| `enable_table` | `bool` | `true` | 全部 | 表格识别 |
| `language` | `string` | `ch` | 全部 | 文档语言 |
| `data_id` | `string` | — | 全部 | 业务数据 ID（≤128 字符） |
| `page_ranges` | `string` | 全部 | 全部 | 页码范围，如 `"2,4-6"` |
| `extra_formats` | `[string]` | — | 全部 | `docx` / `html` / `latex` |
| `callback` | `string` | — | 全部 | 回调 URL |
| `seed` | `string` | — | 全部 | 回调签名（用 callback 时必传） |
| `no_cache` | `bool` | `false` | URL 模式 | 绕过 URL 缓存 |
| `cache_tolerance` | `int` | `900` | URL 模式 | 缓存容忍秒数 |

### 7.2 输出文件速查

| 文件 | 格式 | 坐标系 | 粒度 | 推荐用途 |
|------|------|--------|------|---------|
| `full.md` | Markdown | — | 文档级 | RAG 切块 |
| `content_list.json` | JSON 数组 | 0–1000 | 块级 | 内容提取 + bbox |
| `content_list_v2.json` | JSON 二维数组 | 0–1000 | 块级（按页） | 结构化预处理 |
| `middle.json` | JSON 对象 | 绝对像素 | span 级 | 深度开发 |
| `model.json` | JSON | 绝对像素 / 0–1 | 检测框级 | 模型调试 |
| `layout.pdf` | PDF | — | 页级 | 布局质检 |
| `images/*` | 图片 | — | — | 多模态资源 |

### 7.3 与 LangExtract 的衔接

| MinerU 输出 | LangExtract 输入 | 转换方式 |
|------------|-----------------|----------|
| `full.md` | `text_or_documents: str` | 直接传入 Markdown 文本 |
| `content_list_v2.json` | `Document(text=...)` | 按块拼接或逐块抽取 |
| `content_list.json` → `table_body` | 外部表格解析 | HTML → 结构化数值 |
| `bbox` + `page_idx` | LangExtract 不支持 | 保留在元数据中供 GraphRAG 引用 |

> LangExtract 仅接受 UTF-8 纯文本，PDF/DOCX 等二进制格式**必须**经 MinerU 预处理后传入。布局信息（bbox）需在 MinerU → LangExtract 之间的适配层中自行保留。

---

**参考链接**

- MinerU 云端 API 文档：https://mineru.net/apiManage/docs
- MinerU 输出文件格式：https://opendatalab.github.io/MinerU/zh/reference/output_files/
- MinerU 项目主页：https://mineru.net/
- LangExtract 规范（本项目）：`docs/langextract-pipeline-specification.md`
