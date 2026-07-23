import json
from pathlib import Path

from pydantic import TypeAdapter

from career_os_bridge.schemas.profile import SkillProfile
from career_os_bridge.schemas.roadmap import LearningTask
from career_os_bridge.schemas.skill import TargetSkill
from career_os_bridge.services.mentor_review import build_weekly_review
from career_os_bridge.services.roadmap_builder import rank_skill_gaps


def _read_models(path: Path, model_type: type) -> list:
    data = json.loads(path.read_text(encoding="utf-8"))
    return TypeAdapter(list[model_type]).validate_python(data)


def _write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def build_roadmap_from_files(
    skills_path: Path, profiles_path: Path, output_path: Path
) -> list[dict]:
    skills = _read_models(skills_path, TargetSkill)
    profiles = _read_models(profiles_path, SkillProfile)
    result = [item.model_dump(mode="json") for item in rank_skill_gaps(skills, profiles)]
    _write_json(output_path, result)
    return result


def build_weekly_review_from_file(
    tasks_path: Path, blocked_task_ids: list[str], output_path: Path
) -> dict:
    tasks = _read_models(tasks_path, LearningTask)
    result = build_weekly_review(tasks, blocked_task_ids).model_dump(mode="json")
    _write_json(output_path, result)
    return result

