# AI Career OS Bridge

## 网页版（推荐）

现在可以通过浏览器完成主要流程，不需要输入 Career OS 命令：

1. 在资源管理器中打开本项目目录。
2. 右键 `启动网页.ps1`，选择“使用 PowerShell 运行”。
3. 浏览器会自动打开 AI Career OS。

首次启动会自动创建 Python 3.12 虚拟环境并安装依赖，所需时间通常比后续启动更长。

网页版提供：

- 上传 PDF、DOCX、TXT、Markdown、RTF 格式的职位 JD。
- 提取文字预览和人工确认，扫描版 PDF 需要预先 OCR。
- 使用 DeepSeek 识别岗位技能并生成目标技能地图。
- 在网页填写职业能力评估，不需要编辑 JSON。
- 生成、查看、下载并人工确认 8–12 周学习路线。
- 调用 DeepWiki 分析公开 GitHub 仓库。
- 调用 Resume Matcher 完成简历与 JD 匹配。

网页产生的工作数据默认保存到 `data/web/`；确认后的路线保存到
`data/exports/current-roadmap.json`。

AI Career OS Bridge 是一个面向测试开发工程师、AI 测试工程师等技术岗位的个人职业成长系统。它把招聘 JD、个人能力证据、学习路线、代码仓库学习、简历匹配和每周复盘连接成一条可审计、可确认、可持续更新的工作流。

本仓库不是一个新的通用 AI 平台，也不包含图形化 Web 前端。它是整个 AI Career OS 的 Python 连接层和命令行入口，负责数据校验、流程编排、AI 调用以及与 DeepWiki、Resume Matcher、Obsidian 的集成。

## 系统能做什么

- 导入和去重岗位 JD，统计目标岗位技能覆盖率并生成技能地图。
- 使用 DeepSeek 从原始 JD 正文提取结构化技能、职责和经验要求。
- 根据自评、测验、项目和工作案例生成有证据支持的个人技能画像。
- 比较目标技能与当前能力，生成确定性的技能差距排序或 8 至 12 周 AI 学习路线。
- 生成职业能力问卷，并在用户确认后启用个性化路线图。
- 根据学习任务、实际投入和阻塞情况生成周复盘及待确认的 Mentor 建议。
- 使用 DeepWiki 分析公开 GitHub 仓库，输出模块、阅读顺序、架构图和不确定项。
- 使用 Resume Matcher 完成简历上传、JD 上传和 ATS 定制预览。
- 通过 Obsidian Local REST API 安全更新 Vault 中的自动生成区块。
- 在外部笔记写入失败时保留本地结果，避免工作成果丢失。

## 整体架构

```mermaid
flowchart LR
    U["用户 / CLI"] --> C["career_os_bridge.cli"]

    C --> W["Workflows 工作流编排"]
    W --> S["Services 领域服务"]
    S --> M["Pydantic Schemas 数据模型"]

    W --> A["Adapters 外部适配器"]
    A --> DS["DeepSeek\n结构化 AI"]
    A --> DW["DeepWiki\n仓库分析"]
    A --> RM["Resume Matcher\n简历匹配"]
    A --> OB["Obsidian REST\n知识库同步"]

    W --> F["JSON / Markdown\n本地文件与历史快照"]
    F --> OB
```

代码采用四层结构：

| 层 | 目录 | 职责 |
|---|---|---|
| CLI | `src/career_os_bridge/cli.py` | 参数解析、依赖装配、用户入口 |
| Workflows | `src/career_os_bridge/workflows/` | 串联文件、服务和外部适配器 |
| Services | `src/career_os_bridge/services/` | JD、技能评估、路线、Mentor 等领域逻辑 |
| Schemas | `src/career_os_bridge/schemas/` | Pydantic 数据模型和业务约束 |
| Adapters | `src/career_os_bridge/adapters/` | DeepSeek、DeepWiki、Resume Matcher、Obsidian 接口 |

### 核心业务数据流

```mermaid
flowchart TD
    JD["岗位 JD"] --> E["AI 提取或结构化导入"]
    E --> SM["目标技能地图"]

    SM --> Q["职业能力问卷"]
    EV["自评 / 测验 / 项目证据"] --> Q
    Q --> P["个人技能画像"]

    SM --> G["技能差距"]
    P --> G
    G --> R["8-12 周学习路线"]
    R --> CF["用户确认"]
    CF --> CR["当前路线 + 历史快照"]

    CR --> T["每周任务与学习记录"]
    T --> MR["Mentor 周复盘"]
    MR --> PC["待确认调整建议"]
```

