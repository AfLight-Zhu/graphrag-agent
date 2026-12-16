# 演示材料说明 · Demo Guide

本文说明如何本地访问 GraphRAG Studio 的真实页面、如何做无需密钥的健康检查，以及需要补充的截图清单。**本仓库当前不包含任何界面截图**；下方清单中的文件均为「待补真实截图」，需在配置 MinerU / DeepSeek Key 后运行前端，用真实交互截取。

## 一、前端页面路由

路由定义来自 `frontend/src/App.tsx`，三个核心页面如下：

| 路由 | 页面组件 | 说明 |
|------|----------|------|
| `/documents` | `DocumentLibraryPage` | 文档库：已上传文档列表与入口 |
| `/upload` | `UploadPage` | 上传与索引：多格式上传、SSE 步骤条与日志 |
| `/documents/:documentId` | `WorkspacePage` | 工作台：知识图谱、原文、问答三栏 |

其余可用路由：`/jobs/:jobId`（`JobDetailPage`，任务详情）、`/settings`（`SettingsPage`，配置与健康检查）、`*`（`NotFoundPage`，404）。根路径 `/` 会重定向到 `/documents`。

## 二、可访问地址

- 前端开发服务器：`http://localhost:5175`（见 `frontend/vite.config.ts` 的 `server.port`）
- 后端健康检查：`http://127.0.0.1:8780/api/v1/health`（见 `backend/app/config.py` 的 `API_PORT` 默认值）
- Swagger 文档：`http://127.0.0.1:8780/docs`

> 注意：`vite.config.ts` 中 `/api` 代理目标为 `http://127.0.0.1:8082`，而后端默认端口为 `8780`。本地联调时请将二者对齐：例如把 `backend/.env` 的 `API_PORT` 设为 `8082`，或修改 `vite.config.ts` 的 `proxy.target`。对齐后前端可通过 `http://localhost:5175/api/v1/health` 访问同一接口。

启动方式见仓库根 `README.md` 的「快速开始」：先启动后端，再在另一终端执行 `cd frontend && npm install && npm run dev`。索引链路还需要 `mineru-mvp/.venv` 与 `langextract_src/.venv` 两个子环境及相应密钥；仅浏览页面与调用 health 接口不需要密钥。

## 三、无需 Key 的 curl 示例

```bash
curl -sS http://127.0.0.1:8780/api/v1/health
```

正常响应形如（字段来自 `backend/app/api/v1/health.py`）：

```json
{
  "status": "degraded",
  "version": "1.0.0",
  "checks": {
    "mineru_token": false,
    "deepseek_api": false,
    "storage_writable": true,
    "mineru_venv": false,
    "langextract_venv": false
  }
}
```

未配置密钥或未创建子环境时 `status` 为 `degraded`，但接口仍返回 HTTP 200；全部检查通过时为 `ok`。该命令不触发任何外部 API 调用，适合在 CI 或新环境中验证服务是否启动。

## 四、待补真实截图清单

以下截图**尚未生成**，标注为「待补真实截图」。生成条件：配置 `MINERU_API_TOKEN` 与 `DEEPSEEK_API_KEY`、创建两个子 venv、启动前后端，并完成至少一次真实文档索引。

| 建议文件名 | 应截取的内容 | 获取路径 |
|------------|--------------|----------|
| `01-document-library.png` | 文档库列表，含至少一个已完成索引的文档卡片 | `/documents` |
| `02-upload-indexing-sse.png` | 上传进行中的步骤条、滚动日志与流式实体卡片 | `/upload`，上传时截取 |
| `03-workspace-graph.png` | 工作台知识图谱视图，节点按类型着色 | `/documents/:documentId` |
| `04-workspace-answer-citations.png` | 问答答案、引文 chip 与原文块高亮 | `/documents/:documentId`，提问后截取 |
| `05-job-detail.png` | 任务详情中的阶段与耗时、事件时间线 | `/jobs/:jobId` |
| `06-settings-health.png` | 设置页健康检查面板，各项检查为通过状态 | `/settings` |

截图请保存在本目录，并在 `README.md` 中以相对路径引用；不要用示意图、渲染图或伪造数据替代真实界面截图。
