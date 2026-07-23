import json
from pathlib import Path

from pydantic import TypeAdapter

from career_os_bridge.services.jd_extraction import JDExtractionService, RawJobInput
from career_os_bridge.services.roadmap_versioning import save_versioned_roadmap


def extract_jobs_from_file(
    source_path: Path, output_path: Path, service: JDExtractionService
) -> int:
    raw_data = json.loads(source_path.read_text(encoding="utf-8"))
    jobs = TypeAdapter(list[RawJobInput]).validate_python(raw_data)
    extracted = [service.extract(job).model_dump(mode="json") for job in jobs]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(extracted, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return len(extracted)


def build_ai_roadmap_from_files(
    skill_map_path: Path,
    profile_path: Path,
    current_path: Path,
    history_directory: Path,
    weekly_hours: float,
    total_weeks: int,
    version: str,
    service,
):
    skill_map = json.loads(skill_map_path.read_text(encoding="utf-8"))
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    roadmap = service.build(
        skill_map=skill_map,
        learner_profile=profile,
        weekly_hours=weekly_hours,
        total_weeks=total_weeks,
        version=version,
    )
    old_version = "initial"
    if current_path.exists():
        old_version = json.loads(current_path.read_text(encoding="utf-8")).get(
            "version", "unknown"
        )
    content = roadmap.model_dump_json(indent=2)
    save_versioned_roadmap(current_path, history_directory, content, old_version)
    return roadmap


def build_ai_weekly_review_from_files(
    tasks_path: Path,
    logs_path: Path,
    output_path: Path,
    blocked_task_ids: list[str],
    service,
):
    tasks = json.loads(tasks_path.read_text(encoding="utf-8"))
    logs = json.loads(logs_path.read_text(encoding="utf-8"))
    review = service.review(tasks, logs, blocked_task_ids)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(review.model_dump_json(indent=2), encoding="utf-8")
    return review
