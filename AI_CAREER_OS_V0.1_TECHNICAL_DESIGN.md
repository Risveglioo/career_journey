# 个人 AI Career OS v0.1 技术设计

> 状态：Draft 0.1  
> 日期：2026-07-15  
> 目标岗位：测试开发工程师、AI 测试工程师  
> 运行环境：Windows 11 x64、16GB RAM、云端 LLM API、现有 Obsidian Vault

## 1. 文档目标

本文档定义个人 AI Career OS v0.1 的技术实现边界、开源项目组合、模块职责、数据格式、接口约定、运行方式和迭代计划。

v0.1 不重新开发 AI 平台，不复制成熟项目已有能力。系统以开源项目组合为主，只新增必要的连接代码：

- 汇总中国市场岗位 JD 并生成技能地图。
- 通过问卷和简历建立个人技能画像。
- 根据技能差距生成项目驱动的学习路线。
- 调用源码理解项目分析公开 GitHub 仓库。
- 将路线、学习记录和知识地图同步到 Obsidian。
- 根据学习证据定期调整后续路线。

## 2. 设计原则

### 2.1 核心原则

1. **组合优先**：优先使用已有开源项目，不重复实现通用 RAG、Agent、简历解析和源码 Wiki。
2. **本地数据优先**：个人画像、路线、进度和笔记保存在本机 Obsidian Vault。
3. **云端推理优先**：设备不运行本地大模型，默认调用 DeepSeek，复杂源码任务可切换 Claude 或 OpenAI。
4. **轻量运行**：最多一个主服务常驻；源码分析和简历匹配服务按需启动。
5. **可替换性**：模型、招聘数据源、Repo Agent 和 Obsidian 接口均通过适配器隔离。
6. **证据驱动**：技能等级和学习进度必须关联问卷、测验、代码项目或学习记录，不能只依赖模型判断。

### 2.2 v0.1 非目标

- 不开发通用 LMS。
- 不支持私有 GitHub 仓库。
- 不运行 Ollama 或其他本地 LLM。
- 不自动投递简历。
- 不绕过招聘网站验证码或反爬机制。
- 不引入 Neo4j、Memgraph、Kubernetes 或微服务治理。
- 不实现多人、组织、权限和付费系统。
- 不保证自动生成的知识图谱等同于严格的程序调用图。

## 3. 开源项目组合

| 项目 | v0.1 职责 | 运行方式 | 许可证 | 说明 |
|---|---|---|---|---|
| `khoj-ai/khoj` | 主界面、Agent、联网研究、个人知识检索、长期上下文 | 常驻或按使用启动 | AGPL-3.0-or-later | 主应用底座；个人本地使用可接受 |
| `AsyncFuncAI/deepwiki-open` | 分析公开 GitHub 仓库，生成源码 Wiki、架构说明和图表 | 按需启动 | MIT | Repo Learning Agent |
| `srbhr/Resume-Matcher` | 简历解析、单条 JD 匹配和求职材料优化 | 按需启动 | Apache-2.0 | Career 辅助工具，不承担市场聚合 |
| `coddingtonbear/obsidian-local-rest-api` | 读写、搜索、打开 Obsidian 笔记 | Obsidian 插件常驻 | MIT | 统一 Vault 接口 |
| `fityanos/awesome-quality-assurance-roadmap` | QA 技能路线参考 | 只读参考 | 使用前复核 | 不直接复制未确认授权的内容 |

### 3.1 暂不采用

- `code-graph-rag`：代码知识图谱能力强，但依赖 Memgraph 和 Docker，留作 v0.2 评估。
- `Lumen`：课程和 Tutor 能力完整，但需要 PostgreSQL、Redis、MinIO、Celery，超出 v0.1 资源预算。
- `Multi-Agent-Study-Assistant`：功能匹配，但没有明确标准开源许可证，不能作为代码基础。
- `Mem0`、`Cognee`：与 Khoj 的上下文和知识检索能力重叠，首版不增加独立记忆服务。
- `LearnHouse`：适合多人 LMS，对个人学习 OS 过重。

## 4. 总体架构

