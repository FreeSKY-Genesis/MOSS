# GitHub Actions

本目录只放 GitHub Actions workflow。

当前 workflow：

- `ci.yml`：在 pull request 和 `main`/`master` push 上安装依赖并运行 `python -m pytest -q`。

CI 只验证纯逻辑测试，不运行需要真实麦克风、音箱、摄像头、API key、模型下载或网络服务的脚本。
