# GraphRAG Studio Backend — Claude Code 项目说明

> 本目录为 **GraphRAG Studio** 独立后端服务，严格对齐 `docs/multimodal-rag-backend-api-specification-v1.0.md`。  
> 提供 REST + SSE API，默认监听 `127.0.0.1:8780`。

## 项目路径

```
E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\backend
```

所有后端相关命令均在此目录下执行。

## 硬约束（必须遵守）

- **后端代码与配置统一放在 `backend/` 下**，勿在 `bridge_src/` 等历史目录新增业务逻辑。
- **敏感配置（API Key 等）统一写入 `backend/.env`**，禁止提交 Git（已加入 `.gitignore`）。
- **必须使用 `uv` 创建并管理本目录虚拟环境**：`backend/.venv/`。
- MinerU / LangExtract 通过**子进程**调用外部 venv（`mineru-mvp/.venv`、`langextract_src/.venv`），不在 `backend/.venv` 中混装。

---

## 首次环境准备

**Windows PowerShell：**

```powershell
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\backend

# 1. 使用 uv 创建虚拟环境
uv venv .venv

# 2. 激活虚拟环境
.\.venv\Scripts\Activate.ps1

# 3. 安装依赖
uv pip install -r requirements.txt

# 4. 配置环境变量
copy .env.example .env
# 编辑 .env，填入 MINERU_API_TOKEN、DEEPSEEK_API_KEY 等
```

**Linux / macOS：**

```bash
cd backend
uv venv .venv
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
```

**外部子进程依赖（索引链路需要）：**

```powershell
# MinerU 子环境（若尚未创建）
cd ..\mineru-mvp
uv venv .venv
uv pip install -r requirements.txt

# LangExtract 子环境（若尚未创建）
cd ..\langextract_src
uv venv .venv
uv pip install -r requirements.txt
```

---

## 启动后端服务

**工作目录：** `E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\backend`

**Windows PowerShell（推荐）：**

```powershell
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8780 --reload
```

**或使用启动脚本：**

```powershell
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\backend
.\.venv\Scripts\Activate.ps1
python run.py
```

**Linux / macOS：**

```bash
cd backend
source .venv/bin/activate
python -m uvicorn app.main:app --host 127.0.0.1 --port 8780 --reload
```

启动成功后访问：

| 用途 | 地址 |
|------|------|
| 健康检查 | http://127.0.0.1:8780/api/v1/health |
| Swagger 文档 | http://127.0.0.1:8780/docs |
| 服务根路径 | http://127.0.0.1:8780/ |

前端开发服务器（`frontend/`，端口 5173）通过 Vite 代理将 `/api` 转发到 `http://127.0.0.1:8780`。

---

## 运行测试

```powershell
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\backend
.\.venv\Scripts\Activate.ps1

# 单元 / 接口测试
python -m pytest tests/ -v

# 服务启动后的联调检查（需先启动后端）
python tests/live_api_check.py
```

---

## 关键环境变量（`backend/.env`）

| 变量 | 说明 |
|------|------|
| `API_HOST` / `API_PORT` | 默认 `127.0.0.1` / `8780` |
| `MINERU_API_TOKEN` | MinerU 云端 Token（必填） |
| `DEEPSEEK_API_KEY` | LangExtract + Agentic 问答（必填） |
| `STORAGE_ROOT` | 运行时存储，默认 `./storage` |
| `MAX_UPLOAD_BYTES` | 上传大小限制，默认 200MB |

完整列表见 `.env.example`。

---

## 目录速查

```
backend/
├── app/main.py          # FastAPI 入口
├── app/api/v1/          # REST 路由
├── app/services/        # 业务服务
├── app/workers/         # MinerU / Bridge 子进程
├── storage/             # uploads/ + jobs/（运行时，gitignore）
├── tests/               # pytest + live_api_check.py
├── .env                 # 敏感配置（勿提交）
├── .venv/               # uv 虚拟环境（勿提交）
└── requirements.txt
```
