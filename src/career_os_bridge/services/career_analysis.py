import re
from collections import defaultdict
from collections.abc import Sequence

from career_os_bridge.schemas.job import JobSample
from career_os_bridge.schemas.skill import TargetSkill
from career_os_bridge.services.skill_normalization import SkillNormalizer


def _skill_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")
    if slug:
        return f"skill-{slug}"
    return f"skill-{name.casefold().replace(' ', '-')}"


def _priority(coverage: float) -> str:
    if coverage >= 0.6:
        return "high"
    if coverage >= 0.3:
        return "medium"
    return "low"


def build_skill_map(
    jobs: Sequence[JobSample], normalizer: SkillNormalizer
) -> list[TargetSkill]:
    if not jobs:
        return []

    sources: dict[str, set[str]] = defaultdict(set)
    categories: dict[str, str] = {}
    for job in jobs:
        for mention in job.skills:
            name = normalizer.normalize(mention.name)
            sources[name].add(job.id)
            categories.setdefault(name, mention.category)

    result = []
    for name, evidence_sources in sources.items():
        coverage = len(evidence_sources) / len(jobs)
        result.append(
            TargetSkill(
                id=_skill_id(name),
                name=name,
                aliases=normalizer.aliases_for(name),
                category=categories[name],
                priority=_priority(coverage),
                job_coverage=coverage,
                evidence_sources=sorted(evidence_sources),
            )
        )
    return sorted(result, key=lambda skill: (-skill.job_coverage, skill.name))

