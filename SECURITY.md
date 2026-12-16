# 安全策略 · Security Policy

## 一、支持的版本

仅 `main` 分支的最新代码接受安全修复。旧提交与本地修改不在支持范围内，请升级后再报告问题。

## 二、报告漏洞

请通过 GitHub 仓库的 **Security → Report a vulnerability** 提交私有安全报告，不要在公开 Issue、讨论区或 PR 中披露漏洞细节、密钥或受影响数据。报告请尽量包含：

- 受影响组件与文件路径（例如 `backend/app/api/v1/...`、`frontend/src/...`）
- 触发条件与最小复现步骤
- 潜在影响与建议修复方向

维护者会在确认后通过同一私有渠道沟通修复与披露时间。

## 三、凭据与数据处理

- 仓库中的 `.env.example` 只含占位符；真实密钥仅保存在本地 `.env`，该文件已被 `.gitignore` 排除。
- 不要把 MinerU Token、DeepSeek / OpenAI Key 或任何真实业务文档提交到仓库；日志与截图中如出现密钥或隐私内容，请先脱敏。
- 演示材料使用自有数据，截图前确认画面中不含密钥、内部地址或个人身份信息。
- 上传文件大小限制由 `MAX_UPLOAD_BYTES` 控制，后端校验扩展名白名单；处理不可信文档时仍建议在隔离环境中运行。

## 四、依赖安全

- 后端依赖见 `backend/requirements.txt`，前端依赖见 `frontend/package.json` / `package-lock.json`。
- 升级依赖时优先修复已知漏洞，并运行 `python -m compileall -q backend/app` 与离线测试确认无回归。
- 第三方组件的名称、官网与许可证登记在 [ATTRIBUTIONS.md](ATTRIBUTIONS.md)。