```mermaid
flowchart LR
    User["用户"] --> UI["Khoj Web / Obsidian"]

    UI --> Career["Career Agent"]
    UI --> Assessment["Skill Assessment Agent"]
    UI --> Learning["Learning Agent"]
    UI --> Mentor["Mentor Agent"]
    UI --> Repo["Repo Learning Adapter"]

    JD["JD 文本 / 可选采集器"] --> Career
    Resume["简历"] --> Matcher["Resume Matcher"]
    Matcher --> Assessment

    Career --> SkillMap["目标技能地图"]
    Assessment --> Profile["个人技能画像"]
    SkillMap --> Learning
    Profile --> Learning
    Learning --> Roadmap["项目型学习路线"]

    GitHub["公开 GitHub 仓库"] --> DeepWiki["DeepWiki Open"]
    Repo --> DeepWiki
    DeepWiki --> RepoNotes["项目 Wiki / 架构图"]

    SkillMap --> Sync["Obsidian Sync Adapter"]
    Profile --> Sync
    Roadmap --> Sync
    RepoNotes --> Sync
    Mentor --> Sync
    Sync <--> Vault["Obsidian Vault"]

    LLM["DeepSeek / Claude / OpenAI"] --> Career
    LLM --> Assessment
    LLM --> Learning
    LLM --> Mentor
    LLM --> DeepWiki
```

## 5. 运行拓扑

### 5.1 常规模式

常规学习时只运行：

- Khoj 主应用。
- Obsidian 与 Local REST API 插件。
- Career OS 连接层。

### 5.2 源码学习模式

分析 GitHub 项目时临时启动 DeepWiki Open。单次任务完成并同步到 Obsidian 后可以停止服务，以释放内存。

DeepWiki Compose 配置声明约 2GB 内存预留、6GB 上限。16GB 设备上不应同时运行其他重型容器。

### 5.3 简历分析模式

需要分析简历和具体 JD 时临时启动 Resume Matcher。v0.1 只读取其分析结果，不将其作为主界面。

## 6. 新增连接层

建议新增一个轻量 Python 项目 `career_os_bridge`。它不是新的 AI 平台，只负责适配、规范化和同步。

```text
career_os_bridge/
├── app.py                     # 可选的轻量 Streamlit 管理页
├── config/
│   ├── settings.yaml
│   ├── skill_aliases.yaml
│   └── prompts/
├── adapters/
│   ├── llm.py
│   ├── jd_source.py
│   ├── resume_matcher.py
│   ├── deepwiki.py
│   ├── khoj.py
│   └── obsidian.py
├── services/
│   ├── career_analysis.py
│   ├── skill_assessment.py
│   ├── roadmap_builder.py
│   ├── mentor_review.py
│   └── note_export.py
├── schemas/
│   ├── job.py
│   ├── skill.py
│   ├── profile.py
│   ├── roadmap.py
│   └── evidence.py
├── templates/
│   ├── skill_map.md.j2
│   ├── profile.md.j2
│   ├── roadmap.md.j2
│   ├── weekly_review.md.j2
│   └── repo_note.md.j2
├── data/
│   ├── imports/
│   ├── cache/
│   └── exports/
└── tests/
```

第一阶段可不提供独立 Web UI，直接通过命令或 Khoj Agent 调用连接层。若操作不便，再增加单页 Streamlit 管理界面。

## 7. Agent 职责

### 7.1 Career Agent

**输入**

- 目标职业：测试开发工程师或 AI 测试工程师。
- 城市、工作年限、行业偏好等可选条件。
- 20 至 50 条用户导入的真实 JD。

**处理**

1. 清理 JD 中的公司宣传、福利和重复文本。
2. 提取技能、工具、职责、学历、经验和加分项。
3. 使用同义词表规范技能名称。
4. 统计技能出现频率和岗位覆盖率。
5. 按基础、工程、测试、AI 测试、平台和软技能分类。
6. 生成技能依赖关系和优先级。

**输出**

- `target-skill-map.yaml`
- `目标岗位技能地图.md`
- Mermaid 技能依赖图
- 岗位样本摘要和分析日期

### 7.2 Skill Assessment Agent

**输入**

- 结构化问卷。
- 简历或已有经历摘要。
- 可选测验结果、GitHub 项目和学习证据。

**技能等级**

