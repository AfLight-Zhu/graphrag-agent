# 多模态 RAG Web 系统原型设计规划 v1.0

> **版本**：v1.0  
> **角色定位**：资深前端产品设计师 × 工程可落地规划  
> **依据文档**：[后端 API 规范 v1.0](./multimodal-rag-backend-api-specification-v1.0.md) / [Agentic-RAG v1.0](./agentic-rag-pipeline-specification-v1.0.md) / [BridgePipeline v1.0](./bridge-pipeline-specification-v1.0.md)  
> **现有参考**：`bridge_src/web/index.html`（Indexing + KG 可视化 MVP）  
> **目标**：可正常运行的 Web 原型 —— 多模态上传 → 索引进度 → 图谱探索 → Agentic 问答 → 引文溯源  
> **最后更新**：2026-07-09

---

## 目录

1. [产品定位与用户场景](#1-产品定位与用户场景)
2. [前端系统整体架构](#2-前端系统整体架构)
3. [设计系统与 UI 风格](#3-设计系统与-ui-风格)
4. [整体布局与信息架构](#4-整体布局与信息架构)
5. [响应式适配方案](#5-响应式适配方案)
6. [完整页面清单](#6-完整页面清单)
7. [核心交互逻辑](#7-核心交互逻辑)
8. [关键组件与数据绑定](#8-关键组件与数据绑定)
9. [技术选型与工程结构](#9-技术选型与工程结构)
10. [原型分期与验收标准](#10-原型分期与验收标准)

---

## 1. 产品定位与用户场景

### 1.1 产品一句话

**GraphRAG Studio** —— 面向知识工作者的多模态文档智能工作台：上传任意办公文档，自动构建知识图谱，并用 Agent 进行可溯源问答。

### 1.2 核心价值主张

| 价值 | 后端能力支撑 | 前端呈现 |
|------|-------------|----------|
| **多模态摄入** | MinerU 支持 PDF/Office/图片/HTML | 统一上传区 + 格式徽章 |
| **透明索引** | Indexing SSE 16 类事件 | 步骤条 + 实时日志 + 实体流 |
| **图谱可探索** | nodes/edges/extractions API | 力导向图 + 实体面板 |
| **可信问答** | Agentic-RAG + rag_response | 对话 + 引文卡片 + PDF 高亮 |
| **版面溯源** | citations[].block.bbox_norm | 原文预览 + bbox  overlay |

### 1.3 目标用户

|  persona | 典型任务 | 关键页面 |
|----------|----------|----------|
| **知识工程师** | 上传技术文档、检查抽取质量 | 上传页、索引详情、实体列表 |
| **业务分析师** | 对文档内容提问、核对引文 | 文档工作台 · 问答 Tab |
| **研发/运维** | 监控系统与 Pipeline 健康 | 系统状态、任务列表 |

### 1.4 用户旅程（Happy Path）

```
上传 report.pdf
  → 观看 Indexing 进度（~18s）
  → 浏览知识图谱（9 节点）
  → 提问「GraphRAG 使用了什么解析组件？」
  → 点击引文 [1] → PDF 对应段落高亮
  → 继续追问 / 切换文档
```

---

## 2. 前端系统整体架构

### 2.1 逻辑架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         GraphRAG Studio (Web)                            │
├─────────────────────────────────────────────────────────────────────────┤
│  Presentation Layer                                                      │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │
│  │ App Shell│ │ Documents│ │ Workspace│ │  Chat    │ │  Admin   │   │
│  │ 布局/导航 │ │ 列表/上传 │ │ 图谱/原文 │ │ Agentic  │ │ 健康/设置 │   │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘   │
├───────┴────────────┴────────────┴────────────┴────────────┴───────────┤
│  State & Data Layer                                                      │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐    │
│  │ Document Store  │  │ Index Job Store │  │  Chat Store     │    │
│  │ (TanStack Query)│  │ + SSE Manager   │  │ + Stream Parser │    │
│  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘    │
├───────────┴────────────────────┴────────────────────┴───────────────┤
│  API Client Layer                                                        │
│  REST (/api/v1/*)  │  SSE (index/events, query/stream)  │  Error Handler │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │ HTTPS
                                    ▼
                         FastAPI Backend (:8780)
```

### 2.2 模块职责

| 模块 | 职责 | 主要 API |
|------|------|----------|
| **api-client** | 统一请求、错误码映射、类型安全 | 全部 `/api/v1/*` |
| **sse-manager** | Indexing / Query 双 SSE 连接生命周期 | `events`, `query/stream` |
| **document-store** | 文档列表、当前文档上下文 | `GET/POST documents` |
| **index-store** | Job 状态、步骤映射、日志缓冲 | `index/jobs/*` |
| **kg-viewer** | vis-network / Cytoscape 图谱渲染 | `kg/nodes`, `kg/edges` |
| **citation-viewer** | bbox 归一化 → 像素 overlay | `blocks`, rag_response.citations |
| **chat-engine** | 消息列表、流式 token、引文解析 | `POST query`, `query/stream` |

### 2.3 运行时数据流

```mermaid
sequenceDiagram
    participant U as User
    participant UI as React UI
    participant Store as TanStack Query
    participant SSE as SSE Manager
    participant API as Backend :8780

    U->>UI: 拖拽上传 PDF
    UI->>API: POST /api/v1/documents (multipart)
    API-->>UI: 202 { document_id, job_id }
    UI->>SSE: connect /index/jobs/{id}/events
    loop Indexing
        SSE-->>UI: extraction / kg_done / ...
        UI->>UI: 更新步骤条 + 实体流 + 日志
    end
    SSE-->>UI: completed
    UI->>API: GET /index/jobs/{id}/result
    API-->>UI: nodes, edges, extractions
    UI->>UI: 渲染图谱 + 跳转工作台

    U->>UI: 输入问题
    UI->>API: POST /api/v1/query (或 stream)
    API-->>UI: rag_response + citations
    UI->>UI: 渲染答案 + 引文 chip
    U->>UI: 点击引文 [1]
    UI->>UI: PDF 预览区 bbox 高亮
```

---

## 3. 设计系统与 UI 风格

### 3.1 设计风格定义

延续并升级现有 `bridge_src/web/index.html` 的 **深色专业工具风（Dark Pro Tool）**，向 **「知识工作台」** 演进：

| 维度 | 定义 |
|------|------|
| **气质** | 专业、可信、数据密集但不压迫；偏 Linear / Vercel Dashboard / Notion AI 深色模式 |
| **密度** | 中等偏高 —— 工程师可一屏看到日志 + 图谱 + 问答 |
| **动效** | 轻量：步骤点亮、实体卡片 fade-in、SSE token 打字机；避免大面积动画 |
| **图标** | Lucide Icons（线性、24px 基准） |
| **字体** | 中文：`"PingFang SC"`, `"Microsoft YaHei"`, system-ui；英文/代码：Inter + JetBrains Mono |

### 3.2 色彩 Token（Design Tokens）

```css
/* 基础 */
--color-bg-base:        #0b1020;   /* 页面背景 */
--color-bg-elevated:    #141b2d;   /* 卡片/面板 */
--color-bg-overlay:     #1a2540;   /* 图谱区渐变 */
--color-border:         #243049;
--color-border-focus:   #4f8cff;

/* 文本 */
--color-text-primary:   #e8edf7;
--color-text-secondary: #8b9bb8;
--color-text-muted:     #5c6b85;

/* 品牌与状态 */
--color-accent:         #4f8cff;   /* 主操作 */
--color-accent-hover:   #6ba0ff;
--color-success:        #3ecf8e;
--color-warning:        #f5a623;
--color-error:          #ff6b6b;

/* KG 实体类型（与现有 Web 一致） */
--color-entity-component:     #4f8cff;
--color-entity-concept:       #9b59b6;
--color-entity-configuration: #f5a623;
--color-entity-format:        #3ecf8e;
--color-entity-relationship:  #ff6b6b;

/* 引文高亮 */
--color-citation-bg:    rgba(79, 140, 255, 0.25);
--color-citation-border:#4f8cff;
```

### 3.3 圆角、间距、阴影

| Token | 值 | 用途 |
|-------|-----|------|
| `--radius-sm` | 6px | 按钮、Tag |
| `--radius-md` | 10px | 输入框、卡片内块 |
| `--radius-lg` | 12px | 面板、Modal |
| `--space-unit` | 4px | 间距基准（4/8/12/16/24/32） |
| `--shadow-panel` | `0 4px 24px rgba(0,0,0,0.35)` | 浮层、Drawer |

### 3.4 组件风格要点

| 组件 | 风格 |
|------|------|
| **Primary Button** | 实心 `#4f8cff`，圆角 8px，hover 提亮 |
| **Upload Zone** | 虚线边框 2px，dragover 时 accent 发光（沿用现有） |
| **Step Indicator** | 圆点 + 连接线；active 脉冲、done 绿色 |
| **Entity Tag** | 左侧色条 + 类型 uppercase 小字 |
| **Citation Chip** | `[1]` 上标样式，hover 显示 preview tooltip |
| **Chat Bubble** | 用户右对齐浅蓝底；助手左对齐 panel 底 + 引文区 |
| **Graph Node** | 按 label 着色，hover 显示 properties tooltip |
| **Toast** | 右上角堆叠，success/error 色条 |

---

## 4. 整体布局与信息架构

### 4.1 应用壳（App Shell）

```
┌──────────────────────────────────────────────────────────────────────────┐
│  [Logo] GraphRAG Studio          [文档库] [上传]          [状态●] [设置]  │  ← Top Bar (56px)
├────────────┬─────────────────────────────────────────────────────────────┤
│            │                                                             │
│  Sidebar   │                    Main Content Area                        │
│  (240px)   │                                                             │
│            │                                                             │
│ · 全部文档  │                                                             │
│ · 最近索引  │                                                             │
│ · 系统状态  │                                                             │
│            │                                                             │
│ ─────────  │                                                             │
│ 文档列表    │                                                             │
│ ┌────────┐ │                                                             │
│ │📄 sample│ │                                                             │
│ │ indexed │ │                                                             │
│ └────────┘ │                                                             │
│            │                                                             │
└────────────┴─────────────────────────────────────────────────────────────┘
```

**Top Bar**：全局品牌、快捷上传、后端健康指示（`GET /health` 绿/红点）。

**Sidebar**：文档导航；选中项高亮，驱动 Main 区域 `document_id` 上下文。

**Main**：按路由渲染页面（见 §6）。

### 4.2 文档工作台（核心页面布局）

Indexing 完成后进入的 **三栏工作台**，是产品核心：

```
┌──────────────────────────────────────────────────────────────────────────┐
│  📄 report_2026.pdf  ·  indexed  ·  9 nodes  ·  8 blocks    [重新索引]   │
├──────────────────┬─────────────────────────────┬───────────────────────────┤
│   Left Panel     │      Center Panel           │     Right Panel           │
│   (320px)        │      (flex 1)               │     (380px)               │
│                  │                             │                           │
│  [Tab: 流程]      │  [Tab: 图谱 | 原文预览]      │  [Tab: 问答 | 实体]        │
│  · 步骤条         │                             │                           │
│  · SSE 日志       │   ┌─────────────────────┐   │   Chat Input              │
│  · 实体流         │   │  vis-network 图谱    │   │   ─────────────         │
│                  │   │  或 PDF+ bbox overlay │   │   Message List          │
│  [Tab: 实体列表]  │   └─────────────────────┘   │   Citations Panel       │
│                  │                             │                           │
└──────────────────┴─────────────────────────────┴───────────────────────────┘
```

| 区域 | 默认 Tab | 作用 |
|------|----------|------|
| **Left** | 流程 | Indexing 复盘；新上传时实时 SSE |
| **Center** | 图谱 | KG 探索；问答引文联动高亮节点 |
| **Right** | 问答 | Agentic-RAG 主交互区 |

**联动规则**：
- 点击图谱节点 → 右侧展示实体详情 + 推荐问题
- 点击问答引文 `[n]` → Center 切到「原文预览」并绘制 bbox
- 点击实体流条目 → 图谱 focusNode

### 4.3 信息架构（IA）

```
GraphRAG Studio
├── 首页 / 文档库          /documents
├── 上传 & 索引            /upload
├── 文档工作台             /documents/:id
│   ├── 索引（子状态）      ?tab=pipeline
│   ├── 知识图谱           ?tab=graph
│   ├── 原文预览           ?tab=source
│   └── 智能问答           ?tab=chat
├── 索引任务详情           /jobs/:jobId
└── 系统设置               /settings
```

---

## 5. 响应式适配方案

### 5.1 断点定义

| 断点 | 宽度 | 设备 | 布局策略 |
|------|------|------|----------|
| **xs** | < 640px | 手机 | 单栏堆叠；Sidebar 变 Drawer |
| **sm** | 640–1024px | 平板 | 双栏：Sidebar 可折叠 + Main |
| **md** | 1024–1280px | 小桌面 | 工作台：Left + Center（Right 变 Bottom Sheet） |
| **lg** | 1280–1536px | 标准桌面 | 完整三栏工作台 |
| **xl** | ≥ 1536px | 宽屏 | 三栏加宽；图谱区最大化 |

### 5.2 各断点布局行为

#### 手机（xs）

```
┌─────────────────────┐
│ Top Bar + ☰ Menu    │
├─────────────────────┤
│                     │
│   Main (100%)       │
│   底部 Tab Bar:      │
│   [图谱][原文][问答]  │
│                     │
└─────────────────────┘
```

- Sidebar → 全屏 Drawer
- 工作台三栏 → **底部 Tab 切换**（一次只显示一栏）
- 图谱：全宽，简化 legend
- 问答：全屏聊天；引文点击 → 全屏原文预览 Modal

#### 平板（sm）

- Sidebar 默认折叠为 64px 图标栏
- 工作台：Left（280px）+ Center/Right **Tab 切换**

#### 桌面（lg+）

- 完整三栏常驻
- Right Panel 宽度可拖拽调整（280–480px）

### 5.3 触控与交互适配

| 场景 | 桌面 | 移动端 |
|------|------|--------|
| 上传 | 拖拽 + 点击 | 仅点击（系统文件选择器） |
| 图谱 | 滚轮缩放、拖拽 | 双指缩放、单指平移 |
| 引文高亮 | Hover preview | 长按 preview |
| SSE 日志 | 侧边滚动 | 默认可折叠，仅显示最近 5 条 |

### 5.4 最小支持分辨率

- **推荐**：1280 × 720 及以上（完整体验）
- **最低**：375 × 667（iPhone SE，只读 + 问答，图谱简化为列表）

---

## 6. 完整页面清单

### 6.1 页面总表

| # | 页面 | 路由 | 优先级 | 说明 |
|---|------|------|--------|------|
| P01 | 文档库首页 | `/` 或 `/documents` | P0 | 文档卡片列表 + 空状态引导上传 |
| P02 | 上传与索引 | `/upload` | P0 | 多格式上传 + 实时 Indexing |
| P03 | 文档工作台 | `/documents/:documentId` | P0 | 三栏核心工作台 |
| P04 | 索引任务详情 | `/jobs/:jobId` | P1 | Job 级日志/结果（可从工作台跳入） |
| P05 | 系统设置 | `/settings` | P2 | API 地址、健康检查、关于 |
| P06 | 404 / 错误页 | `*` | P1 | 友好错误 + 返回文档库 |

### 6.2 页面详细说明

#### P01 文档库首页

**目的**：管理所有已上传文档，快速进入工作台。

**数据**：`GET /api/v1/documents?limit=20&offset=0`

**区块**：
- Hero 区：一句话价值 + 「上传文档」主按钮
- 文档卡片 Grid：文件名、格式图标、status badge、node_count、created_at
- 空状态：插图 + 「支持 PDF / Word / Excel / 图片 / HTML」

**卡片 status 映射**：

| status | Badge | 颜色 |
|--------|-------|------|
| `pending` | 等待中 | muted |
| `running` | 索引中 | accent + spinner |
| `indexed` | 已索引 | success |
| `failed` | 失败 | error |

---

#### P02 上传与索引

**目的**：多模态上传 + 全程 SSE 可视化（现有 Web 的升级版）。

**API**：
- `POST /api/v1/documents`（multipart）
- `GET /api/v1/index/jobs/{job_id}/events`（SSE）

**布局**（桌面双栏，沿用现有 MVP 结构）：

```
┌─────────────────────┬──────────────────────────────┐
│ 上传区 + 格式说明    │  步骤条 + 进度环              │
│ 高级选项（折叠）     │  实时日志                     │
│ · language          │  实体抽取流（extraction 事件）  │
│ · is_ocr            │                              │
│ · enable_table      │  [索引完成后 → 进入工作台]    │
└─────────────────────┴──────────────────────────────┘
```

**支持格式展示**（来自 MinerU 规范）：

| 图标 | 格式 |
|------|------|
| 📄 | PDF |
| 📝 | Word (.doc/.docx) |
| 📊 | Excel (.xls/.xlsx) |
| 📽 | PowerPoint (.ppt/.pptx) |
| 🖼 | 图片 (.png/.jpg/...) |
| 🌐 | HTML（自动 MinerU-HTML） |

**步骤条映射 SSE**：

| UI 步骤 | SSE 事件 |
|---------|----------|
| MinerU 解析 | `mineru_started` → `mineru_done` |
| Bridge 适配 | `bridge_adapt_started` → `bridge_adapt_done` |
| LangExtract | `langextract_started` → `langextract_done` |
| KG 构建 | `kg_build_started` → `kg_done` |
| 查询索引 | `kg_index_ready` |
| 完成 | `completed` |

---

#### P03 文档工作台（核心）

**目的**：索引完成后的 **图谱探索 + 原文溯源 + Agentic 问答** 统一界面。

**Query 参数**：`?tab=graph|source|chat|pipeline`

**子视图**：

| Tab | 数据源 | 核心 UI |
|-----|--------|---------|
| **pipeline** | `GET index/jobs/{id}/result` | 步骤复盘、统计卡片 |
| **graph** | `nodes`, `edges` | vis-network + legend + 节点详情 Drawer |
| **source** | `GET content/markdown`, `GET blocks` | 分页原文 + bbox overlay 层 |
| **chat** | `POST query` / stream | 消息流 + citations + retrieval_trace |

**顶部 Document Header**：
- 文件名、格式、document_id（可复制）
- stats：nodes / blocks / edges
- 操作：重新索引、下载原文件、删除（v1.1）

---

#### P04 索引任务详情

**目的**：调试与审计；展示完整 `result.json` 结构。

**区块**：Job 元信息、stats 表格、extractions 表格、原始 JSON 折叠面板。

---

#### P05 系统设置

**目的**：配置 `API_BASE_URL`（默认 `http://127.0.0.1:8780`）、展示 health checks。

---

### 6.3 全局 UI 状态

| 状态 | 触发 | UI 表现 |
|------|------|---------|
| `loading` | API 请求中 | Skeleton / Spinner |
| `indexing` | SSE 未 completed | 步骤条 active + 禁用问答 |
| `ready` | status=indexed | 全功能可用 |
| `error` | SSE error / API 4xx/5xx | Toast + 内联错误 + 重试 |
| `offline` | health 失败 | Top Bar 红点 + 降级只读 |

---

## 7. 核心交互逻辑

### 7.1 流程一：多模态上传与索引

```
[用户] 选择/拖拽文件
    ↓
[前端] 校验扩展名 + 大小（≤200MB）
    ↓ 失败 → Toast UNSUPPORTED_FORMAT / FILE_TOO_LARGE
[前端] POST /api/v1/documents (FormData: file, language, ...)
    ↓ 202
[前端] 保存 document_id, job_id；跳转 /upload?job={job_id} 或就地展示
[前端] EventSource → /index/jobs/{job_id}/events
    ↓
[SSE] uploaded → 显示文件名、大小
[SSE] mineru_started → 步骤1 active，日志追加
[SSE] extraction (×N) → 实体卡片逐条 fade-in（复用现有 addExtraction）
[SSE] kg_done → 更新 stats
[SSE] completed → 步骤全 done，status=完成
    ↓
[前端] GET /index/jobs/{job_id}/result → 缓存 nodes/edges
[前端] 显示 CTA「进入工作台」→ /documents/{document_id}?tab=graph
```

**失败分支**：
- SSE `error` → 步骤条变红，展示 `error.message`，提供「重新索引」
- 网络断开 → SSE 自动重连（最多 3 次），UI 显示「重连中…」

---

### 7.2 流程二：知识图谱探索

```
[进入] /documents/:id?tab=graph
    ↓
[前端] GET /documents/:id/kg/nodes + /kg/edges
    ↓
[渲染] vis-network（沿用现有 renderGraph 逻辑）
    ↓
[用户] 点击节点
    ↓
[UI] 右侧 Drawer：name, label, properties, provenance.char_interval
     若 provenance.block 存在 → 显示「在原文中查看」按钮
    ↓
[用户] 点击「在原文中查看」
    ↓
[UI] tab=source，scroll 到 page_idx，绘制 bbox_norm overlay
```

**图谱空态**：edges=0 时显示提示「当前文档暂无关系边，可通过问答探索实体」。

---

### 7.3 流程三：Agentic 问答（核心差异化）

```
[前置] document.status === 'indexed'
    ↓
[用户] 在 Chat Input 输入问题，Enter 发送
    ↓
[前端] POST /api/v1/query { document_id, question, options: { stream: true } }
    或 EventSource POST /query/stream（fetch + ReadableStream）
    ↓
[流式] retrieval_start → 显示「正在检索 knowledge graph…」
[流式] token → 打字机追加 answer
[流式] citations → 渲染 [1][2] 引文 chips
[流式] done → 完整 rag_response 落库到 messages[]
    ↓
[用户] 点击引文 [1]
    ↓
[UI] 解析 citations[0].block.bbox_norm + page_idx
     tab → source
     在原文预览 Canvas/SVG 层绘制矩形高亮
     若 retrieval_source=entity_search → 同步高亮图谱节点
```

**非流式降级**：stream 不可用时 fallback 到 `POST /query` 一次性返回。

**retrieval_trace 展示**（可折叠）：
- `attempts`：改写次数
- `tools_called`：search_entities / search_blocks 标签

---

### 7.4 流程四：引文 ↔ 原文 bbox 高亮

**坐标换算**（与 Agentic-RAG 规范 §3.3 一致）：

```typescript
function bboxToPixels(
  bboxNorm: [number, number, number, number],  // 0-1000
  pageWidth: number,
  pageHeight: number
) {
  const [x0, y0, x1, y1] = bboxNorm;
  return {
    left:   (x0 / 1000) * pageWidth,
    top:    (y0 / 1000) * pageHeight,
    width:  ((x1 - x0) / 1000) * pageWidth,
    height: ((y1 - y0) / 1000) * pageHeight,
  };
}
```

**原文预览实现路径（原型优先级）**：

| 方案 | 适用 | 原型阶段 |
|------|------|----------|
| **A. Markdown 文本 + 块列表高亮** | 所有格式 | **P0**（实现快，用 blocks API） |
| **B. PDF.js 渲染 + SVG overlay** | PDF | P1 |
| **C. 图片页渲染** | 图片类 | P2 |

P0 原型：按 `page_idx` 分页展示 `blocks[].text`，高亮匹配 block；不依赖 PDF.js。

---

### 7.5 流程五：文档切换与状态保持

```
[用户] Sidebar 点击另一文档
    ↓
[前端] router.push(/documents/{newId}?tab=chat)
[前端] TanStack Query 切换 document 缓存
[前端] Chat Store 按 document_id 隔离 messages（内存，v1.0 不持久化 thread）
```

---

## 8. 关键组件与数据绑定

### 8.1 组件树（P0 原型）

```
App
├── AppShell
│   ├── TopBar
│   │   ├── Logo
│   │   ├── HealthIndicator        ← GET /health
│   │   └── UploadButton
│   ├── Sidebar
│   │   └── DocumentListItem[]     ← GET /documents
│   └── Outlet
│
├── DocumentLibraryPage            P01
│   ├── EmptyState
│   └── DocumentCard[]
│
├── UploadPage                     P02
│   ├── MultiFormatUploadZone      ← POST /documents
│   ├── IndexStepIndicator         ← SSE type 映射
│   ├── EventLogPanel
│   └── ExtractionStream           ← SSE extraction
│
├── DocumentWorkspacePage          P03
│   ├── DocumentHeader
│   ├── WorkspaceLeftPanel
│   │   ├── PipelineTab
│   │   └── EntityListTab          ← GET /extractions
│   ├── WorkspaceCenterPanel
│   │   ├── KnowledgeGraphView     ← vis-network
│   │   └── SourcePreviewView      ← GET /blocks
│   └── WorkspaceRightPanel
│       ├── ChatPanel
│       │   ├── MessageList
│       │   ├── CitationChips      ← rag_response.citations
│       │   └── ChatInput          ← POST /query
│       └── EntityDetailDrawer
│
└── SettingsPage                   P05
```

### 8.2 API → UI 字段映射表

| API 字段 | UI 组件 | 展示方式 |
|----------|---------|----------|
| `Document.status` | DocumentCard badge | 颜色编码 |
| `IndexJob.stats.node_count` | DocumentHeader stats | 数字 |
| `extraction.extraction_class` | ExtractionStream item | 左侧色条 |
| `extraction.extraction_text` | ExtractionStream item | 加粗标题 |
| `extraction.attributes` | ExtractionStream item | 灰色 JSON |
| `KGNode.label` | Graph node color | LABEL_COLORS |
| `KGNode.provenance.block` | SourcePreview highlight | SVG rect |
| `rag_response.answer` | ChatBubble markdown | 简易 MD 渲染 |
| `rag_response.citations[]` | CitationChips | [1][2] 可点击 |
| `citation.block.bbox_norm` | SourcePreview overlay | 半透明矩形 |
| `retrieval_trace.tools_called` | TracePanel tags | 小 Tag |

### 8.3 SSE 事件 → UI 动作映射

| SSE type | UI 动作 |
|----------|---------|
| `uploaded` | Toast「上传成功」；显示文件信息 |
| `mineru_log` | 追加日志行（muted 色） |
| `extraction` | `addExtraction()` + 图谱预加载计数 |
| `kg_done` | 更新 Header stats |
| `completed` | 启用「进入工作台」；关闭 SSE |
| `error` | 全局 error 态；Toast |
| `stream_end` | 关闭 EventSource |

---

## 9. 技术选型与工程结构

### 9.1 推荐技术栈（可运行原型）

| 层 | 选型 | 理由 |
|----|------|------|
| 框架 | **React 18 + TypeScript** | 生态成熟，与 API 类型生成配合好 |
| 构建 | **Vite 5** | 快速 HMR，原型迭代快 |
| 路由 | **React Router 6** | 文档工作台 deep link |
| 数据 | **TanStack Query v5** | 文档/Job 缓存、轮询、invalidation |
| UI 基础 | **Tailwind CSS 3** + CSS Variables | 快速实现 Design Tokens |
| 组件 | **Radix UI**（Dialog/Tabs/Tooltip） | 无障碍、可定制深色主题 |
| 图谱 | **vis-network 9** | 现有 MVP 已验证 |
| Markdown | **react-markdown** | 原文/答案渲染 |
| SSE | 原生 **EventSource** + fetch stream | 对齐后端 v1.0 |

> **渐进策略**：Phase 0 可继续用增强版单页 HTML（如现有 `index.html`）验证 API；Phase 1 迁移至 React 工程。

### 9.2 建议工程目录

```
GraphRAG-Agent/
└── frontend/                        # 【新建】
    ├── index.html
    ├── vite.config.ts
    ├── tailwind.config.ts
    ├── package.json
    └── src/
        ├── main.tsx
        ├── app/
        │   ├── router.tsx
        │   └── AppShell.tsx
        ├── pages/
        │   ├── DocumentLibraryPage.tsx
        │   ├── UploadPage.tsx
        │   ├── DocumentWorkspacePage.tsx
        │   └── SettingsPage.tsx
        ├── features/
        │   ├── upload/
        │   ├── indexing/
        │   ├── graph/
        │   ├── source/
        │   └── chat/
        ├── components/ui/           # Button, Badge, Panel, ...
        ├── api/
        │   ├── client.ts
        │   ├── documents.ts
        │   ├── indexJobs.ts
        │   └── query.ts
        ├── hooks/
        │   ├── useIndexSSE.ts
        │   └── useQueryStream.ts
        ├── stores/
        ├── types/                   # 对齐后端 Schema
        │   ├── document.ts
        │   ├── extraction.ts
        │   ├── kg.ts
        │   └── ragResponse.ts
        └── styles/
            └── tokens.css
```

### 9.3 与后端联调配置

```typescript
// vite.config.ts
export default defineConfig({
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8780',
        changeOrigin: true,
      },
    },
  },
});
```

开发时前端 `localhost:5173`，API 代理至后端 `8780`。

---

## 10. 原型分期与验收标准

### 10.1 Phase 0 — 单页增强（1–3 天）

**范围**：在 `bridge_src/web/index.html` 基础上扩展

- [ ] 上传区支持多格式 accept 列表
- [ ] 对接 `/api/v1/documents`（或过渡期 `/api/pipeline/upload`）
- [ ] 保留 SSE + 图谱 + 实体流

**验收**：PDF 上传 → 图谱展示（与现网一致）

---

### 10.2 Phase 1 — React 核心工作台（1–2 周）

**范围**：P01 + P02 + P03（graph + chat tab）

- [ ] 文档库列表
- [ ] 多格式上传 + Indexing SSE
- [ ] 图谱探索
- [ ] Agentic 问答（非流式 `POST /query`）
- [ ] 引文 → blocks 文本高亮（P0 方案 A）

**验收**：
1. 上传 sample.pdf → 18s 内进入工作台
2. 提问「GraphRAG 使用了什么解析组件？」→ 答案含 MinerU
3. 点击引文 → 原文区对应 block 高亮

---

### 10.3 Phase 2 — 体验完善（1 周）

- [ ] 流式问答 SSE
- [ ] 响应式（xs/sm 断点）
- [ ] PDF.js 预览（PDF 专用）
- [ ] retrieval_trace 可视化

---

### 10.4 Phase 3 — 生产就绪（可选）

- [ ] 认证、多租户
- [ ] 对话 thread 持久化
- [ ] 性能：虚拟列表、图谱大数据量优化

---

## 附录 A：页面线框（ASCII）

### A.1 上传页（P02）

```
┌─────────────────────────────────────────────────────────────┐
│ GraphRAG Studio                              ● 系统正常      │
├──────────┬──────────────────────────────────────────────────┤
│ 文档库    │  上传文档                                         │
│          │  ┌─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┐  │
│ + 上传    │  │  📎 拖拽文件到此处，或点击选择               │  │
│          │  │  支持 PDF · Word · Excel · PPT · 图片 · HTML │  │
│ sample   │  └─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┘  │
│ indexed  │  [▶ 高级选项]                                      │
│          │  ● MinerU ──● Bridge ──● LangExtract ──● KG       │
│          │  ┌─ 实时日志 ─────────────────────────────────┐   │
│          │  │ [12:01] mineru_started ...                  │   │
│          │  │ [12:02] extraction: component MinerU        │   │
│          │  └────────────────────────────────────────────┘   │
└──────────┴──────────────────────────────────────────────────┘
```

### A.2 工作台问答区（P03 · chat tab）

```
┌─ 智能问答 ─────────────────────────────────────┐
│ 🤖 GraphRAG 使用了 MinerU 作为文档解析前端…    │
│    引文: [1] MinerU  [2] document parsing…     │
│                                                │
│                              使用了哪些组件？ 👤 │
│ ┌──────────────────────────────────────────┐ │
│ │ 输入问题，基于知识图谱回答…                  │ │
│ └──────────────────────────────────────────┘ │
│                              [发送]  Stream ☑ │
└────────────────────────────────────────────────┘
```

---

## 附录 B：与现有 MVP 的继承关系

| 现有实现 | 原型规划继承 |
|----------|-------------|
| 深色主题 + LABEL_COLORS | Design Tokens §3.2 |
| 双栏 upload + graph | 扩展为三栏工作台 |
| SSE extraction 流 | ExtractionStream 组件 |
| vis-network 渲染 | KnowledgeGraphView |
| 仅 PDF accept | MultiFormatUploadZone |
| 无问答 | ChatPanel + CitationChips（新增） |

---

**关联文档**：
- [multimodal-rag-backend-api-specification-v1.0.md](./multimodal-rag-backend-api-specification-v1.0.md)
- [agentic-rag-pipeline-specification-v1.0.md](./agentic-rag-pipeline-specification-v1.0.md)
- 现有可视化：`bridge_src/web/index.html`

**建议原型入口命名**：`GraphRAG Studio`  
**建议前端工程路径**：`frontend/`  
**建议联调端口**：前端 `5173` → 代理后端 `8780`