系统的重要安全约束是：AI 可以生成建议，但不能在未经用户确认时直接替换正式路线；Mentor 只能建议调整尚未开始的 `todo` 任务。

## 技术路线

### 核心技术

- Python 3.12+：主运行环境。
- Pydantic 2：数据校验、结构化 AI 输出约束和跨流程契约。
- `argparse`：零额外依赖的 CLI。
- `urllib`：DeepSeek 和本地服务 HTTP 调用。
- JSON + Markdown：透明、可迁移、方便审计的持久化格式。
- Obsidian：个人知识库和人工确认界面。
- `unittest`：测试先行的自动化测试。

### 设计原则

1. 证据优先：没有证据的自评置信度不会超过 `0.5`。
2. 人工确认：路线替换和 Mentor 调整不会静默生效。
3. 结果可追溯：技能地图保留支持结论的 JD ID，路线保留历史快照。
4. 本地优先：核心中间结果使用本地 JSON/Markdown 保存。
5. 外部服务可替换：第三方能力通过 Adapter 隔离。
6. 安全写入：Obsidian 只能访问配置的 Vault 子目录，并只替换标记的自动生成区块。
7. 测试先行：新功能先编写失败测试，再实现最小代码。

## 项目结构

```text
career_journey/
├── src/career_os_bridge/
│   ├── adapters/          # DeepSeek、DeepWiki、Resume Matcher、Obsidian
│   ├── schemas/           # JD、画像、路线、问卷、Mentor 数据模型
│   ├── services/          # 领域计算与 AI 服务
│   ├── workflows/         # 文件级和业务级流程
│   ├── cli.py             # CLI 入口
│   └── config.py          # .env 和运行配置
├── tests/                 # 单元、契约和工作流测试
├── examples/              # 可直接使用的输入示例
├── config/                # 技能别名配置
├── data/                  # 评估状态和本地输出
├── AI-Career-OS/          # 示例 Obsidian Vault 结构
├── scripts/               # 演示和同步脚本
├── pyproject.toml
├── .env.example
└── AI_CAREER_OS_V0.1_TECHNICAL_DESIGN.md
```

`data/exports/` 默认被 Git 忽略，适合保存包含个人数据或 AI 结果的本地输出。

## 新手快速开始

以下命令以 Windows PowerShell 为例。

### 1. 准备 Python

项目要求 Python 3.12 或更高版本：

```powershell
python --version
```

如果系统中的 `python` 指向旧版本，请在后续命令中改用 Python 3.12 可执行文件的完整路径。

### 2. 创建虚拟环境并安装项目

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

安装后可以使用：

```powershell
career-os --help
```

如果暂时不想安装，也可以从源码运行：

```powershell
$env:PYTHONPATH = "src"
python -m career_os_bridge.cli --help
```

本文后续统一使用源码运行方式；已执行 `pip install -e .` 的用户可以把 `python -m career_os_bridge.cli` 替换为 `career-os`。

### 3. 运行测试

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

不连接外部服务也可以运行完整单元测试。当前测试覆盖领域模型、文件工作流、CLI 和外部接口契约。

### 4. 运行第一个本地流程

使用仓库内的结构化 JD 示例生成目标技能地图：

```powershell
$env:PYTHONPATH = "src"
python -m career_os_bridge.cli build-skill-map `
  --jobs examples/jd_samples.json `
  --aliases config/skill_aliases.example.json `
  --output data/exports/quickstart
```

输出：

```text
data/exports/quickstart/target-skill-map.json
data/exports/quickstart/target-skill-map.md
```

这一步不需要 API Key，也不需要启动任何外部服务。

## 配置 AI 和外部服务

复制环境变量模板：

```powershell
Copy-Item .env.example .env
```

根据需要填写 `.env`：

```env
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-pro
CAREER_OS_REQUEST_TIMEOUT_SECONDS=60
CAREER_OS_MAX_RETRIES=2
CAREER_OS_MONTHLY_BUDGET_CNY=100

