import json
import os
from pathlib import Path

from career_os_bridge.adapters.obsidian_rest import ObsidianRestAdapter
from career_os_bridge.config import Settings, load_dotenv


def main() -> None:
    for key in ("OBSIDIAN_API_KEY", "CAREER_OS_MONTHLY_BUDGET_CNY"):
        os.environ.pop(key, None)
    load_dotenv(Path(".env"))
    settings = Settings.from_environment()
    adapter = ObsidianRestAdapter(
        settings.obsidian_base_url,
        settings.require_obsidian(),
        settings.obsidian_vault_root,
    )
    root = Path("data/assessments/demo-ai-test-engineer/result")
    profiles = json.loads((root / "learner-profile.json").read_text(encoding="utf-8"))
    roadmap = json.loads((root / "pending-roadmap.json").read_text(encoding="utf-8"))
    names = {
        "skill-api-testing": "接口测试",
        "skill-llm-evaluation": "大模型评测",
        "skill-python": "Python",
    }

    profile_lines = [
        "## 评估后的个人技能画像",
        "",
        "> 当前只有一项测验证据，未填写项目或工作案例，因此置信度采用保守值。",
        "",
        "| 技能 | 当前等级 | 目标等级 | 置信度 | 证据数 |",
        "|---|---:|---:|---:|---:|",
    ]
    for item in profiles:
        profile_lines.append(
            f"| {names.get(item['skill_id'], item['skill_id'])} | "
            f"{item['current_level']}/5 | {item['target_level']}/5 | "
            f"{item['confidence']:.0%} | {len(item['evidence'])} |"
        )

    roadmap_lines = [
        f"## 个性化学习路线（待确认，版本 {roadmap['version']}）",
        "",
        "> 该路线尚未成为当前正式路线。确认后才会保存历史快照并启用。",
    ]
    for stage in roadmap["stages"]:
        roadmap_lines.extend(
            [
                "",
                f"### 第 {min(stage['weeks'])}-{max(stage['weeks'])} 周：{stage['title']}",
                "",
                f"重点技能：{'、'.join(stage['skills'])}",
            ]
        )
        for task in stage["tasks"]:
            roadmap_lines.extend(
                [
                    "",
                    f"#### {task['title']}",
                    f"- 预计投入：{task['estimated_hours']} 小时",
                    f"- 技能：{'、'.join(task['skills'])}",
                    f"- 理论支持：{'、'.join(task.get('theory') or ['无'])}",
                    "- 验收标准：",
                ]
            )
            roadmap_lines.extend(f"  - {value}" for value in task["acceptance"])
            roadmap_lines.append(f"- 证据笔记：`{task['evidence_note']}`")

    page = "\n".join(profile_lines + [""] + roadmap_lines)
    adapter.patch_auto_section("Roadmaps/待确认-个性化路线.md", page)
    dashboard = """## 当前重点

### 职业评估 Agent 状态

- 问卷状态：已提交
- 个人画像：已生成
- 个性化路线：已生成，等待用户确认
- 待确认页面：[[Roadmaps/待确认-个性化路线|查看画像和路线详情]]
- 安全约束：确认前不会覆盖当前正式路线

### 下一步

查看待确认路线。如果内容合适，请回复“确认路线”；如果需要修改，请直接说明希望调整的内容。"""
    adapter.patch_auto_section("Dashboard.md", dashboard)
    print("待确认评估结果已同步")


if __name__ == "__main__":
    main()