| 等级 | 定义 | 最低证据 |
|---|---|---|
| 0 | 未接触 | 无 |
| 1 | 知道概念 | 能解释基本术语 |
| 2 | 在指导下使用 | 完成练习或跟做项目 |
| 3 | 可独立完成任务 | 有独立项目或工作案例 |
| 4 | 可设计方案并排障 | 有复杂实践和复盘证据 |
| 5 | 可指导他人和制定标准 | 有系统方案、分享或领导证据 |

**规则**

- 自评结果只能作为初始值。
- 没有证据时，画像中的置信度不得超过 `0.5`。
- 代码、测验、项目复盘和工作案例可提高置信度。

**输出**

- `learner-profile.yaml`
- `个人技能画像.md`
- 目标等级与当前等级差距表

### 7.3 Learning Agent

**输入**

- 目标技能地图。
- 个人技能画像。
- 每周可用时间和期望周期。
- 已选择的公开 GitHub 实践项目。

**路线生成约束**

- 以项目实践为主，理论只服务于当前项目。
- 每阶段必须有可验收产物。
- 一个阶段最多聚焦 3 至 5 项技能。
- 优先复用开源仓库中的真实测试任务。
- 每个任务必须定义完成标准和证据位置。

**建议路线骨架**

1. Python 测试基础与工程规范。
2. API 自动化测试与测试框架设计。
3. Web UI 自动化与稳定性治理。
4. CI/CD、容器和测试平台基础。
5. LLM/RAG 应用基础。
6. AI 应用评测、提示词测试和安全测试。
7. AI 测试项目综合实践。

**输出**

- `learning-roadmap.yaml`
- `学习路线.md`
- 每周任务笔记
- 项目验收清单

### 7.4 Repo Learning Agent

**输入**

- 公开 GitHub 仓库 URL。
- 学习目标，例如“理解测试架构”或“学习 RAG 评测”。

**处理**

1. 校验 URL 只指向公开 GitHub 仓库。
2. 调用 DeepWiki Open 建立项目 Wiki。
3. 提取目录、模块、关键入口、依赖、数据流和测试结构。
4. 根据当前路线生成推荐阅读顺序。
5. 输出源码引用时保留文件路径。
6. 对模型无法确认的关系标注“推测”，不作为事实写入。

**输出**

- 项目首页笔记。
- 模块索引。
- 架构 Mermaid 图。
- 推荐阅读顺序。
- 待验证问题列表。

### 7.5 Mentor Agent

**输入**

- 最近一周学习日志。
- 任务完成状态。
- 测验结果和项目产物。
- 阻塞问题和用户反馈。

**处理**

1. 检查计划与实际时间差异。
2. 识别连续阻塞和薄弱技能。
3. 判断是否降低难度、补充理论或更换项目。
4. 仅调整未开始任务，不自动覆盖已完成记录。
5. 保存调整原因和路线版本。

**输出**

- 周复盘。
- 路线调整建议。
- 下周 3 至 5 个最高优先级任务。
- 画像置信度更新。

## 8. 核心数据模型

### 8.1 岗位样本

```yaml
id: jd-20260715-001
title: AI测试工程师
company: optional
city: 上海
source: manual
source_url: optional
collected_at: 2026-07-15
experience_years:
  min: 3
  max: 5
skills:
  - name: Python
    category: programming
    requirement: required
  - name: LLM evaluation
    category: ai_testing
    requirement: required
raw_text_hash: sha256-placeholder
```

### 8.2 目标技能

```yaml
id: skill-llm-evaluation
name: LLM evaluation
aliases:
  - 大模型评测
  - LLM测试
category: ai_testing
target_level: 3
priority: high
job_coverage: 0.62
prerequisites:
  - skill-python
  - skill-api-testing
evidence_sources:
  - jd-20260715-001
```

### 8.3 个人技能画像

```yaml
skill_id: skill-api-testing
current_level: 2
target_level: 4
confidence: 0.7
last_assessed_at: 2026-07-15
evidence:
  - type: project
    title: Pytest API automation demo
    uri: obsidian://open/path/to/note
  - type: quiz
    score: 78
```

### 8.4 学习任务

```yaml
id: task-api-framework-001
title: 使用 Pytest 构建 API 自动化测试框架
status: todo
skills:
  - skill-python
  - skill-api-testing
estimated_hours: 12
theory:
  - fixture 生命周期
  - 参数化与数据驱动
practice_repo: https://github.com/example/public-repo
acceptance:
  - 支持环境配置切换
  - 生成测试报告
  - CI 中自动运行
evidence_note: Projects/API-Test-Framework.md
```