OBSIDIAN_API_KEY=
OBSIDIAN_BASE_URL=https://127.0.0.1:27124
OBSIDIAN_VAULT_ROOT=AI-Career-OS

DEEPWIKI_BASE_URL=http://127.0.0.1:8001
RESUME_MATCHER_BASE_URL=http://127.0.0.1:8000
```

- 只有 AI 工作流需要 `DEEPSEEK_API_KEY`。
- 只有 Obsidian 同步需要 `OBSIDIAN_API_KEY`。
- DeepWiki 和 Resume Matcher 是独立项目，需要分别启动服务。
- `.env` 已被 Git 忽略，绝对不要提交它。
- `.env.example` 只能包含空值或虚假占位符，不能写入真实密钥。

配置外部服务后运行健康检查：

```powershell
$env:PYTHONPATH = "src"
python -m career_os_bridge.cli doctor --env-file .env
```

正常输出类似：

```text
deepwiki: ok
resume-matcher: ok
obsidian: ok
```

未使用的服务可以保持未启动；只有执行对应命令时才是阻塞项。

## 推荐的完整使用流程

### 第一步：准备或提取 JD

如果已经有结构化 JD，直接使用 `examples/jd_samples.json` 的格式。

如果只有原始 JD 正文，调用 DeepSeek 提取：

```powershell
python -m career_os_bridge.cli extract-jds `
  --input examples/raw_jd_samples.json `
  --output data/exports/extracted-jds.json `
  --env-file .env
```

原始输入是 JSON 数组，每项至少需要 ID、标题、来源、采集日期和 `raw_text`。

### 第二步：生成目标技能地图

```powershell
python -m career_os_bridge.cli build-skill-map `
  --jobs data/exports/extracted-jds.json `
  --aliases config/skill_aliases.example.json `
  --output data/exports/career
```

系统会：

- 规范化 JD 空白并计算 SHA-256 哈希。
- 删除重复 JD。
- 按技能别名合并同义词。
- 使用岗位覆盖率而不是简单出现次数计算技能优先级。
- 保留支持每项技能结论的 JD ID。

### 第三步：创建职业能力问卷

```powershell
python -m career_os_bridge.cli start-career-assessment `
  --source data/exports/career/target-skill-map.json `
  --source-type jd `
  --label "AI 测试工程师" `
  --output data/assessments/my-ai-test-assessment
```

生成：

```text
questionnaire.json    # 机器可读问卷
questionnaire.md      # 方便人工阅读
answers.json          # 待填写答案模板
```

打开 `answers.json`，至少填写每项技能的 `self_level`。如有测验、独立项目或工作案例，请一并填写；这些证据会提高画像可信度。

### 第四步：提交评估并生成待确认路线

```powershell
python -m career_os_bridge.cli submit-career-assessment `
  --answers data/assessments/my-ai-test-assessment/answers.json `
  --skills data/exports/career/target-skill-map.json `
  --output data/assessments/my-ai-test-assessment/result `
  --weekly-hours 8 `
  --weeks 8 `
  --version assessment-0.1.0 `
  --env-file .env
```

生成：

```text
learner-profile.json  # 有证据和置信度的技能画像
pending-roadmap.json  # 尚未正式启用的 AI 路线
state.json            # 当前评估状态
```

路线必须为 8 至 12 周。系统会校验阶段技能数量、周次重叠、任务时间、验收标准和证据笔记位置。

### 第五步：人工确认路线

检查 `pending-roadmap.json`，确认内容合理后执行：

```powershell
python -m career_os_bridge.cli confirm-career-assessment `
  --assessment data/assessments/my-ai-test-assessment/result `
  --current-roadmap data/exports/current-roadmap.json `
  --history data/exports/roadmap-history
```

如果已有当前路线，系统会先把旧版本保存到历史目录，再启用新路线。

### 第六步：每周复盘

确定性复盘命令接受 `LearningTask` JSON 数组：

```powershell
python -m career_os_bridge.cli weekly-review `
  --tasks data/exports/tasks.json `
  --blocked task-2 task-5 `
  --output data/exports/weekly-review.json
```

AI Mentor 复盘还需要学习日志和 DeepSeek：

