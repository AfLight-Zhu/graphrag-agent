# LangExtract — Claude Code 项目说明

> 本目录为 GraphRAG-Agent 项目中 **LangExtract 结构化抽取组件** 的独立 Python 运行环境，与 MinerU 及项目根目录环境隔离，避免依赖冲突。

## 硬约束（必须遵守）

- **运行 LangExtract 相关操作前，必须先激活本目录下的子虚拟环境**（`langextract_src/.venv`），再执行脚本或安装依赖。
- **禁止**在未激活本环境的情况下，于 `langextract_src/` 中直接调用 `python` / `pip`（可能误用系统 Python 或 MinerU 环境）。
- **禁止**在本环境中安装 MinerU、GraphRAG 或其他组件的依赖；本环境仅服务于 LangExtract Pipeline。
- API Key 配置在 **`langextract_src/.env`**，勿提交至 Git。

## 环境激活

虚拟环境由 [uv](https://docs.astral.sh/uv/) 创建，路径：`langextract_src/.venv/`。

**Windows PowerShell：**

```powershell
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\langextract_src
.\.venv\Scripts\Activate.ps1
```

**Windows CMD：**

```cmd
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\langextract_src
.venv\Scripts\activate.bat
```

**Linux / macOS：**

```bash
cd langextract_src
source .venv/bin/activate
```

激活成功后，提示符前应出现 `(.venv)`。可用以下命令确认：

```bash
python -c "import sys; print(sys.prefix)"
# 应输出 .../langextract_src/.venv
```

## 首次环境准备（仅需一次）

```powershell
cd langextract_src
uv venv --python 3.12
uv pip install -e "E:\20260409project\GraphRAG-Agent1\langextract[all,test]"
copy .env.example .env
# 编辑 .env，填入 OPENAI_API_KEY（DeepSeek）或 GEMINI_API_KEY
```

## 已安装内容

| 项目 | 说明 |
|------|------|
| LangExtract | v1.6.0，可编辑模式安装自 `../../langextract` |
| 可选依赖 | `openai`（OpenAI / DeepSeek 兼容端点） |
| 测试依赖 | `pytest`、`tomli` |
| Python | 3.12.8 |

## 外部服务配置

| 服务 | 环境变量 | 用途 |
|------|----------|------|
| DeepSeek（MVP 实测） | `OPENAI_API_KEY` + `OPENAI_BASE_URL` | OpenAI Provider 兼容接入 |
| DeepSeek 模型名 | `DEEPSEEK_MODEL` | 默认 `deepseek-chat` |
| Gemini | `GEMINI_API_KEY` / `LANGEXTRACT_API_KEY` | 云模型抽取 |
| Ollama | `OLLAMA_BASE_URL` | 本地开源模型（默认 `http://localhost:11434`） |

DeepSeek MVP `.env` 示例：

```env
OPENAI_API_KEY=sk-...
OPENAI_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

## 常用命令

**验证环境**（需先激活本环境）：

```bash
python verify_env.py
```

**运行 DeepSeek MVP 测试**（需先激活本环境，且 `.env` 已配置）：

```bash
python test_deepseek_mvp.py
```

**运行单元测试**（无需 API Key）：

```bash
python -m pytest ..\..\langextract\tests -m "not live_api and not vertex_ai and not requires_pip" -q
```

## 目录关系

| 路径 | 用途 |
|------|------|
| `langextract_src/` | 独立虚拟环境（`.venv`）、`.env`、MVP 脚本、输出目录 |
| `langextract_src/test_deepseek_mvp.py` | **MVP 主入口**：模拟文本 → DeepSeek → JSONL |
| `langextract_src/output/` | 抽取结果输出（实测 1 个 JSONL 文件） |
| `../../langextract/` | LangExtract v1.6.0 源码 |
| `docs/langextract_specification-v1.0.md` | Pipeline 规范（本地实测校验版） |
| `docs/langextract-pipeline-specification.md` | 初版接口规范 |

## 架构简述

LangExtract 在本项目中承担结构化抽取层：纯文本（可来自 MinerU 的 `full.md`）→ LLM 推理 → `AnnotatedDocument` / JSONL，再供 GraphRAG 使用。完整链路见 `docs/langextract_specification-v1.0.md` §1。

**DeepSeek 接入要点**：
- 必须通过 `OpenAILanguageModel` 显式实例化（`deepseek-chat` 无法自动路由）
- `lx.extract()` 需设置 `fence_output=True`、`use_schema_constraints=False`

## 参考

- Pipeline 规范（v1.0）：`docs/langextract_specification-v1.0.md`
- DeepSeek API：https://api-docs.deepseek.com/zh-cn/
- LangExtract 官方：https://github.com/google/langextract