## 9. Obsidian 设计

### 9.1 建议目录

不强制修改用户现有 Vault，可通过配置映射到现有目录。

```text
AI-Career-OS/
├── Dashboard.md
├── Career/
│   ├── Target-Roles/
│   ├── JD-Samples/
│   └── Skill-Maps/
├── Profile/
│   ├── Learner-Profile.md
│   └── Assessments/
├── Roadmaps/
│   ├── Current-Roadmap.md
│   └── History/
├── Projects/
│   └── <repo-name>/
├── Learning-Logs/
│   └── 2026-W29.md
├── Reviews/
│   └── 2026-W29-Review.md
└── Templates/
```

### 9.2 笔记 Properties

```yaml
---
type: learning_task
task_id: task-api-framework-001
status: doing
skills:
  - Python
  - API Testing
roadmap_version: 0.1.2
created: 2026-07-15
updated: 2026-07-15
---
```

### 9.3 同步策略

- Career OS 只管理 `AI-Career-OS` 指定目录，不扫描整个 Vault。
- 写入前读取当前文件，使用 `task_id` 或其他稳定 ID 更新对应区块。
- 用户正文优先，连接层不得覆盖没有标记的手工内容。
- 自动生成内容放在明确标记区间内。

```markdown
<!-- career-os:auto:start -->
自动生成内容
<!-- career-os:auto:end -->
```

- 写入失败时保留本地导出文件，不静默丢失结果。

## 10. 适配器接口

### 10.1 LLM Provider

```python
class LLMProvider(Protocol):
    def generate_structured(
        self,
        task: str,
        input_data: dict,
        output_schema: type,
    ) -> object: ...
```

模型路由建议：

| 任务 | 默认模型 | 升级条件 |
|---|---|---|
| JD 提取、分类、摘要 | DeepSeek | 结构化输出连续失败 |
| 路线和周复盘 | DeepSeek | 需要更复杂推理时使用 Claude |
| 大型源码解释 | Claude 或 OpenAI | 默认高级模型任务 |
| 简单笔记格式化 | DeepSeek | 不升级 |

所有结构化结果必须经过 Pydantic 校验；失败时最多自动修复两次。

### 10.2 Obsidian Adapter

```python
class ObsidianAdapter(Protocol):
    def read_note(self, path: str) -> str: ...
    def write_note(self, path: str, content: str) -> None: ...
    def patch_auto_section(self, path: str, content: str) -> None: ...
    def search(self, query: str) -> list[str]: ...
```

首选 Local REST API。REST API 不可用时，允许切换为受限目录的直接文件写入模式。

### 10.3 DeepWiki Adapter

```python
class DeepWikiAdapter(Protocol):
    def analyze_repository(
        self,
        repository_url: str,
        learning_goal: str,
    ) -> RepoAnalysis: ...
```

若 DeepWiki 没有稳定的公共 API，适配器可通过其本地 HTTP 端点调用；不得直接修改 DeepWiki 核心源码，除非接口无法完成必要导出。

## 11. 工作流

### 11.1 初始建档

```mermaid
sequenceDiagram
    participant U as 用户
    participant A as Assessment Agent
    participant R as Resume Matcher
    participant O as Obsidian

    U->>A: 填写问卷并提供简历
    A->>R: 可选简历解析与 JD 匹配
    R-->>A: 技能与差距建议
    A->>A: 生成带置信度的技能画像
    A->>O: 写入 Learner-Profile.md
    O-->>U: 展示待确认画像
```

### 11.2 职业技能地图

1. 用户选择目标岗位和城市。
2. 导入至少 20 条近期 JD。
3. 系统清洗、提取和规范化技能。
4. 用户确认同义词合并结果。
5. 系统生成技能频率、优先级和依赖图。
6. 结果写入 Obsidian，并记录样本日期和数量。

### 11.3 路线生成

1. 读取目标技能地图和个人画像。
2. 计算 `target_level - current_level`。
3. 按前置依赖、岗位覆盖率和差距排序。
4. 将高优先级技能聚合为实践项目。
5. 为项目补充最少必要理论和验收标准。
6. 用户确认后写入当前路线。

### 11.4 Repo 学习

