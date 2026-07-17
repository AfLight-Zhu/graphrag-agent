# BridgePipeline — Claude Code 项目说明

> 本目录为 GraphRAG-Agent 项目中 **BridgePipeline（MinerU → LangExtract → GraphRAG 索引）** 的独立 Python 运行环境，与 MinerU、LangExtract 子环境协同，通过文件契约完成跨组件编排。

## 硬约束（必须遵守）

- **运行 BridgePipeline 相关操作前，必须先激活本目录下的子虚拟环境**（`bridge_src/.venv`），再执行脚本。
- **禁止**在未激活本环境的情况下，于 `bridge_src/` 中直接调用系统 `python` / `pip`。
- **禁止**在本环境中安装 MinerU 或 LangExtract 的重依赖包；LangExtract 抽取通过子进程调用 `langextract_src/.venv`。
- MinerU Token 配置在 **`../mineru-mvp/.env`**；LLM API Key 配置在 **`../langextract_src/.env`**；均勿提交 Git。

## 环境激活

虚拟环境由 [uv](https://docs.astral.sh/uv/) 创建，路径：`bridge_src/.venv/`。

**Windows PowerShell：**

```powershell
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\bridge_src
.\.venv\Scripts\Activate.ps1
```

**Windows CMD：**

```cmd
cd E:\20260409project\GraphRAG-Agent1\GraphRAG-Agent\bridge_src
.venv\Scripts\activate.bat
```

**Linux / macOS：**

```bash
cd bridge_src
source .venv/bin/activate
```

激活成功后，提示符前应出现 `(.venv)`。确认 Python 来自本环境：

```bash
python -c "import sys; print(sys.prefix)"
# 应输出 .../bridge_src/.venv
```

## 首次环境准备（仅需一次）

```powershell
cd bridge_src
uv venv --python 3.12
# Bridge 脚本仅依赖标准库，无需额外 pip 安装
# 但需确保上下游环境已就绪：
#   mineru_mvp/.venv  + mineru-mvp/.env
#   langextract_src/.venv + langextract_src/.env
```

## 可视化 Web 工具

在**已激活 `bridge_src/.venv`** 的前提下启动：

```powershell
python run_visualizer.py
# 浏览器打开 http://127.0.0.1:8766
```

功能：
- 上传 PDF → 自动触发 MinerU + BridgePipeline 全链路
- SSE 实时展示解析日志与抽取结果
- vis-network 渲染 `nodes.json` / `edges.json` 知识图谱

依赖安装（首次）：

```powershell
uv pip install -r requirements-web.txt
```

## 常用命令

**运行 BridgePipeline MVP**（使用已有 MinerU 输出，需先激活本环境）：

```powershell
python run_bridge_mvp.py --mineru-dir ../mineru-mvp/output/sample --stem sample
```

**校验 Bridge 输出：**

```powershell
python verify_bridge_output.py output/sample
```

**完整链路（需先分别完成 MinerU 解析）：**

```powershell
# 1. MinerU 阶段（mineru_mvp/.venv）
cd ../mineru_mvp && .\.venv\Scripts\Activate.ps1
cd ../mineru-mvp && python run_mvp.py --input samples/sample.pdf --output output/sample
deactivate

# 2. Bridge 阶段（bridge_src/.venv）
cd ../bridge_src && .\.venv\Scripts\Activate.ps1
python run_bridge_mvp.py --mineru-dir ../mineru-mvp/output/sample --stem sample
```

## 目录关系

| 路径 | 用途 |
|------|------|
| `bridge_src/` | Bridge 独立虚拟环境、编排脚本、输出目录 |
| `bridge_src/run_bridge_mvp.py` | **MVP 主入口** |
| `bridge_src/output/{stem}/` | Bridge 实测产出（6 个文件） |
| `mineru-mvp/output/{stem}/` | MinerU 上游输入 |
| `langextract_src/.venv` | LangExtract 子进程执行环境 |
| `docs/bridge-pipeline-specification-v1.0.md` | Pipeline 完整规范 |

## 架构简述

BridgePipeline 是 GraphRAG **索引阶段核心流程**：读取 MinerU 解析结果 → 适配为 LangExtract 纯文本 → 调用 DeepSeek 抽取实体 → 合并布局溯源信息 → 输出 `bridge_index.json` 供 GraphRAG 索引消费。

## 参考

- Bridge 规范：`docs/bridge-pipeline-specification-v1.0.md`
- MinerU 规范：`docs/mineru-pipeline-specification.md_v1.0.md`
- LangExtract 规范：`docs/langextract_specification-v1.0.md`
