import json
from dataclasses import dataclass
from pathlib import Path

from pydantic import TypeAdapter

from career_os_bridge.schemas.job import JobSample
from career_os_bridge.schemas.skill import TargetSkill
from career_os_bridge.services.career_analysis import build_skill_map
from career_os_bridge.services.jd_import import deduplicate_jobs
from career_os_bridge.services.skill_normalization import SkillNormalizer


@dataclass(frozen=True)
class CareerWorkflowResult:
    sample_count: int
    json_path: Path
    markdown_path: Path


def _render_skill_map(skills: list[TargetSkill], sample_count: int) -> str:
    lines = [
        "# 目标岗位技能地图",
        "",
        f"样本数量：{sample_count}",
        "",
        "| 技能 | 分类 | 岗位覆盖率 | 优先级 |",
        "|---|---|---:|---|",
    ]
    lines.extend(
        f"| {skill.name} | {skill.category} | {skill.job_coverage:.0%} | {skill.priority} |"
        for skill in skills
    )
    return "\n".join(lines) + "\n"


def run_career_workflow(
    jobs_path: Path, aliases_path: Path, output_directory: Path
) -> CareerWorkflowResult:
    jobs_data = json.loads(jobs_path.read_text(encoding="utf-8"))
    jobs = TypeAdapter(list[JobSample]).validate_python(jobs_data)
    unique_jobs = deduplicate_jobs(jobs)
    aliases = json.loads(aliases_path.read_text(encoding="utf-8"))
    skills = build_skill_map(unique_jobs, SkillNormalizer(aliases))

    output_directory.mkdir(parents=True, exist_ok=True)
    json_path = output_directory / "target-skill-map.json"
    markdown_path = output_directory / "target-skill-map.md"
    json_path.write_text(
        json.dumps(
            [skill.model_dump(mode="json") for skill in skills],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    markdown_path.write_text(
        _render_skill_map(skills, len(unique_jobs)), encoding="utf-8"
    )
    return CareerWorkflowResult(len(unique_jobs), json_path, markdown_path)