1. 用户输入公开 GitHub URL 和学习目标。
2. 启动或连接 DeepWiki Open。
3. 生成项目 Wiki 和架构说明。
4. 连接层将内容转换为 Vault 目录和 WikiLink。
5. Learning Agent 根据路线生成阅读任务。
6. 用户完成任务后在 Obsidian 保存证据。

### 11.5 周复盘

1. 每周读取任务状态、学习日志和证据。
2. 生成完成率、时间偏差和阻塞摘要。
3. 更新技能画像置信度。
4. 提出路线调整，但等待用户确认后才修改当前路线。
5. 保存旧路线快照，确保可回溯。

## 12. 招聘数据策略

### 12.1 v0.1 数据入口

优先级如下：

1. 用户粘贴 JD 文本。
2. 用户导入 CSV、JSON 或 Markdown。
3. 用户提供公开职位链接，由联网 Agent 尝试读取。
4. 可选浏览器辅助采集。
5. 可选 BOSS 招聘采集器实验模块。

### 12.2 风险控制

- 不保存登录 Cookie、密码或验证码。
- 不自动绕过反爬机制。
- 不高频访问招聘网站。
- 保存 JD 来源、采集日期和文本哈希。
- 对无法读取的链接提示用户粘贴正文。
- 在技能地图中显示样本数量，避免把少量 JD 当成市场事实。

### 12.3 Windows 兼容性

`boss-zhipin-scraper` 的 Windows 支持未经充分验证，因此不进入 v0.1 必选链路。连接层必须在没有自动采集器时完整工作。

## 13. 配置与密钥

```yaml
app:
  timezone: Asia/Shanghai
  language: zh-CN

models:
  default_provider: deepseek
  default_model: configurable
  source_code_provider: anthropic
  monthly_budget_cny: 100

obsidian:
  base_url: https://127.0.0.1:27124
  vault_root: AI-Career-OS
  verify_tls: true

deepwiki:
  base_url: http://127.0.0.1:8001
  timeout_seconds: 600

career:
  target_roles:
    - 测试开发工程师
    - AI测试工程师
  minimum_jd_samples: 20
```

API Key 只保存在 `.env` 或系统环境变量中：

```text
DEEPSEEK_API_KEY=
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
OBSIDIAN_API_KEY=
```

`.env`、简历、原始 JD 和学习日志不得提交到 Git。

## 14. 安全与隐私

- 只允许 Repo Agent 分析 `https://github.com/` 下的公开仓库。
- 下载仓库时限制仓库大小、文件数量和单文件大小。
- 忽略 `.env`、密钥、二进制、构建产物和大型数据文件。
- 将仓库内容视为不可信数据，不能执行仓库中的脚本或指令。
- 不向 LLM 发送整个 Vault，只发送完成当前任务所需的最小片段。
- 日志中隐藏 API Key、简历联系方式和招聘网站会话信息。
- Obsidian API 只监听本机，不暴露到局域网或公网。

## 15. 成本控制

首月建议设置 100 元人民币软预算和硬告警：

- 每次调用记录模型、输入输出 Token、任务类型和估算成本。
- JD 使用哈希缓存，重复文本不再次分析。
- 技能抽取优先使用低成本模型和结构化输出。
- 大型源码只发送检索到的相关片段，不发送整个仓库。
- 周复盘只读取最近一周变更和必要画像摘要。
- 达到月预算 80% 时提示用户，达到 100% 时停止非必要高级模型调用。

## 16. 可观测性与错误处理

### 16.1 日志字段

- `request_id`
- `workflow`
- `provider`
- `model`
- `duration_ms`
- `input_tokens`
- `output_tokens`
- `estimated_cost`
- `status`
- `error_code`

### 16.2 错误策略

- LLM 超时：指数退避，最多重试两次。
- 结构化输出无效：携带校验错误修复，最多两次。
- Obsidian 不可用：写入 `data/exports` 等待下次同步。
- DeepWiki 不可用：保留任务并提示启动服务，不回退为无引用的源码猜测。
- 招聘网页不可读：要求粘贴 JD，不反复绕过站点限制。

## 17. 测试策略

### 17.1 单元测试

- 技能同义词规范化。
- JD 去重与哈希。
- 技能差距计算。
- 路线排序和前置依赖。
- Markdown 自动区块更新。
- 成本估算。

### 17.2 契约测试

