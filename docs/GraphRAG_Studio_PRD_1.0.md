# GraphRAG Studio 产品需求文档（PRD）v1.0

| 属性 | 内容 |
|------|------|
| **文档编号** | GraphRAG_Studio_PRD_1.0 |
| **产品名称** | GraphRAG Studio |
| **版本** | v1.0 |
| **状态** | 草案 · 可评审 |
| **撰写日期** | 2026-07-09 |
| **关联后端规范** | [multimodal-rag-backend-api-specification-v1.0.md](./multimodal-rag-backend-api-specification-v1.0.md) |
| **关联原型设计** | [multimodal-rag-web-prototype-design-v1.0.md](./multimodal-rag-web-prototype-design-v1.0.md) |
| **关联技术规范** | [agentic-rag-pipeline-specification-v1.0.md](./agentic-rag-pipeline-specification-v1.0.md) / [bridge-pipeline-specification-v1.0.md](./bridge-pipeline-specification-v1.0.md) |

---

## 修订记录

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | 产品规划 | 首版 PRD，对齐后端 API v1.0 与 Web 原型设计 v1.0 |

---

## 目录

1. [文档概述](#1-文档概述)
2. [项目核心目标、场景与用户](#2-项目核心目标场景与用户)
3. [业务痛点与产品价值](#3-业务痛点与产品价值)
4. [产品范围说明](#4-产品范围说明)
5. [端到端产品流程](#5-端到端产品流程)
6. [关键页面与模块清单](#6-关键页面与模块清单)
7. [关键节点与核心功能交互逻辑](#7-关键节点与核心功能交互逻辑)
8. [UI/UX 设计规范](#8-uiux-设计规范)
9. [数据与接口依赖](#9-数据与接口依赖)
10. [非功能性需求](#10-非功能性需求)
11. [验收标准与成功指标](#11-验收标准与成功指标)
12. [版本规划与里程碑](#12-版本规划与里程碑)
13. [附录](#13-附录)

---

## 1. 文档概述

### 1.1 文档目的

本文档定义 **GraphRAG Studio** Web 端产品的完整需求，作为产品设计、前端开发、后端联调与测试验收的统一依据。需求严格对齐后端 [multimodal-rag-backend-api-specification-v1.0.md](./multimodal-rag-backend-api-specification-v1.0.md) 中已定义的 REST/SSE 接口与数据契约。

### 1.2 产品定义

**GraphRAG Studio** 是一款面向知识工作者的 **多模态 RAG 文档智能工作台**。用户通过 Web 界面上传 PDF、Office、图片、HTML 等文档，系统自动完成文档解析（MinerU）、知识图谱抽取（LangExtract）、索引构建（BridgePipeline），并基于 LangGraph Agent 提供 **可溯源、可验证** 的智能问答能力。

### 1.3 产品边界

| 包含（v1.0） | 不包含（v1.0） |
|-------------|---------------|
| Web 端多模态上传与 Indexing 可视化 | 用户注册/登录/RBAC |
| 知识图谱探索与实体浏览 | Embedding 向量语义检索 UI |
| Agentic-RAG 单轮/流式问答 | 多租户与权限隔离 |
| 引文溯源与原文块高亮 | 移动端原生 App |
| 文档库管理与系统健康状态 | WebSocket 实时通道 |

---

## 2. 项目核心目标、场景与用户

### 2.1 项目核心目标

| 目标编号 | 目标描述 | 可衡量结果 |
|----------|----------|------------|
| **G1** | 实现 **多模态文档一站式摄入**，降低非 PDF 格式使用门槛 | 支持 ≥6 类文件格式；上传成功率 ≥99%（合法文件） |
| **G2** | 提供 **透明可观测的 Indexing 体验**，使用户理解 AI 处理过程 | Indexing 全程 SSE 可视化；步骤条 + 日志 + 实体流 |
| **G3** | 构建 **可探索的知识图谱视图**，支撑结构化理解 | 索引完成后展示 nodes/edges；节点可点击查看属性与溯源 |
| **G4** | 交付 **可信 Agentic 问答**，答案必须可引证、可回溯 | 问答响应符合 `rag_response` Schema；引文可跳转原文高亮 |
| **G5** | 与后端 API v1.0 **完全契约对齐**，支撑工程化迭代 | 全部 P0 功能对接 `/api/v1/*`；错误码统一处理 |

### 2.2 核心使用场景

#### 场景 S1：技术文档入库与图谱质检

**角色**：知识工程师  
**触发**：拿到一份新的技术 PDF/Word 规范，需要快速了解其中实体与结构。  
**流程**：上传 → 观看 Indexing → 检查抽取实体（component/concept 等）→ 浏览图谱 → 确认质量后分享给团队。  
**成功标准**：≤30s 内看到图谱；实体类型与原文一致；char_interval/bbox 溯源非空率符合 Bridge 规范。

#### 场景 S2：业务文档智能问答

**角色**：业务分析师  
**触发**：需要对已入库报告提问，如「该方案使用了哪些解析组件？」。  
**流程**：进入文档工作台 → 问答 Tab 输入问题 → 阅读 Agent 答案 → 点击引文 [1] 核对原文 → 继续追问。  
**成功标准**：答案包含关键实体名；引文跳转后原文块高亮正确；响应时间 ≤15s（含 LLM）。

#### 场景 S3：扫描件/图片类文档处理

**角色**：知识工程师  
**触发**：上传扫描 PDF 或图片，需要 OCR 解析。  
**流程**：上传时开启「高级选项 → OCR」→ MinerU 解析 → 正常进入图谱与问答。  
**成功标准**：`is_ocr=true` 正确传递至后端；Indexing 不因格式非 PDF 失败。

#### 场景 S4：索引失败排查

**角色**：研发/运维  
**触发**：Indexing Job 失败或 MinerU/LangExtract 异常。  
**流程**：查看任务详情页 SSE 日志 → 定位失败阶段 → 重新索引或检查系统设置中的 health 状态。  
**成功标准**：错误信息可读；提供「重新索引」入口；health 指示器准确反映后端状态。

#### 场景 S5：多文档切换与管理

**角色**：知识工程师 / 业务分析师  
**触发**：同时管理多份已索引文档，需要在不同报告间切换问答。  
**流程**：文档库浏览 → 点击卡片进入工作台 → Sidebar 切换另一文档 → 问答上下文按 document_id 隔离。  
**成功标准**：文档列表实时反映 status；切换后图谱/问答数据正确加载。

### 2.3 面向用户群体

| 用户群体 | 特征 | 核心诉求 | 使用频率 |
|----------|------|----------|----------|
| **知识工程师** | 熟悉 KG/RAG 概念；关注抽取质量与 Pipeline | 透明索引、实体质检、图谱探索 | 高 |
| **业务分析师** | 关注结论准确性；需引文佐证 | 自然语言问答、引文溯源 | 高 |
| **产品经理/研发** | 需要理解系统架构文档 | 快速问答 + 原文定位 | 中 |
| **运维/DevOps** | 负责部署与环境 | 健康检查、错误排查 | 低 |

### 2.4 用户画像（Primary Persona）

**姓名**：李明 · 知识工程师  
**背景**：3 年企业知识库建设经验，日常使用 PDF/Word 技术文档。  
**痛点**：传统 RAG 黑盒、Chunk 切分不可控、答案无法对应原文位置。  
**期望**：上传即见图谱、问答带引文、能点回 PDF 段落验证。  
**使用路径**：上传页 → 工作台图谱 Tab → 问答 Tab → 引文高亮。

---

## 3. 业务痛点与产品价值

### 3.1 行业/业务痛点

| 痛点编号 | 痛点描述 | 现状问题 | GraphRAG Studio 解法 |
|----------|----------|----------|---------------------|
| **P1** | 文档格式碎片化 | 现有 MVP 仅支持 PDF 上传 | 对接 MinerU 多格式 API，统一上传入口 |
| **P2** | RAG 索引过程不可见 | 用户不知文档是否解析成功、抽取了哪些实体 | SSE 实时步骤条 + 日志 + 实体流 |
| **P3** | 问答答案不可信 | 通用 Chat 易幻觉，无法核对来源 | Agentic-RAG + 强制 citations 展示 |
| **P4** | 引文无法定位原文 | 仅有文本片段，无法对应版面位置 | `bbox_norm` 驱动原文块/PDF 高亮 |
| **P5** | 结构化知识难以探索 | 纯文本 Chunk RAG 缺乏全局视图 | 知识图谱 vis-network 可视化 |
| **P6** | 前后端契约不统一 | CLI/MVP 脚本分散，Web 难以扩展 | 统一对接 `/api/v1/*` 规范 |

### 3.2 产品价值主张

```
多模态上传 ──→ 透明 Indexing ──→ 图谱探索 ──→ 可信 Agent 问答 ──→ 版面级引文溯源
     ↑                                                              ↓
     └──────────────────── 统一 Web 工作台闭环 ──────────────────────┘
```

| 价值维度 | 用户感知 | 技术支撑 |
|----------|----------|----------|
| **效率** | 一次上传，自动完成 L0–L5 全链路 | Index Orchestrator + SSE |
| **可信** | 每个答案可点击引文验证 | rag_response.citations |
| **透明** | 看见 MinerU/LangExtract/KG 每一步 | 16 类 SSE 事件映射 UI |
| **专业** | 图谱 + 日志 + 问答同屏工作台 | 三栏布局 |

---

## 4. 产品范围说明

### 4.1 功能范围矩阵

| 功能模块 | P0（v1.0 必做） | P1（v1.1） | P2（v1.2+） |
|----------|----------------|-----------|------------|
| 多格式上传 | ✅ | — | 批量上传 |
| Indexing SSE 可视化 | ✅ | — | — |
| 文档库列表 | ✅ | 搜索/筛选 | 标签分组 |
| 知识图谱视图 | ✅ | 边关系展示 | 大图谱性能优化 |
| Agentic 问答 | ✅（非流式） | 流式 SSE | 多轮 thread |
| 引文原文高亮 | ✅（block 文本） | PDF.js 渲染 | 图片页渲染 |
| 系统设置/健康 | ✅ | API Key 配置 | 认证 |
| 响应式移动端 | ⬜ 只读降级 | ✅ 完整适配 | — |

### 4.2 与后端阶段对齐

| 后端阶段 | stage 标识 | 前端消费场景 |
|----------|-----------|-------------|
| L0 MinerU | — | 上传页步骤 1；原文/markdown API |
| L1–L4 Bridge | `graphrag_index` | 索引结果；图谱 nodes/edges |
| L5 KG Index | `graphrag_query` | 问答前置条件（document indexed） |
| L6 Agentic-RAG | — | 问答 Tab rag_response |

---

## 5. 端到端产品流程

### 5.1 主流程总览

```
[入口] 文档库 / 上传按钮
    ↓
[步骤1] 选择/拖拽文件 → 前端校验格式与大小
    ↓
[步骤2] POST /api/v1/documents → 获得 document_id + job_id
    ↓
[步骤3] 订阅 SSE /index/jobs/{job_id}/events
    ↓
[步骤4] 实时展示：步骤条 + 日志 + 实体抽取流
    ↓
[步骤5] SSE completed → GET /index/jobs/{job_id}/result
    ↓
[步骤6] 跳转文档工作台 /documents/{document_id}
    ↓
[步骤7] 用户选择：浏览图谱 / 阅读原文 / 发起问答
    ↓
[步骤8] POST /api/v1/query → 展示 answer + citations
    ↓
[步骤9] 点击引文 → 原文 Tab 高亮 bbox → 可选联动图谱节点
    ↓
[目标达成] 用户获得可验证的结构化知识答案
```

### 5.2 流程一：首次使用（冷启动）

| 步骤 | 用户操作 | 系统行为 | 页面/模块 | API |
|------|----------|----------|-----------|-----|
| 1 | 打开 Web 应用 | 加载 App Shell；检查 `GET /health` | 全局 TopBar | `/api/v1/health` |
| 2 | 看到空文档库 | 展示空状态 + 「上传文档」CTA | P01 文档库 | — |
| 3 | 点击「上传文档」 | 跳转上传页 | P02 上传页 | — |
| 4 | 拖拽 report.pdf | 前端校验 `.pdf` + ≤200MB | 上传区 | — |
| 5 | （可选）展开高级选项 | 设置 language/is_ocr 等 | 高级选项折叠面板 | — |
| 6 | 松开文件 / 确认上传 | 发起 multipart 上传 | — | `POST /documents` |
| 7 | 等待 | 返回 202；展示 job_id；连接 SSE | 步骤条+日志 | `GET .../events` |
| 8 | 观看进度 | 步骤逐个点亮；实体卡片逐条出现 | ExtractionStream | SSE `extraction` |
| 9 | Indexing 完成 | 显示「进入工作台」按钮；stats 更新 | 完成态 CTA | SSE `completed` |
| 10 | 点击进入工作台 | 加载 nodes/edges；默认图谱 Tab | P03 工作台 | `GET .../result` |

**预计耗时**：sample.pdf 实测约 18s（后端 Indexing）；前端不应阻塞 UI。

### 5.3 流程二：文档库管理 → 工作台

| 步骤 | 用户操作 | 系统行为 | 页面 | API |
|------|----------|----------|------|-----|
| 1 | 进入文档库 | 拉取文档列表 | P01 | `GET /documents` |
| 2 | 浏览卡片 | 展示 filename、status badge、node_count | DocumentCard | — |
| 3 | 点击「已索引」文档 | 路由至 `/documents/{id}?tab=graph` | P03 | `GET /documents/{id}` |
| 4 | 查看图谱 | 渲染 vis-network | Center Panel | `GET .../kg/nodes` |
| 5 | 切换 Tab 至「问答」 | 加载 Chat Panel；校验 indexed 状态 | Right Panel | — |

### 5.4 流程三：Agentic 问答与引文溯源

| 步骤 | 用户操作 | 系统行为 | 模块 | API |
|------|----------|----------|------|-----|
| 1 | 在 Chat Input 输入问题 | 校验非空；禁用重复提交 | ChatInput | — |
| 2 | 点击发送 / Enter | 追加 user Message；显示 loading | MessageList | — |
| 3 | 等待响应 | 调用 Query API；v1.0 非流式一次性返回 | — | `POST /query` |
| 4 | 阅读答案 | 渲染 assistant Message（Markdown 简易） | ChatBubble | — |
| 5 | 查看引文 | 渲染 [1][2] CitationChips | CitationChips | `rag_response.citations` |
| 6 | 点击 [1] | 解析 citation.block；切换 source Tab | SourcePreview | `GET .../blocks` |
| 7 | 查看高亮 | 对应 page_idx 下 block 矩形高亮 | BboxOverlay | bbox_norm 换算 |
| 8 | （可选）查看 trace | 展开 retrieval_trace：attempts、tools_called | TracePanel | — |
| 9 | 继续提问 | 重复 1–8；messages 追加（同 document 上下文） | ChatPanel | — |

**前置条件**：`Document.status === 'indexed'`；否则问答 Input 禁用并提示「请先完成索引」。

### 5.5 流程四：索引失败与重试

| 步骤 | 触发 | 系统行为 | 用户操作 |
|------|------|----------|----------|
| 1 | SSE `error` 或 Job status=failed | 步骤条变红；Toast 展示 error.message | 阅读错误 |
| 2 | — | 日志区保留完整输出 | 排查原因 |
| 3 | — | 显示「重新索引」按钮 | 点击重试 |
| 4 | 用户确认 | `POST /documents/{id}/index` | — |
| 5 | — | 新 job_id；重新订阅 SSE | 观看进度 |

### 5.6 流程五：系统健康异常

| 步骤 | 触发 | 系统行为 |
|------|------|----------|
| 1 | `GET /health` 失败或 checks 含 false | TopBar 健康指示变红 |
| 2 | 用户尝试上传 | Toast「后端服务不可用」；上传按钮禁用 |
| 3 | 用户进入设置页 | 展示各 check 项状态明细 |
| 4 | 恢复后 | 自动轮询 health（30s）；指示变绿 |

---

## 6. 关键页面与模块清单

### 6.1 页面清单总表

| 页面 ID | 页面名称 | 路由 | 优先级 | 核心目标 |
|---------|----------|------|--------|----------|
| **P01** | 文档库首页 | `/` 或 `/documents` | P0 | 文档管理与入口导航 |
| **P02** | 上传与索引 | `/upload` | P0 | 多格式上传 + Indexing 实时可视化 |
| **P03** | 文档工作台 | `/documents/:documentId` | P0 | 图谱/原文/问答统一操作面 |
| **P04** | 索引任务详情 | `/jobs/:jobId` | P1 | Job 级审计与调试 |
| **P05** | 系统设置 | `/settings` | P2 | API 地址与健康检查 |
| **P06** | 错误页 | `*` | P1 | 404/异常友好提示 |

### 6.2 全局模块（App Shell）

| 模块 ID | 模块名称 | 说明 | 出现页面 |
|---------|----------|------|----------|
| **M-G01** | TopBar | Logo、产品名、上传快捷入口、健康指示 | 全局 |
| **M-G02** | Sidebar | 文档列表、导航、折叠态 | 除上传页外的内页 |
| **M-G03** | Toast/Notification | 成功/错误/警告轻提示 | 全局 |
| **M-G04** | Loading/Skeleton | 数据加载占位 | 全局 |
| **M-G05** | ErrorBoundary | 渲染异常捕获 | 全局 |

---

### 6.3 P01 文档库首页 — 设计说明

**页面目标**：作为产品主入口，让用户快速找到已索引文档或发起新上传。

**布局结构**：
- 顶部：Hero 区（产品 Slogan + 主按钮「上传文档」）
- 中部：DocumentCard 网格（响应式 1/2/3/4 列）
- 底部：空状态插图（无文档时）

**DocumentCard 信息要素**：

| 要素 | 数据来源 | 展示规则 |
|------|----------|----------|
| 文件图标 | `file_extension` | PDF/Word/Excel/图片/HTML 各不同图标 |
| 文件名 | `original_filename` | 超长截断 + tooltip |
| 状态 Badge | `status` | 颜色编码（见 §8.4） |
| 统计 | `stats.node_count` 等 | 「9 节点 · 8 块」 |
| 时间 | `created_at` | 相对时间「3 分钟前」 |
| 操作 | — | 点击进入工作台；indexed 才可问答 |

**空状态文案**：「上传您的第一份文档，自动构建知识图谱并开始智能问答」

**API**：`GET /api/v1/documents?limit=20&offset=0`

---

### 6.4 P02 上传与索引页 — 设计说明

**页面目标**：完成多模态文件上传，并全程可视化 Indexing Pipeline。

**布局（桌面 ≥1280px）**：左栏 420px（上传+选项） + 右栏 flex（进度+日志+实体流）

**核心模块**：

| 模块 ID | 名称 | 功能说明 |
|---------|------|----------|
| **M-U01** | MultiFormatUploadZone | 拖拽/点击上传；展示支持格式列表 |
| **M-U02** | AdvancedOptionsPanel | 折叠：language、is_ocr、enable_table、enable_formula |
| **M-U03** | IndexStepIndicator | 5 步：MinerU → Bridge 适配 → LangExtract → KG 构建 → 查询索引 |
| **M-U04** | EventLogPanel | 滚动日志；mineru_log/langextract_log |
| **M-U05** | ExtractionStream | 实时实体卡片列表（SSE extraction 驱动） |
| **M-U06** | IndexCompleteCTA | 完成后「进入工作台」主按钮 |

**支持格式展示**（必须与 MinerU 规范一致）：

| 格式 | 扩展名 | 说明文案 |
|------|--------|----------|
| PDF | `.pdf` | 含扫描版，可开 OCR |
| Word | `.doc` `.docx` | Office 文档 |
| Excel | `.xls` `.xlsx` | 表格文档 |
| PPT | `.ppt` `.pptx` | 演示文稿 |
| 图片 | `.png` `.jpg` 等 | OCR/视觉解析 |
| HTML | `.html` `.htm` | 自动 MinerU-HTML 模型 |

**API**：
- `POST /api/v1/documents`（multipart）
- `GET /api/v1/index/jobs/{job_id}/events`（SSE）

---

### 6.5 P03 文档工作台 — 设计说明

**页面目标**：索引完成后的核心操作界面，集成图谱探索、原文阅读、Agentic 问答。

**布局（桌面三栏）**：

| 栏位 | 宽度 | 默认 Tab | 模块 |
|------|------|----------|------|
| Left | 320px | 流程/实体 | PipelineTab、EntityListTab |
| Center | flex 1 | 图谱 | KnowledgeGraphView、SourcePreviewView |
| Right | 380px | 问答 | ChatPanel、EntityDetailDrawer |

**Document Header（顶栏）**：
- 文件名、格式图标、document_id（可复制）
- status、stats（nodes/blocks/edges）
- 操作：重新索引、下载原文件

**Center · 图谱 Tab（M-W01）**：
- vis-network 力导向图
- Legend：component/concept/configuration/format 色标
- 节点 hover：tooltip 展示 properties
- 节点 click：打开 EntityDetailDrawer

**Center · 原文 Tab（M-W02）**：
- 按 `page_idx` 分页/分块展示 blocks
- BboxOverlay 高亮层
- v1.0：Markdown/块文本；v1.1：PDF.js

**Right · 问答 Tab（M-W03）**：
- MessageList（user/assistant）
- CitationChips
- ChatInput + 发送按钮
- TracePanel（可折叠）

**Query 参数**：`?tab=pipeline|graph|source|chat`

**API 集合**：
- `GET /documents/{id}`
- `GET /documents/{id}/kg/nodes`
- `GET /documents/{id}/kg/edges`
- `GET /documents/{id}/extractions`
- `GET /documents/{id}/blocks`
- `GET /documents/{id}/content/markdown`
- `POST /api/v1/query`

---

### 6.6 P04 索引任务详情 — 设计说明

**页面目标**：面向知识工程师/运维，提供 Job 级完整审计信息。

**模块**：
- Job 元信息（job_id、document_id、status、elapsed）
- Stats 表格（mineru/bridge/node/edge 计数）
- Extractions 可筛选表格
- 原始 result JSON 折叠查看

**API**：`GET /index/jobs/{id}`、`GET /index/jobs/{id}/result`

---

### 6.7 P05 系统设置 — 设计说明

**模块**：
- API Base URL 配置（localStorage，默认 `http://127.0.0.1:8780`）
- Health Check 面板（mineru_token、deepseek_api、storage 等）
- 版本信息（前端 version + 后端 version）

**API**：`GET /api/v1/health`

---

## 7. 关键节点与核心功能交互逻辑

### 7.1 节点 N1：文件上传校验

**触发**：用户选择文件或 drag-drop  
**前端逻辑**：
1. 读取 `file.name` 扩展名，对照白名单
2. 检查 `file.size` ≤ 200MB（209715200 bytes）
3. HTML 文件提示将使用 MinerU-HTML 模型
4. 不通过 → Toast + 阻止上传

**后端逻辑**（`POST /documents`）：二次校验；返回 400 + error.code

**UI 反馈**：

| 结果 | 反馈 |
|------|------|
| 校验通过 | 上传区 border 变 accent；显示文件名 |
| 格式不支持 | Toast `UNSUPPORTED_FORMAT` + 允许格式列表 |
| 超大 | Toast `FILE_TOO_LARGE` |

---

### 7.2 节点 N2：SSE 步骤条驱动

**SSE → UI 步骤映射表**（必须严格实现）：

| SSE type | UI 步骤 | UI 动作 |
|----------|---------|---------|
| `uploaded` | — | Toast；显示文件 size |
| `mineru_started` | 步骤1 MinerU | active |
| `mineru_done` | 步骤1 | done |
| `bridge_adapt_started` | 步骤2 Bridge | active |
| `bridge_adapt_done` | 步骤2 | done |
| `langextract_started` | 步骤3 LangExtract | active |
| `extraction` | 步骤3 | ExtractionStream 追加卡片 |
| `langextract_done` | 步骤3 | done |
| `kg_build_started` | 步骤4 KG | active |
| `kg_done` | 步骤4 | done；更新 node/edge 计数 |
| `kg_index_ready` | 步骤5 查询索引 | active → done |
| `completed` | 全部 | 全 done；启用 CTA |
| `error` | 当前步骤 | 错误态；停止 SSE |
| `stream_end` | — | 关闭 EventSource |

---

### 7.3 节点 N3：图谱节点交互

**触发**：用户点击图谱节点  
**数据**：KGNode（id, label, name, properties, provenance）

**交互序列**：
1. 节点 selected 样式（边框加粗）
2. 右侧 Drawer 滑出：展示 name、label、properties JSON
3. 若 `provenance.block` 存在 → 显示按钮「在原文中查看」
4. 点击按钮 → `tab=source`；scroll 至 page_idx；绘制 bbox
5. Drawer 底部：推荐问题 Chip（如「介绍一下 {name}」）→ 点击填充 Chat Input

**联动**：图谱选中节点 ID 与 Chat 上下文可选关联（v1.1）

---

### 7.4 节点 N4：Agentic 问答

**前置校验**：
- `document.status === 'indexed'`
- Chat Input 非空
- 无进行中的 query 请求（防重复提交）

**请求**：
```json
POST /api/v1/query
{
  "document_id": "doc_xxx",
  "question": "用户问题",
  "options": { "include_trace": true }
}
```

**响应处理**：
1. 追加 assistant Message
2. 解析 `answer` → Markdown 渲染
3. 解析 `citations[]` → 渲染 CitationChips [1..n]
4. 解析 `retrieval_trace` → TracePanel（可折叠）

**v1.1 流式扩展**：
- `POST /query/stream` → token 事件打字机 → citations 事件 → done 事件

**错误处理**：

| code | UI |
|------|-----|
| `DOCUMENT_NOT_INDEXED` | 提示先完成索引 |
| `LLM_UNAVAILABLE` | Toast + 消息内联错误 |
| `DOCUMENT_NOT_FOUND` | 跳转文档库 |

---

### 7.5 节点 N5：引文 → 原文高亮

**触发**：用户点击 CitationChip `[n]`

**数据路径**：
```
rag_response.citations[n-1]
  → block.page_idx
  → block.bbox_norm [x0,y0,x1,y1] (0-1000)
  → 切换 tab=source
  → GET /documents/{id}/blocks (或缓存)
  → 匹配 page_idx 下 block
  → 计算像素矩形并绘制 overlay
```

**坐标换算公式**（与 Agentic-RAG 规范一致）：
```
left   = bbox_norm[0] / 1000 * containerWidth
top    = bbox_norm[1] / 1000 * containerHeight
width  = (bbox_norm[2] - bbox_norm[0]) / 1000 * containerWidth
height = (bbox_norm[3] - bbox_norm[1]) / 1000 * containerHeight
```

**视觉**：半透明蓝色矩形 + 边框 `--color-citation-border`；scroll into view

**联动**：
- `retrieval_source === 'entity_search'` → 同步高亮图谱中 node_id 对应节点
- `retrieval_source === 'block_search'` → 仅原文高亮

---

### 7.6 节点 N6：文档切换

**触发**：Sidebar 点击另一 DocumentCard  
**逻辑**：
1. `router.push(/documents/{newId}?tab=chat)` 保留上次 tab 或默认 graph
2. TanStack Query invalidate 加载新文档数据
3. Chat messages 按 `document_id` 隔离（v1.0 内存；v1.1 持久化）
4. 图谱 destroy 旧 instance → 渲染新 nodes

---

## 8. UI/UX 设计规范

### 8.1 整体布局规范

#### App Shell 尺寸

| 区域 | 高度/宽度 | 说明 |
|------|-----------|------|
| TopBar | 高度 56px | 固定顶部 |
| Sidebar | 宽度 240px（展开）/ 64px（折叠） | 左侧固定 |
| Main Content | 剩余视口 | 可滚动 |
| 工作台 Left Panel | 320px | 可折叠 |
| 工作台 Right Panel | 380px | 可拖拽 280–480px（v1.1） |

#### 栅格与间距

- 基准间距单位：**4px**
- 常用间距：8 / 12 / 16 / 24 / 32 px
- 页面边距：桌面 24px；移动 16px
- 卡片间距：16px

### 8.2 配色要求

#### 主色板

| Token | 色值 | 用途 |
|-------|------|------|
| `--color-bg-base` | `#0b1020` | 页面背景 |
| `--color-bg-elevated` | `#141b2d` | 面板/卡片背景 |
| `--color-bg-overlay` | `#1a2540` | 图谱区渐变底色 |
| `--color-border` | `#243049` | 分割线、面板边框 |
| `--color-text-primary` | `#e8edf7` | 主文字 |
| `--color-text-secondary` | `#8b9bb8` | 次要文字 |
| `--color-text-muted` | `#5c6b85` | 辅助/日志文字 |
| `--color-accent` | `#4f8cff` | 主按钮、链接、焦点 |
| `--color-accent-hover` | `#6ba0ff` | 主按钮 hover |
| `--color-success` | `#3ecf8e` | 成功、indexed、步骤 done |
| `--color-warning` | `#f5a623` | 警告 |
| `--color-error` | `#ff6b6b` | 错误、failed |

#### 实体类型色（知识图谱专用）

| 类型 | 色值 | 用途 |
|------|------|------|
| component | `#4f8cff` | 组件实体 |
| concept | `#9b59b6` | 概念实体 |
| configuration | `#f5a623` | 配置实体 |
| format | `#3ecf8e` | 格式实体 |
| relationship | `#ff6b6b` | 关系（v1.1 有边时） |

#### 引文高亮

| Token | 色值 |
|-------|------|
| `--color-citation-bg` | `rgba(79, 140, 255, 0.25)` |
| `--color-citation-border` | `#4f8cff` |

#### 状态 Badge 配色

| status | 背景 | 文字 |
|--------|------|------|
| pending | `rgba(139,155,184,0.15)` | muted |
| running | `rgba(79,140,255,0.2)` | accent |
| indexed / completed | `rgba(62,207,142,0.15)` | success |
| failed | `rgba(255,107,107,0.15)` | error |

### 8.3 字体与图标

| 类型 | 规范 |
|------|------|
| 中文正文 | PingFang SC, Microsoft YaHei, system-ui |
| 英文/UI | Inter, system-ui |
| 代码/日志 | JetBrains Mono, Consolas |
| 标题 H1 | 20px / 600 |
| 标题 H2（面板） | 15px / 600 |
| 正文 | 14px / 400 |
| 辅助/日志 | 12–13px / 400 |
| 图标库 | Lucide Icons，基准 24px，内联 16–20px |

### 8.4 组件样式规范

#### 按钮

| 类型 | 样式 |
|------|------|
| Primary | 背景 `#4f8cff`，文字白，圆角 8px，高度 36–40px |
| Secondary | 透明底，border `#243049`，hover 背景 `rgba(255,255,255,0.05)` |
| Ghost | 无边框，hover 背景淡灰 |
| Disabled | opacity 0.5，cursor not-allowed |

#### 上传区（Upload Zone）

- 边框：2px dashed `#243049`
- 圆角：10px
- 内边距：28px 16px
- hover/dragover：border `#4f8cff`；背景 `rgba(79,140,255,0.08)`

#### 面板（Panel）

- 背景 `#141b2d`
- 边框 1px `#243049`
- 圆角 12px
- 标题栏高度 44px，底部分割线

#### 步骤条（Step Indicator）

- 圆点直径 10px；active 时 accent 色 + 微光 shadow
- done 时 success 色
- 步骤间连接线 1px `#243049`

#### 实体卡片（Extraction Item）

- 左侧色条 3px（按 extraction_class 着色）
- 背景 `rgba(255,255,255,0.03)`
- 圆角 8px
- 入场动画 fade-in 0.3s

#### 聊天气泡（Chat Bubble）

| 角色 | 样式 |
|------|------|
| user | 右对齐；背景 `rgba(79,140,255,0.15)`；圆角 12px 12px 4px 12px |
| assistant | 左对齐；背景 `#141b2d`；圆角 12px 12px 12px 4px |

#### 引文 Chip

- 样式：`[1]` 上标小按钮
- 背景 `rgba(79,140,255,0.2)`
- hover：显示 tooltip（name 前 80 字符）
- active：边框高亮

#### Toast

- 位置：右上角，堆叠最多 3 条
- 左侧色条：success/error/warning
- 自动消失：3s（错误 5s）

### 8.5 响应式适配方案

#### 断点定义

| 名称 | 范围 | 布局策略 |
|------|------|----------|
| xs | < 640px | 单栏；Sidebar→Drawer；工作台底部 Tab |
| sm | 640–1024px | Sidebar 折叠；工作台双栏 |
| md | 1024–1280px | 三栏→Right 变 Bottom Sheet |
| lg | 1280–1536px | 完整三栏工作台 |
| xl | ≥ 1536px | 三栏加宽，图谱最大化 |

#### 各断点页面行为

**文档库 P01**：

| 断点 | 列数 |
|------|------|
| xs | 1 |
| sm | 2 |
| md | 3 |
| lg+ | 4 |

**工作台 P03**：

| 断点 | 布局 |
|------|------|
| lg+ | Left 320 + Center flex + Right 380 |
| md | Left 280 + Center/Right Tab 切换 |
| sm | Sidebar 折叠 + Center/Right Tab |
| xs | 仅显示一个 Tab；Bottom Tab Bar：图谱/原文/问答 |

#### 触控适配

- 移动端取消 drag-drop，仅保留点击上传
- 图谱：双指缩放、单指平移
- 引文：长按 preview（替代 hover）
- 最小点击区域：44×44px

#### 最低支持

- 推荐：1280×720+
- 最低：375×667（功能降级：图谱简化为实体列表）

### 8.6 动效规范

| 场景 | 动效 | 时长 |
|------|------|------|
| 步骤切换 | 圆点颜色过渡 | 0.2s |
| 实体卡片出现 | fade-in + translateY(4px) | 0.3s |
| Drawer 滑出 | slide | 0.25s |
| Tab 切换 | opacity crossfade | 0.15s |
| 流式 token | 无动画/逐字 | — |
| 页面路由 | 无全页动画 | — |

原则：**功能性动效为主，避免装饰性大面积动画**。

---

## 9. 数据与接口依赖

### 9.1 P0 功能 API 依赖清单

| 功能 | 方法 | 路径 | 说明 |
|------|------|------|------|
| 健康检查 | GET | `/api/v1/health` | TopBar 指示 |
| 上传索引 | POST | `/api/v1/documents` | multipart |
| 文档列表 | GET | `/api/v1/documents` | 文档库 |
| 文档详情 | GET | `/api/v1/documents/{id}` | 工作台 Header |
| Job 状态 | GET | `/api/v1/index/jobs/{id}` | 轮询备选 |
| Job SSE | GET | `/api/v1/index/jobs/{id}/events` | Indexing 可视化 |
| Job 结果 | GET | `/api/v1/index/jobs/{id}/result` | 图谱数据 |
| 图谱节点 | GET | `/api/v1/documents/{id}/kg/nodes` | 图谱 |
| 图谱边 | GET | `/api/v1/documents/{id}/kg/edges` | 图谱 |
| 抽取结果 | GET | `/api/v1/documents/{id}/extractions` | 实体列表 |
| 布局块 | GET | `/api/v1/documents/{id}/blocks` | 原文高亮 |
| Markdown | GET | `/api/v1/documents/{id}/content/markdown` | 原文预览 |
| 问答 | POST | `/api/v1/query` | Chat |
| 重新索引 | POST | `/api/v1/documents/{id}/index` | 重试 |
| 下载原文件 | GET | `/api/v1/documents/{id}/file` | 下载 |

### 9.2 核心数据 Schema 依赖

| Schema | 规范来源 | 前端 TypeScript 类型 |
|--------|----------|---------------------|
| Document | 后端 API §5.1 | `Document` |
| IndexJob | 后端 API §5.2 | `IndexJob` |
| Extraction | LangExtract v1.0 §6.4 | `Extraction` |
| KGNode / KGEdge | Bridge v1.0 §6.3–6.4 | `KGNode`, `KGEdge` |
| rag_response | Agentic-RAG v1.0 §9 | `RagResponse`, `Citation` |

### 9.3 前端技术栈（建议）

| 层 | 选型 |
|----|------|
| 框架 | React 18 + TypeScript |
| 构建 | Vite 5 |
| 路由 | React Router 6 |
| 数据 | TanStack Query v5 |
| 样式 | Tailwind CSS 3 + CSS Variables |
| 组件 | Radix UI |
| 图谱 | vis-network 9 |
| Markdown | react-markdown |

### 9.4 开发联调

- 前端 dev server：`localhost:5173`
- 后端 API：`localhost:8780`
- Vite proxy：`/api` → `8780`

---

## 10. 非功能性需求

### 10.1 性能

| 指标 | 要求 |
|------|------|
| 首屏加载（文档库） | ≤ 2s（本地网络） |
| 上传响应（202 返回） | ≤ 3s |
| SSE 事件渲染延迟 | ≤ 200ms（事件到 UI） |
| 图谱渲染（≤100 节点） | ≤ 1s |
| 问答响应展示 | 取决于 LLM；UI loading 立即出现 |

### 10.2 兼容性

| 浏览器 | 版本 |
|--------|------|
| Chrome | 最近 2 版 |
| Edge | 最近 2 版 |
| Firefox | 最近 2 版 |
| Safari | 最近 2 版 |

### 10.3 可用性

- 核心流程（上传→索引→问答）≤ 5 次点击可达
- 所有错误态必须可读中文提示 + 建议操作
- 支持键盘：Enter 发送问答；Esc 关闭 Drawer

### 10.4 安全

- v1.0 无登录；API 地址可配置
- 不在前端存储 DeepSeek/MinerU Key
- 上传文件仅发往后端，不经第三方

### 10.5 可维护性

- 组件与 API 层分离
- TypeScript 类型与后端 Schema 同步
- 关键交互逻辑单元测试（SSE 映射、 bbox 换算）

---

## 11. 验收标准与成功指标

### 11.1 P0 功能验收清单

| # | 验收项 | 通过条件 |
|---|--------|----------|
| AC-01 | 多格式上传 | PDF/Word/图片至少各 1 次成功上传并索引 |
| AC-02 | SSE 可视化 | 步骤条、日志、实体流随 SSE 实时更新 |
| AC-03 | 文档库 | 列表正确展示 status 与 stats |
| AC-04 | 图谱展示 | indexed 文档可渲染 nodes；点击有 Drawer |
| AC-05 | Agentic 问答 | 提问返回 answer；含 MinerU/GraphRAG 等实体 |
| AC-06 | 引文溯源 | 点击 [1] 后原文 Tab 对应 block 高亮 |
| AC-07 | 错误处理 | 超大文件/不支持格式有明确 Toast |
| AC-08 | 健康指示 | backend 不可用时 TopBar 红点 + 上传禁用 |
| AC-09 | API 对齐 | 全部 P0 接口路径与后端规范一致 |
| AC-10 | 响应式 | 1280px 三栏正常；375px 可完成问答（降级） |

### 11.2 业务成功指标（上线后 30 天）

| 指标 | 目标 |
|------|------|
| 上传→索引完成率 | ≥ 90% |
| 索引→问答转化率 | ≥ 60% |
| 引文点击率（有 citations 的回答） | ≥ 40% |
| 问答后用户满意度（可选问卷） | ≥ 4/5 |

### 11.3 标准测试用例（sample.pdf）

1. 上传 `sample.pdf` → 18s 内 Indexing 完成，9 nodes
2. 提问：「GraphRAG 使用了什么文档解析组件？」→ 答案含 MinerU
3. 点击引文 → 原文区 page 0 段落 block 高亮
4. 提问：「MinerU 在系统中扮演什么角色？」→ 答案含 document parsing front-end layer

---

## 12. 版本规划与里程碑

### 12.1 v1.0（MVP Web 原型）

**周期**：3–4 周  
**范围**：P01 + P02 + P03（graph + chat）；非流式问答；block 文本高亮

| 里程碑 | 交付物 | 时间 |
|--------|--------|------|
| M1 | React 工程 + App Shell + 文档库 | 第 1 周 |
| M2 | 上传页 + SSE Indexing | 第 2 周 |
| M3 | 工作台图谱 + 问答 + 引文 | 第 3 周 |
| M4 | 联调验收 + 响应式基础 | 第 4 周 |

### 12.2 v1.1

- 流式问答 SSE
- PDF.js 原文预览
- 索引任务详情页 P04
- Sidebar 文档搜索

### 12.3 v1.2

- 多轮对话 thread
- API Key 认证
- 图谱大图性能优化

---

## 13. 附录

### 13.1 术语表

| 术语 | 说明 |
|------|------|
| Indexing | L0–L5 文档索引全流程 |
| BridgePipeline | MinerU 输出 → LangExtract → KG 构建 |
| Agentic-RAG | LangGraph Agent 驱动的 KG 问答 |
| rag_response | 问答标准响应 Schema |
| bbox_norm | 0–1000 归一化版面坐标 |
| SSE | Server-Sent Events 服务端推送 |

### 13.2 相关文档索引

| 文档 | 路径 |
|------|------|
| 后端 API 规范 | [multimodal-rag-backend-api-specification-v1.0.md](./multimodal-rag-backend-api-specification-v1.0.md) |
| Web 原型设计 | [multimodal-rag-web-prototype-design-v1.0.md](./multimodal-rag-web-prototype-design-v1.0.md) |
| Agentic-RAG 规范 | [agentic-rag-pipeline-specification-v1.0.md](./agentic-rag-pipeline-specification-v1.0.md) |
| BridgePipeline 规范 | [bridge-pipeline-specification-v1.0.md](./bridge-pipeline-specification-v1.0.md) |
| MinerU 规范 | [mineru-pipeline-specification.md_v1.0.md](./mineru-pipeline-specification.md_v1.0.md) |
| LangExtract 规范 | [langextract_specification-v1.0.md](./langextract_specification-v1.0.md) |
| 现有 Web MVP | `bridge_src/web/index.html` |

### 13.3 开放问题（待评审）

| # | 问题 | 建议 |
|---|------|------|
| Q1 | v1.0 是否必须 React，还是增强 HTML MVP？ | Phase 0 可 HTML；PRD 验收以 React v1.0 为准 |
| Q2 | 问答是否默认流式？ | v1.0 非流式；v1.1 流式 |
| Q3 | 多 document 问答是否支持？ | v1.0 单 document；跨文档 v1.2 |
| Q4 | 产品正式名称是否确认为 GraphRAG Studio？ | 建议确认 |

---

**文档结束**

> 本文档为 GraphRAG Studio v1.0 产品需求基线。任何需求变更须更新修订记录并同步后端 API 规范版本。
