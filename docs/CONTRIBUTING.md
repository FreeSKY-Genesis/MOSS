# 贡献指南

感谢关注 MOSS。这个仓库当前处于早期工程验证阶段，贡献重点是让语音主链路、视觉、Agent、记忆和自我进化能力保持可验证、可维护，而不是提前堆叠功能。

## 开始之前

请先阅读：

1. `../AGENTS.md`：仓库级开发边界和安全要求。
2. `../README.md`：项目定位、当前状态和常用命令。
3. `project_overview.md`：项目总图和近期优先级。
4. `project_status.md`：已实现、待验证、未实现能力清单。
5. 你要修改目录中最接近的 `AGENT.md` 和 `README.md`。

## 开发原则

- 保持 `scripts/run_dev.py` 和 `moss.main.run_dev()` 可独立启动。
- 行为变更必须补测试，或说明无法自动化验证的原因。
- 单元测试不得依赖真实硬件、API key、模型下载或网络。
- 配置项优先放入 `configs/*.yaml` 或 `.env`，不要写死在代码里。
- 入口脚本如果会调用模型服务或读取 API key，必须先加载根目录 `.env`。
- 不把待验证能力写成已稳定，不把占位目录写成已实现。
- 不新增部署、systemd 或边缘健康检查的假实现；这些能力当前明确暂缓。

## 本地环境

MOSS 需要 Python 3.10+。

```bash
python3 -m pip install -r requirements.txt
```

准备 `.env` 时请从 `.env.example` 开始，只填写本地环境变量。不要提交 `.env` 或任何真实密钥。

## 常用验证

纯逻辑自动化测试：

```bash
python3 -m pytest -q
```

数据库迁移检查：

```bash
python3 scripts/init_db.py
```

硬件冒烟检查需要本机设备权限，不应放进 CI：

```bash
python3 scripts/check_audio.py
python3 scripts/check_tts.py
python3 scripts/check_camera.py
```

## Pull Request 要求

提交 PR 前请确认：

- 已阅读并遵守相关 `AGENT.md`。
- Commit message 使用 `type: summary` 格式，例如 `docs: add github repository framework`。
- 没有提交 `.env`、API key、真实音频、图片、日志、SQLite 数据库或 `data/` 运行时数据。
- 已运行相关测试，或在 PR 中说明未运行原因。
- 如果修改了配置、命令、公共接口或能力状态，已同步更新 `../README.md` 或本目录下相关文档。
- 文档继续区分“已实现”“待验证”“未实现”。

## 适合优先贡献的方向

- 提升现有纯逻辑测试覆盖。
- 修复主链路、Agent、记忆、日志、storage、evolve 中可复现的问题。
- 完善真实硬件或真实服务的验收记录。
- 改进错误提示和配置默认值。

暂不优先：

- Orange Pi 部署脚本、systemd service、边缘健康检查。
- 端侧重型训练、自动下载模型权重、未验收 adapter 自动上线。
- 需要真实 API、真实硬件或网络才能通过的单元测试。