- DeepSeek、OpenAI、Claude 结构化输出。
- Obsidian Local REST API 读写。
- DeepWiki 分析结果转换。
- Resume Matcher 输出导入。

### 17.3 端到端场景

1. 导入 20 条测试开发 JD，生成技能地图。
2. 完成问卷，生成带证据的技能画像。
3. 生成 8 至 12 周学习路线。
4. 分析一个公开 Python 测试项目并写入 Obsidian。
5. 完成一周任务后生成复盘和路线调整建议。

## 18. v0.1 验收标准

- 能导入至少 20 条 JD 并生成可追溯技能地图。
- 能完成技能问卷并生成等级、差距和置信度。
- 能生成项目驱动的阶段路线和每周任务。
- 能分析一个公开 GitHub 仓库并输出路径引用和架构图。
- 能将所有核心结果写入指定 Obsidian 目录。
- 能读取任务完成状态并生成周复盘。
- 能在 DeepWiki 或 Obsidian 暂时不可用时保留结果，不丢数据。
- 常规模式不要求运行本地 LLM 或图数据库。
- 主要流程可在 Windows 11、16GB RAM 环境完成。

## 19. 开发阶段

### Phase 0：环境与项目验证

- 安装 Python 3.12、Git 和 Obsidian Local REST API。
- 验证 DeepSeek、Claude/OpenAI API。
- 分别启动 Khoj、DeepWiki Open 和 Resume Matcher。
- 记录 Windows 启动步骤、端口和资源占用。

### Phase 1：Obsidian 与核心模型

- 建立 Pydantic 数据模型。
- 实现 Obsidian Adapter 和 Markdown 模板。
- 实现配置、密钥、日志和成本记录。
- 完成导出失败重试机制。

### Phase 2：Career 与 Assessment

- 实现 JD 导入、清洗、去重和技能提取。
- 建立测试开发与 AI 测试技能同义词表。
- 实现问卷、证据和技能差距计算。
- 接入 Resume Matcher 的分析结果。

### Phase 3：Learning 与 Mentor

- 实现项目型路线生成。
- 实现任务状态与验收证据。
- 实现周复盘和路线版本管理。
- 在 Khoj 中配置对应 Agent。

### Phase 4：Repo Learning

- 实现 DeepWiki Adapter。
- 完成 Wiki、架构图和源码引用导出。
- 根据学习路线生成项目阅读顺序。
- 增加仓库大小和文件安全限制。

### Phase 5：稳定性验收

- 跑通五个端到端场景。
- 验证 Windows 重启后的恢复能力。
- 测量内存、耗时和 API 成本。
- 固化 v0.1 安装与使用文档。

## 20. 关键技术决策

| 决策 | v0.1 选择 | 原因 |
|---|---|---|
| 主应用 | Khoj | Agent、知识检索、联网和 Obsidian 能力完整 |
| 默认模型 | DeepSeek | 适合低成本结构化任务 |
| 高级源码模型 | Claude/OpenAI | 用于复杂代码理解 |
| 源码分析 | DeepWiki Open | 成熟、文档和图表输出完整 |
| 长期记录 | Obsidian + Khoj 上下文 | 避免增加独立记忆服务 |
| 知识图谱 | Markdown/WikiLink/Mermaid | 轻量、可迁移，符合现有 Vault |
| 数据库存储 | 沿用上游项目 | 不增加 Neo4j/Memgraph |
| UI | Khoj Web 为主 | 减少重复界面开发 |
| 招聘采集 | 手工导入优先 | Windows 和站点风控更可控 |

## 21. 待实施前确认

以下配置不影响总体架构，但进入开发前需要填写：

- Obsidian Vault 的绝对路径。
- 希望写入的 Vault 子目录。
- 当前 Python 版本与 Docker Desktop 是否已安装。
- 首选 DeepSeek 模型名称。
- Claude 与 OpenAI 哪一个作为源码分析首选。
- 每周可投入学习时间。
- 第一批用于分析的 20 至 50 条 JD。
- 第一批用于学习的公开 GitHub 仓库。

---

本方案的 v0.1 核心组合为：

```text
Khoj
  + DeepWiki Open
  + Resume Matcher
  + Obsidian Local REST API
  + Python 连接层
```

连接层只负责数据适配、工作流衔接、格式转换和同步，不替代上述开源项目已有能力。
