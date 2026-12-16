# 变更记录 · Changelog

本文件记录 GraphRAG Studio 的可交付变更。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循语义化约定；尚未发布的内容置于 `Unreleased`。

## [Unreleased]

### Added

- `LICENSE`：以 MIT 许可证公开源码。
- `docs/ARCHITECTURE.md`：系统分层架构图、索引与问答时序图，以及三隔离 venv、文件契约、SSE 的设计决策说明。
- `docs/demo/README.md`：真实前端路由、可访问地址、无需密钥的 health `curl` 示例与待补真实截图清单。
- `backend/tests/test_offline.py`：纯标准库离线检查，覆盖仓库结构、文档章节、环境变量占位符与配置纯函数。
- `ci/github-actions/ci.yml`：push / PR 时执行 `compileall` 语法检查与离线测试，不依赖任何 API Key 或外部服务。
- `CONTRIBUTING.md`、`SECURITY.md`、`ATTRIBUTIONS.md`：贡献、安全报告与第三方依赖归属说明。

### Changed

- `README.md`：新增静态徽章、测试 / 演示材料 / 致谢章节，许可说明改为 MIT 并链接 `LICENSE`；原有功能与快速开始内容保持不变。

## [1.0.0]

初始公开版本，功能范围以仓库现有源码为准：

- FastAPI 后端：健康检查、文档上传与 CRUD、知识图谱资源、索引任务与 SSE 事件流、Agentic 问答接口。
- React 前端：文档库、上传与索引、工作台（图谱 / 原文 / 问答）、任务详情、设置与 404 页面。
- 索引流水线：MinerU 文档解析（L0）、BridgePipeline 适配与 LangExtract 结构化抽取（L1–L4）、`kg_index.json` 构建（L5）。
- 查询链路：LangGraph Agent 工具调用；无密钥或依赖缺失时降级为关键词检索并生成引文。
- 存储：基于扁平 JSON 文件的 DocumentStore 与 JobStore，无数据库依赖。
- 进程模型：后端、MinerU、LangExtract 三个独立 venv，通过子进程与文件契约协作。
