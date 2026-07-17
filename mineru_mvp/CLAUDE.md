# MinerU MVP — Claude Code 项目说明

> 本目录为 GraphRAG-Agent 项目中 **MinerU 文档解析组件** 的独立 Python 运行环境，与 LangExtract 及项目根目录环境隔离，避免依赖冲突。

## 硬约束（必须遵守）

- **运行 MinerU 相关操作前，必须先激活本目录下的子虚拟环境**（`mineru_mvp/.venv`），再执行脚本或安装依赖。
- **禁止**在未激活本环境的情况下，于 `mineru-mvp/` 中直接调用 `python` / `pip`（可能误用项目根目录或 LangExtract 环境）。
- **禁止**在本环境中安装 LangExtract、GraphRAG 或其他组件的依赖；本环境仅服务于 MinerU MVP Pipeline。
- `.env` 与 API Token 仍配置在 **`../mineru-mvp/.env`**，勿提交至 Git。

## 环境激活

虚拟环境由 [uv](https://docs.astral.sh/uv/) 创建，路径：`mineru_mvp/.venv/`。

**Windows PowerShell：**

```powershell
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\mineru_mvp
.\.venv\Scripts\Activate.ps1
```

**Windows CMD：**

```cmd
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\mineru_mvp
.venv\Scripts\activate.bat
```

**Linux / macOS：**

```bash
cd mineru_mvp
source .venv/bin/activate
```

激活成功后，提示符前应出现 `(.venv)`。可用以下命令确认：

```bash
python -c "import sys; print(sys.prefix)"
# 应输出 .../mineru_mvp/.venv
```

## 常用命令

依赖清单见 `../mineru-mvp/requirements.txt`。首次或依赖变更后，在**已激活**的本环境中执行：

```bash
uv pip install -r ../mineru-mvp/requirements.txt
```

**运行 MinerU MVP Pipeline**（需先激活本环境，再进入脚本目录）：

```bash
cd ../mineru-mvp
cp .env.example .env   # 首次：填写 MINERU_API_TOKEN

python run_mvp.py
python run_mvp.py --input samples/complex_sample.pdf --output output/complex_sample
python run_mvp.py --ensure-sample
```

## 目录关系

| 路径 | 用途 |
|------|------|
| `mineru_mvp/` | 独立虚拟环境（`.venv`）及本说明文件 |
| `mineru-mvp/` | MinerU MVP 脚本、配置、样例与输出 |
| `docs/mineru-pipeline-specification.md_v1.0.md` | Pipeline 接口与执行规范 |

## 架构简述

MinerU 在本项目中承担文档解析前置层：本地 PDF → MinerU 云端 API v4 → 解压得到 `full.md` / `content_list*.json` / `layout.json`，再供 LangExtract 与 GraphRAG 使用。完整链路见规范文档 §1。

## 参考

- Pipeline 规范：`docs/mineru-pipeline-specification.md_v1.0.md`
- MinerU API：https://mineru.net/apiManage/docs