```powershell
python -m career_os_bridge.cli ai-weekly-review `
  --tasks data/exports/tasks.json `
  --logs data/exports/learning-logs.json `
  --blocked task-2 `
  --output data/exports/pending-mentor-review.json `
  --env-file .env
```

AI Mentor 只生成待确认建议，不会直接修改已经开始或完成的任务。

## 其他常用命令

### 只生成技能差距排序

不调用 AI，按照前置依赖和岗位覆盖率排序：

```powershell
python -m career_os_bridge.cli build-roadmap `
  --skills data/exports/career/target-skill-map.json `
  --profiles data/exports/learner-profile.json `
  --output data/exports/ranked-skill-gaps.json
```

### 直接生成 AI 路线

```powershell
python -m career_os_bridge.cli build-ai-roadmap `
  --skills data/exports/career/target-skill-map.json `
  --profiles data/exports/learner-profile.json `
  --output data/exports/current-roadmap.json `
  --history data/exports/roadmap-history `
  --weekly-hours 8 `
  --weeks 8 `
  --version roadmap-0.1.0 `
  --env-file .env
```

### DeepWiki 仓库学习

只接受无凭据、无查询参数的公开 `https://github.com/<owner>/<repo>` URL：

```powershell
python -m career_os_bridge.cli analyze-repo `
  --repository https://github.com/githubtraining/hellogitworld `
  --goal "学习项目结构和测试方法" `
  --output data/exports/repo-analysis.json `
  --env-file .env
```

输出包含仓库摘要、模块路径、推荐阅读顺序、不确定项以及基于已验证模块生成的 Mermaid 图。分析过程不会执行目标仓库代码。

### Resume Matcher 简历匹配

```powershell
python -m career_os_bridge.cli match-resume `
  --resume examples/smoke_resume.txt `
  --jd examples/smoke_jd.txt `
  --output data/exports/resume-match.json `
  --env-file .env
```

当前输入为 UTF-8 纯文本。适配器会在内存中封装为 DOCX，再依次调用：

```text
POST /api/v1/resumes/upload
POST /api/v1/jobs/upload
POST /api/v1/resumes/improve/preview
```

输出包括 ATS 分数、识别技能、缺失关键词和改进建议。该流程只生成预览，不会确认或保存定制简历。

### Obsidian 同步

先安装并启用 Obsidian Local REST API 插件，把 API Key 写入 `.env`，然后执行：

```powershell
python -m career_os_bridge.cli sync-obsidian `
  --source examples/obsidian_smoke.md `
  --note Integration/CLI-Smoke-Test.md `
  --env-file .env
```

`--note` 是相对于 `OBSIDIAN_VAULT_ROOT` 的路径。绝对路径和包含 `..` 的越界路径会被拒绝。

笔记使用以下标记保护人工内容：

```markdown
<!-- career-os:auto:start -->
自动生成内容
<!-- career-os:auto:end -->
```

同步只替换这一段；标记之外的手写正文保持不变。

## CLI 命令索引

| 命令 | 是否需要 AI/外部服务 | 用途 |
|---|---|---|
| `build-skill-map` | 否 | 从结构化 JD 生成技能地图 |
| `extract-jds` | DeepSeek | 从原始 JD 提取结构化数据 |
| `build-profile` | 否 | 从评估答案生成个人画像 |
| `build-roadmap` | 否 | 生成确定性技能差距排序 |
| `build-ai-roadmap` | DeepSeek | 生成 8 至 12 周 AI 路线 |
| `weekly-review` | 否 | 汇总任务完成情况 |
| `ai-weekly-review` | DeepSeek | 生成待确认 Mentor 建议 |
| `start-career-assessment` | 否 | 创建职业能力问卷 |
| `submit-career-assessment` | DeepSeek | 生成画像和待确认路线 |
| `confirm-career-assessment` | 否 | 启用路线并保存历史版本 |
| `analyze-repo` | DeepWiki | 分析公开 GitHub 仓库 |
| `match-resume` | Resume Matcher | 生成 ATS 匹配预览 |
| `sync-obsidian` | Obsidian REST | 更新 Vault 笔记自动区块 |
| `doctor` | 已配置的外部服务 | 检查服务可用性 |

查看任意命令的完整参数：

```powershell
python -m career_os_bridge.cli <command> --help
```

## 数据与模型约束

