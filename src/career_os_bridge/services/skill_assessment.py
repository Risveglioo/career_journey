from career_os_bridge.schemas.assessment import AssessmentAnswer
from career_os_bridge.schemas.profile import Evidence, SkillProfile


def _quiz_level(score: float) -> int:
    if score >= 90:
        return 5
    if score >= 75:
        return 4
    if score >= 60:
        return 3
    if score >= 40:
        return 2
    return 1


def assess_skill(answer: AssessmentAnswer) -> SkillProfile:
    evidence: list[Evidence] = []
    supported_levels: list[int] = []
    confidence = 0.5

    if answer.quiz_score is not None:
        supported_levels.append(_quiz_level(answer.quiz_score))
        evidence.append(
            Evidence(type="quiz", title="Skill assessment quiz", score=answer.quiz_score)
        )
        confidence = max(confidence, 0.7)

    if answer.project_title:
        project_level = 3 if answer.project_independent else 2
        supported_levels.append(project_level)
        evidence.append(
            Evidence(
                type="project", title=answer.project_title, uri=answer.project_uri
            )
        )
        confidence = max(confidence, 0.8 if answer.project_independent else 0.65)

    if answer.work_case_title:
        supported_levels.append(4)
        evidence.append(Evidence(type="work_case", title=answer.work_case_title))
        confidence = max(confidence, 0.85)

    if supported_levels:
        supported_level = max(supported_levels)
        current_level = min(max(answer.self_level, supported_level), supported_level)
    else:
        current_level = answer.self_level

    return SkillProfile(
        skill_id=answer.skill_id,
        current_level=current_level,
        target_level=answer.target_level,
        confidence=confidence,
        last_assessed_at=answer.assessed_at,
        evidence=evidence,
    )
