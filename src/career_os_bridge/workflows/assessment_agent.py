import json
from datetime import date
from pathlib import Path

from career_os_bridge.services.assessment_agent import build_questionnaire
from career_os_bridge.schemas.assessment import AssessmentAnswer
from career_os_bridge.services.skill_assessment import assess_skill
from career_os_bridge.services.roadmap_versioning import save_versioned_roadmap
from pydantic import TypeAdapter


def _render_questionnaire(questionnaire) -> str:
    lines = [
        f"# 职业能力问卷：{questionnaire.source_label}",
        "",
        "> 填写 `answers.json` 后运行提交命令。请提供真实证据；不确定时可以留空。",
    ]
    for section in questionnaire.sections:
        lines.extend(["", f"## {section.skill_name}（目标等级 {section.target_level}/5）"])
        for question in section.questions:
            required = "必填" if question.required else "选填"
            lines.append(f"- [{required}] {question.prompt}")
            if question.help_text:
                lines.append(f"  - 提示：{question.help_text}")
    return "\n".join(lines) + "\n"


def start_assessment(
    source_path: Path,
    source_type: str,
    source_label: str,
    output_directory: Path,
):
    skills = json.loads(source_path.read_text(encoding="utf-8"))
    questionnaire = build_questionnaire(skills, source_type, source_label)
    output_directory.mkdir(parents=True, exist_ok=True)
    (output_directory / "questionnaire.json").write_text(
        questionnaire.model_dump_json(indent=2), encoding="utf-8"
    )
    (output_directory / "questionnaire.md").write_text(
        _render_questionnaire(questionnaire), encoding="utf-8"
    )
    answers = [
        {
            "skill_id": section.skill_id,
            "self_level": None,
            "target_level": section.target_level,
            "quiz_score": None,
            "project_title": None,
            "project_uri": None,
            "project_independent": False,
            "work_case_title": None,
            "assessed_at": date.today().isoformat(),
        }
        for section in questionnaire.sections
    ]
    (output_directory / "answers.json").write_text(
        json.dumps(answers, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return questionnaire


def submit_assessment(
    answers_path: Path,
    skills_path: Path,
    output_directory: Path,
    weekly_hours: float,
    total_weeks: int,
    version: str,
    roadmap_service,
) -> dict:
    raw_answers = json.loads(answers_path.read_text(encoding="utf-8"))
    missing = [item.get("skill_id", "unknown") for item in raw_answers if item.get("self_level") is None]
    if missing:
        raise ValueError(f"以下技能尚未填写必填自评：{', '.join(missing)}")
    answers = TypeAdapter(list[AssessmentAnswer]).validate_python(raw_answers)
    profiles = [assess_skill(item) for item in answers]
    skills = json.loads(skills_path.read_text(encoding="utf-8"))
    roadmap = roadmap_service.build(
        skill_map=skills,
        learner_profile=[item.model_dump(mode="json") for item in profiles],
        weekly_hours=weekly_hours,
        total_weeks=total_weeks,
        version=version,
    )
    output_directory.mkdir(parents=True, exist_ok=True)
    (output_directory / "learner-profile.json").write_text(
        json.dumps([item.model_dump(mode="json") for item in profiles], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output_directory / "pending-roadmap.json").write_text(
        roadmap.model_dump_json(indent=2), encoding="utf-8"
    )
    state = {
        "status": "roadmap_pending_confirmation",
        "profile_path": "learner-profile.json",
        "roadmap_path": "pending-roadmap.json",
        "message": "画像和路线图已生成，请确认后再同步为当前路线。",
    }
    (output_directory / "state.json").write_text(
        json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return state


def confirm_assessment(
    assessment_directory: Path,
    current_roadmap_path: Path,
    history_directory: Path,
) -> dict:
    state_path = assessment_directory / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("status") != "roadmap_pending_confirmation":
        raise ValueError("当前评估没有等待确认的路线图")
    pending_path = assessment_directory / "pending-roadmap.json"
    old_version = "initial"
    if current_roadmap_path.exists():
        old_version = json.loads(
            current_roadmap_path.read_text(encoding="utf-8")
        ).get("version", "unknown")
    save_versioned_roadmap(
        current_roadmap_path,
        history_directory,
        pending_path.read_text(encoding="utf-8"),
        old_version,
    )
    state["status"] = "confirmed"
    state["message"] = "路线图已确认并提升为当前路线。"
    state_path.write_text(
        json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return state
