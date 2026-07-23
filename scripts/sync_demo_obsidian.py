import json
import os
from pathlib import Path

from career_os_bridge.adapters.obsidian_rest import ObsidianRestAdapter
from career_os_bridge.config import Settings, load_dotenv


def main() -> None:
    for key in (
        "OBSIDIAN_API_KEY",
        "CAREER_OS_MONTHLY_BUDGET_CNY",
        "DEEPWIKI_BASE_URL",
    ):
        os.environ.pop(key, None)
    load_dotenv(Path(".env"))
    settings = Settings.from_environment()
    adapter = ObsidianRestAdapter(
        settings.obsidian_base_url,
        settings.require_obsidian(),
        settings.obsidian_vault_root,
    )

    root = Path("data/exports/demo")
    skills = json.loads((root / "target-skill-map.json").read_text(encoding="utf-8"))
    profiles = json.loads((root / "learner-profile.json").read_text(encoding="utf-8"))
    roadmap = json.loads((root / "current-roadmap.json").read_text(encoding="utf-8"))

    skill_names = {
        "API Testing": "接口测试",
        "LLM Evaluation": "大模型评测",
        "Python": "Python",
    }
    skill_rows = "\n".join(
        f"| {skill_names.get(item['name'], item['name'])} | {item['category']} | "
        f"{item['job_coverage']:.0%} | 高 |"
        for item in skills
    )
    skill_markdown = f"""## 目标岗位技能地图（演示）

> 基于 1 条示例 JD，仅用于验证系统流程，不代表正式市场结论。

| 技能 | 分类 | 岗位覆盖率 | 优先级 |
|---|---|---:|---|
{skill_rows}"""

    profile = profiles[0]
    evidence = "\n".join(
        f"- {item['title']}"
        + (f"（`{item['uri']}`）" if item.get("uri") else "")
        for item in profile["evidence"]
    )
    profile_markdown = f"""## 个人技能画像（演示）

> 基于 1 条示例评估，仅用于演示。

- 技能：Python
- 当前等级：{profile['current_level']}/5
- 目标等级：{profile['target_level']}/5
- 置信度：{profile['confidence']:.0%}
- 评估日期：{profile['last_assessed_at']}

### 证据

{evidence}"""

    parts = [
        f"## 8 周 AI 学习路线图（{roadmap['version']}）",
        "",
        "> 每周投入 8 小时。路线图由 DeepSeek 生成并通过 Pydantic 结构校验。",
    ]
    for stage in roadmap["stages"]:
        parts.extend(
            [
                "",
                f"### 第 {min(stage['weeks'])}-{max(stage['weeks'])} 周：{stage['title']}",
                "",
                f"重点技能：{'、'.join(stage['skills'])}",
            ]
        )
        for task in stage["tasks"]:
            parts.extend(
                [
                    "",
                    f"#### {task['title']}",
                    "- 状态：待开始",
                    f"- 预计投入：{task['estimated_hours']} 小时",
                    f"- 技能：{'、'.join(task['skills'])}",
                    f"- 理论支持：{'、'.join(task.get('theory') or ['无'])}",
                    "- 验收标准：",
                ]
            )
            parts.extend(f"  - {item}" for item in task["acceptance"])
            parts.append(f"- 证据笔记：`{task['evidence_note']}`")
    roadmap_markdown = "\n".join(parts)

    dashboard = """## 当前重点（演示数据）

> 当前样本包含 1 条 JD 和 1 项技能评估，仅用于验证完整工作流。

- [[Profile/Learner-Profile|个人技能画像]]：Python 当前等级 4/5
- [[Career/Skill-Maps/Target-Skill-Map|目标技能地图]]：接口测试、大模型评测、Python
- [[Roadmaps/Current-Roadmap|当前学习路线]]：8 周中文 AI 路线图已生成
- 每周投入：8 小时
- 路线版本：demo-ai-0.2.0
- [[Reviews/Weekly-Review-Index|每周复盘]]
- [[Projects/Repo-Learning-Index|仓库学习]]"""
    review = """## 每周复盘索引

AI Mentor 只会生成待确认的调整建议，不会直接修改已开始或已完成的任务。

当前尚无演示周复盘。完成第一周任务后再生成。"""
    repo = """## 仓库学习索引

DeepWiki 分析会记录模块路径、推荐阅读顺序、确定性 Mermaid 架构图和不确定项。

已完成公开演示仓库 `githubtraining/hellogitworld` 的真实联调。"""

    notes = {
        "Dashboard.md": dashboard,
        "Profile/Learner-Profile.md": profile_markdown,
        "Career/Skill-Maps/Target-Skill-Map.md": skill_markdown,
        "Roadmaps/Current-Roadmap.md": roadmap_markdown,
        "Reviews/Weekly-Review-Index.md": review,
        "Projects/Repo-Learning-Index.md": repo,
    }
    for path, content in notes.items():
        adapter.patch_auto_section(path, content)
    (root / "current-roadmap.md").write_text(roadmap_markdown, encoding="utf-8")
    print(f"中文页面同步完成：{len(notes)}")


if __name__ == "__main__":
    main()
