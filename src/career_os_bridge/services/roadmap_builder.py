from collections.abc import Sequence

from career_os_bridge.schemas.profile import SkillProfile
from career_os_bridge.schemas.roadmap import RankedSkillGap
from career_os_bridge.schemas.skill import TargetSkill


def rank_skill_gaps(
    skills: Sequence[TargetSkill], profiles: Sequence[SkillProfile]
) -> list[RankedSkillGap]:
    profiles_by_id = {profile.skill_id: profile for profile in profiles}
    skills_by_id = {skill.id: skill for skill in skills}
    candidates: dict[str, RankedSkillGap] = {}

    for skill in skills:
        profile = profiles_by_id.get(skill.id)
        current_level = profile.current_level if profile else 0
        target_level = profile.target_level if profile else skill.target_level
        gap = max(target_level - current_level, 0)
        if gap:
            candidates[skill.id] = RankedSkillGap(
                skill_id=skill.id,
                name=skill.name,
                gap=gap,
                job_coverage=skill.job_coverage,
            )

    ordered: list[RankedSkillGap] = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(skill_id: str) -> None:
        if skill_id in visited or skill_id not in candidates:
            return
        if skill_id in visiting:
            raise ValueError("skill prerequisites contain a cycle")
        visiting.add(skill_id)
        skill = skills_by_id[skill_id]
        for prerequisite in skill.prerequisites:
            visit(prerequisite)
        visiting.remove(skill_id)
        visited.add(skill_id)
        ordered.append(candidates[skill_id])

    ranked_ids = sorted(
        candidates,
        key=lambda item: (
            -candidates[item].job_coverage,
            -candidates[item].gap,
            candidates[item].name,
        ),
    )
    for skill_id in ranked_ids:
        visit(skill_id)
    return ordered

