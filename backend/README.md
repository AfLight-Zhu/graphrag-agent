# GraphRAG Studio Backend

多模态 RAG 后端服务，严格对齐 `docs/multimodal-rag-backend-api-specification-v1.0.md`。

## 目录结构

```
backend/
├── app/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 环境变量配置
│   ├── api/v1/              # REST API 路由
│   ├── services/            # 业务服务层
│   ├── pipeline/            # MinerU 适配 / KG 构建 / LangExtract
│   └── workers/             # MinerU / Bridge 子进程 Worker
├── config/
│   └── extraction_config.json
├── storage/                 # 运行时数据（gitignore）
├── tests/
│   └── test_api.py
├── requirements.txt
└── .env.example
```

## 快速开始

```bash
cd backend

# 使用 uv 创建虚拟环境
uv venv .venv

# Windows 激活
.venv\Scripts\activate

# 安装依赖
uv pip install -r requirements.txt

# 配置环境变量
copy .env.example .env
# 编辑 .env 填入 MINERU_API_TOKEN 和 DEEPSEEK_API_KEY

# 启动服务（默认 127.0.0.1:8780）
uvicorn app.main:app --host 127.0.0.1 --port 8780 --reload
```

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/health` | 健康检查 |
| POST | `/api/v1/documents` | 上传并索引 |
| GET | `/api/v1/documents` | 文档列表 |
| GET | `/api/v1/documents/{id}` | 文档详情 |
| GET | `/api/v1/index/jobs/{id}/events` | SSE 索引进度 |
| POST | `/api/v1/query` | Agentic 问答 |
| GET | `/api/v1/documents/{id}/kg/nodes` | 图谱节点 |

## 运行测试

```bash
pytest tests/ -v
```

## 环境变量

见 `.env.example`。敏感配置统一在 `backend/.env` 管理，禁止提交 Git。