- 技能等级范围为 `0-5`。
- 没有证据的画像置信度上限为 `0.5`。
- 学习任务必须包含技能、预计时间、验收标准和证据笔记位置。
- AI 路线必须为 `8-12` 周。
- 每个路线阶段最多聚焦 5 项技能，阶段周次不能重叠。
- 技能依赖存在循环时，确定性路线生成会拒绝继续。
- Mentor 只能建议调整 `todo` 任务。
- GitHub 仓库分析只接受公开 HTTPS 地址。
- Obsidian 写入只能发生在配置的 Vault 根目录内。

## 安全与隐私

- 不要提交 `.env`、真实简历、原始个人 JD、学习日志或外部服务数据库。
- 不要把 API Key 放入 `.env.example`、测试夹具、日志或报错消息。
- 如果密钥曾进入可提交文件，应在服务提供商侧立即轮换；删除文件内容并不能使旧密钥失效。
- Resume Matcher smoke 示例不包含真实个人信息，正式使用时请自行评估本地服务的数据保存策略。
- 不要将整个 Obsidian Vault 发送给 LLM，只提供当前任务需要的最小片段。
- DeepWiki 只分析仓库内容，不会执行被分析仓库中的代码。

## 测试与开发

运行全部测试：

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

只运行某类测试：

```powershell
python -m unittest tests.test_cli -v
python -m unittest tests.test_external_adapters -v
python -m unittest tests.test_assessment_workflow -v
```

开发新功能时遵循：

1. 添加一个描述预期行为且当前失败的测试。
2. 运行测试确认红灯。
3. 实现最小修改使测试通过。
4. 运行完整测试集。
5. 在所有测试通过的前提下重构。

## 常见问题

### `ModuleNotFoundError: No module named 'career_os_bridge'`

项目尚未安装，且没有设置源码路径。任选一种方式：

```powershell
python -m pip install -e .
```

或：

```powershell
$env:PYTHONPATH = "src"
```

### `DEEPSEEK_API_KEY is required for AI workflows`

需要 AI 的命令未读取到密钥。检查 `.env` 是否存在、Key 是否填写，以及命令是否带有正确的 `--env-file`。

### `doctor` 显示服务 `unavailable`

- DeepWiki 默认检查 `http://127.0.0.1:8001/health`。
- Resume Matcher 默认检查 `http://127.0.0.1:8000/api/v1/health`。
- Obsidian 默认检查 `https://127.0.0.1:27124`，并需要有效 API Key。
- 确认服务已启动、端口未被其他程序占用、`.env` 地址与实际服务一致。

### Windows 中 `python` 版本不正确

PowerShell 可能优先找到旧版 Python。运行：

```powershell
Get-Command python -All
```

然后使用 Python 3.12+ 的完整路径创建虚拟环境或运行命令。

### Obsidian 使用自签名证书

适配器只对 `127.0.0.1`、`localhost` 和 `::1` 允许本地自签名证书；远程 HTTPS 服务仍执行正常证书校验。

### Resume Matcher 匹配时间较长

简历上传后服务端需要调用 LLM 解析并生成预览，真实流程可能需要数十秒。先用 `doctor` 确认服务健康，再检查 Resume Matcher 后端日志。

## 当前边界

- 当前主要交互入口是 CLI 和 Obsidian，没有 Web UI。
- JD 的正式批量输入以 JSON 为主，尚未直接支持招聘网站 URL、CSV 或通用 Markdown 导入。
- 成本控制已有预算阈值领域逻辑，但真实 token 价格、持久化月度账本和全工作流拦截尚未全部接通。
- 外部服务升级可能改变 API 契约，升级 DeepWiki 或 Resume Matcher 后应先运行契约测试和 smoke test。
- 仓库中的示例数据用于验证流程，不应当作真实岗位市场结论。

## 进一步阅读

- `AI_CAREER_OS_V0.1_TECHNICAL_DESIGN.md`：完整技术设计、Agent 职责和验收标准。
- `HANDOVER.md`：历史开发和外部项目联调记录；其中部分状态可能早于当前代码，请以 README、测试和实际 CLI 为准。
- `examples/`：JD、评估答案、简历和 Obsidian 同步示例。
- `AI-Career-OS/`：建议的 Obsidian Vault 页面结构。
