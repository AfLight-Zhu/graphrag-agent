# GraphRAG Studio 前端

基于 PRD v1.0 与 Pencil 原型的 React Web 应用。

## 技术栈

- React 18 + TypeScript
- Vite 5
- React Router 6
- TanStack Query v5
- Tailwind CSS 3
- vis-network（知识图谱）
- Lucide Icons

## 页面

| 路由 | 页面 |
|------|------|
| `/documents` | P01 文档库首页 |
| `/upload` | P02 上传与索引 |
| `/documents/:id` | P03 文档工作台 |
| `/settings` | P05 系统设置 |
| `*` | P06 错误页 |

## 开发

```bash
cd frontend
npm install
npm run dev
```

前端 dev server：`http://localhost:5173`  
API 代理：`/api` → `http://127.0.0.1:8780`

## 构建

```bash
npm run build
npm run preview
```
