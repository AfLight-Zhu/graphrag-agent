# GraphRAG Studio Frontend — 启动说明

> 本目录为 **GraphRAG Studio** Web 前端，基于 React + Vite 构建，对齐 `docs/GraphRAG_Studio_PRD_1.0.md` 与 Pencil 原型设计。

## 项目路径

```
E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\frontend
```

所有前端相关命令均在此目录下执行。

## 硬约束（必须遵守）

- **前端代码统一放在 `frontend/` 目录下**，勿在项目根目录或其他路径新增前端业务代码。
- 开发时 API 请求走 Vite 代理：`/api` → `http://127.0.0.1:8780`（需先启动后端）。
- 生产/自定义 API 地址可在页面 **设置** 中配置，或修改 `vite.config.ts` 代理目标。

---

## 首次环境准备

**Windows PowerShell：**

```powershell
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\frontend

# 安装依赖（仅需首次或 package.json 变更后）
npm install
```

**Linux / macOS：**

```bash
cd frontend
npm install
```

**前置条件：** 请先按 `backend/CLAUDE.md` 启动后端服务（`127.0.0.1:8780`），否则页面会显示「服务异常」。

---

## 启动前端开发服务器

**工作目录：** `E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\frontend`

**Windows PowerShell：**

```powershell
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\frontend
npm run dev
```

**Linux / macOS：**

```bash
cd frontend
npm run dev
```

启动成功后访问：

| 用途 | 地址 |
|------|------|
| 文档库首页 | http://localhost:5173/documents |
| 上传与索引 | http://localhost:5173/upload |
| 系统设置 | http://localhost:5173/settings |
| 本地开发入口 | http://localhost:5173 |

---

## 构建与预览

```powershell
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\frontend

# 生产构建
npm run build

# 预览构建产物
npm run preview
```

构建输出目录：`frontend/dist/`

---

## 常用脚本

| 命令 | 说明 |
|------|------|
| `npm run dev` | 启动开发服务器（端口 5173，热更新） |
| `npm run build` | TypeScript 编译 + Vite 生产构建 |
| `npm run preview` | 本地预览 `dist/` 构建结果 |
| `npm run lint` | ESLint 代码检查 |

---

## 页面路由

| 路由 | 页面 |
|------|------|
| `/documents` | P01 文档库首页 |
| `/upload` | P02 上传与索引 |
| `/documents/:id` | P03 文档工作台 |
| `/settings` | P05 系统设置 |
| `*` | P06 错误页 |

---

## 技术栈

- React 18 + TypeScript
- Vite 5
- React Router 7
- TanStack Query v5
- Tailwind CSS 3
- vis-network（知识图谱）
- Lucide Icons

---

## 目录速查

```
frontend/
├── src/
│   ├── pages/           # 页面组件
│   ├── components/      # UI / 布局 / 业务组件
│   ├── api/             # REST 客户端
│   ├── hooks/           # SSE、健康检查等
│   └── types/           # TypeScript 类型
├── index.html
├── vite.config.ts       # 开发服务器 + API 代理
├── package.json
└── dist/                # 构建输出（gitignore）
```
