# 支持说明

MOSS 当前是早期个人机器人原型，不是稳定产品。提问或报错前请先确认问题属于代码、配置、文档还是本机硬件/权限环境。

## 获取帮助前

请先阅读：

- `../README.md`
- `project_overview.md`
- `project_status.md`
- `development_workflow.md`
- 相关模块目录下的 `README.md`

然后运行不依赖硬件和 API key 的基础检查：

```bash
python3 -m pytest -q
```

## 如何提问

创建 Issue 时请说明：

- 操作系统和 Python 版本。
- 执行的命令。
- 期望结果和实际结果。
- 相关配置项名称，不要贴真实密钥。
- 是否涉及真实麦克风、音箱、摄像头、API key 或网络服务。
- 最小复现步骤。

## 不要公开

不要在 Issue、PR 或讨论中粘贴：

- `.env` 内容。
- API key、token、cookie、Authorization header。
- 真实用户音频、图片、日志、SQLite 数据库。
- `data/` 下的运行时数据或导出数据。

## 当前边界

已确认重点是 Mac 端开发主链路。真实摄像头、真实 VLM、外部网络工具、长期运行、Orange Pi 部署和边缘健康检查仍需单独验收或暂缓实现。
