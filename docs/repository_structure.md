# GitHub 仓库结构

本文档说明 MOSS 按标准 GitHub/Python 仓库方式组织后的目录职责。当前阶段只整理仓库框架，不移动业务代码，不改变构建或运行逻辑。

## 顶层结构

```text
.
├── .github/                 # GitHub 平台元数据：CI、Issue 模板、PR 模板、Dependabot
├── .ai/                     # AI Coding Agent 规则
├── .vscode/                 # 本地编辑器配置
├── configs/                 # YAML 运行配置
├── data/                    # 本地运行时数据骨架，不提交真实数据
├── deploy/                  # 未来 Orange Pi 部署边界，当前暂缓实现
├── docs/                    # 系统设计、状态、流程和验收文档
├── moss/                    # Python 主包
├── scripts/                 # 薄入口脚本和自检脚本
├── tests/                   # pytest 自动化测试
├── .editorconfig            # 编辑器基础格式约定
├── .env.example             # 环境变量示例，不含真实密钥
├── .gitattributes           # Git 文本/二进制文件处理规则
├── .gitignore               # 忽略本地密钥、缓存、日志和运行时数据
├── AGENTS.md                # AI Coding Agent 仓库入口规则
├── AGENT.md                 # 兼容旧工具的单数入口规则
├── CHANGELOG.md             # 变更日志
├── CODE_OF_CONDUCT.md       # 行为准则
├── CONTRIBUTING.md          # 贡献指南
├── LICENSE                  # 开源许可证
├── PROJECT.md               # 项目总图
├── README.md                # 项目首页
├── SECURITY.md              # 安全策略
├── SUPPORT.md               # 支持说明
├── pyproject.toml           # Python 项目元数据和 pytest 配置
└── requirements.txt         # Python 依赖
```

## GitHub 仓库文件分级

GitHub 技术上不强制要求仓库必须包含某个文件；一个空仓库也可以存在。但标准开源仓库通常会补齐以下几类文件。

### 核心入口

- `README.md`：项目介绍、快速开始、当前状态。
- `LICENSE`：许可证。
- `.gitignore`：忽略本地密钥、缓存、构建产物和运行时数据。

### 社区健康文件

- `CONTRIBUTING.md`：贡献流程。
- `CODE_OF_CONDUCT.md`：行为准则。
- `SECURITY.md`：安全问题报告和敏感数据规则。
- `SUPPORT.md`：获取帮助的方式和边界。
- `CHANGELOG.md`：变更记录。

### 仓库行为配置

- `.editorconfig`：编辑器格式约定。
- `.gitattributes`：Git 文本/二进制和换行规则。
- `.github/CODEOWNERS`：代码归属和 review 默认负责人。
- `.github/dependabot.yml`：依赖更新配置。
- `.github/release.yml`：GitHub release notes 分类配置。
- `.github/labels.yml`：标签标准清单，供维护者或标签同步工具使用。

### 协作模板和自动化

- `.github/ISSUE_TEMPLATE/`：Issue 表单。
- `.github/PULL_REQUEST_TEMPLATE.md`：PR 模板。
- `.github/DISCUSSION_TEMPLATE/`：Discussion 模板。
- `.github/workflows/`：GitHub Actions workflow。

## `.github/` 应该放什么

只放 GitHub 平台会自动读取或用于协作流程的内容：

- `workflows/ci.yml`：GitHub Actions 自动测试。
- `workflows/README.md`：workflow 说明。
- `ISSUE_TEMPLATE/`：Bug、功能请求、文档问题模板。
- `PULL_REQUEST_TEMPLATE.md`：PR 检查清单。
- `dependabot.yml`：依赖更新配置。
- `CODEOWNERS`：默认 review 负责人。
- `DISCUSSION_TEMPLATE/`：GitHub Discussions 模板。
- `labels.yml`：标准标签清单。
- `release.yml`：release notes 分类配置。

不要把项目文档、代码、配置或运行数据放进 `.github/`。

## 根目录应该放什么

根目录保留仓库入口和社区健康文件：

- `README.md`、`PROJECT.md`：让新读者理解项目目标和状态。
- `LICENSE`：许可证。
- `CONTRIBUTING.md`、`SECURITY.md`、`SUPPORT.md`、`CODE_OF_CONDUCT.md`：标准 GitHub 仓库协作文档。
- `CHANGELOG.md`：面向用户和贡献者的变化记录。
- `.gitignore`、`.gitattributes`、`.editorconfig`：仓库行为和格式约定。
- `pyproject.toml`、`requirements.txt`：Python 项目配置和依赖入口。

## 代码和工程目录

- `moss/` 是主 Python 包，保持所有运行时逻辑在包内。
- `scripts/` 是薄入口，复杂逻辑应复用 `moss/`。
- `configs/` 存放可调参数和服务 provider 配置，不写真实密钥。
- `tests/` 存放自动化测试，不依赖真实硬件、API key、模型下载或网络。
- `docs/` 存放中文工程文档，必须区分已实现、待验证和未实现。
- `data/` 只保留目录骨架和说明，不提交真实运行数据。
- `deploy/` 当前只保留边界说明，不新增假部署实现。

## 当前不做的整理

为了不影响已跑通的主链路，本次不做以下动作：

- 不把 `moss/` 移到 `src/`。
- 不改 `pyproject.toml` 的构建配置。
- 不拆分依赖文件。
- 不改入口脚本。
- 不新增部署脚本或 systemd service。

如果后续要做包发布或 CI/CD 发布流程，再单独评估 `src/` 布局、构建后端、lint/type-check 工具和 release workflow。
