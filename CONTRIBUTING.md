# 贡献指南 · Contributing

感谢你关注 GraphRAG Studio。本项目欢迎 bug 报告、文档改进与功能补丁。提交前请阅读以下约定。

## 一、开发环境

- Python 3.12+、Node.js 18+、[uv](https://docs.astral.sh/uv/)
- 后端：`cd backend && uv venv .venv && uv pip install -r requirements.txt`
- 前端：`cd frontend && npm install`
- 索引链路还需两个独立子环境：`mineru-mvp/` 与 `langextract_src/`（各目录含 `requirements.txt` 或安装说明）
- 复制各目录的 `.env.example` 为 `.env` 后填入自有密钥。`.env` 已被 Git 忽略，**不要提交任何密钥**。

## 二、改动范围与约定

- 新增功能前先在项目 Issue 中说明动机与接口影响，避免与已有路线图冲突。
- 后端 API 变更请同步更新 `docs/multimodal-rag-backend-api-specification-v1.0.md`；流水线阶段变更请同步更新 `docs/ARCHITECTURE.md`。
- 保持三隔离 venv 与文件契约：不要将 MinerU / LangExtract 的依赖写入 `backend/requirements.txt`，也不要在流水线阶段之间引入进程内共享状态。
- 前端新增页面需在 `frontend/src/App.tsx` 注册路由，并在 `docs/demo/README.md` 更新演示说明。
- 不要提交构建产物、虚拟环境、运行时 `storage/` 数据或真实业务文档。

## 三、测试

提交前至少运行离线检查：

```bash
python -m pytest backend/tests/test_offline.py -q
# 或（未安装 pytest 时）
python -m unittest discover -s backend/tests -p "test_offline.py" -v
python -m compileall -q backend/app
```

如修改了 API 行为，请在具备后端依赖的环境中补充并运行 `backend/tests/test_api.py`。涉及真实索引链路的验证需要自有 MinerU / DeepSeek 密钥，请仅在本地进行，不要把结果密钥或日志中的隐私内容提交到仓库。

## 四、提交与 Pull Request

- 提交信息使用语义化前缀，例如 `docs: ...`、`test: ...`、`feat: ...`、`fix: ...`，正文说明动机与影响。
- 一个提交聚焦一件事；避免混入无关格式化或与议题无关的改动。
- PR 描述请包含：解决的问题、主要改动、验证命令与结果、是否影响现有 API 或文件格式。
- CI 只执行语法编译与离线测试，不访问外部服务；PR 中的密钥相关配置应继续留空或使用占位符。

## 五、许可证

贡献内容默认视为以仓库 [MIT 许可证](LICENSE) 授权。第三方依赖与素材请在 [ATTRIBUTIONS.md](ATTRIBUTIONS.md) 中登记名称、链接与许可证。
