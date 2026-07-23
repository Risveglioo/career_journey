from career_os_bridge.adapters.llm import StructuredLLMClient
from career_os_bridge.schemas.ai_roadmap import GeneratedRoadmap


class AIRoadmapBuilder:
    def __init__(self, llm: StructuredLLMClient) -> None:
        self.llm = llm

    def build(
        self,
        skill_map: list[dict],
        learner_profile: list[dict],
        weekly_hours: float,
        total_weeks: int,
        version: str,
        assessment_answers: dict | None = None,
    ) -> GeneratedRoadmap:
        roadmap = self.llm.generate_structured(
            task=(
                "生成一份个性化中文学习路线。根据每项技能诊断中的 learning_mode 决定采用理论优先、"
                "项目驱动、混合或先验证，不要把整条路线强制设为同一种模式。"
                "每项任务必须说明 learning_reason、objective、learning_steps、deliverables、acceptance 和 remediation。"
                "acceptance 必须可观察、可提交、可判定，禁止使用‘理解’‘掌握’等无法直接验收的表述。"
                "理论必须服务于练习或项目成果；已达标技能只安排验证任务，不重复学习基础内容。"
                "所有任务预计工时总和不得超过 weekly_hours * total_weeks。"
            ),
            input_data={
                "skill_map": skill_map,
                "learner_profile": learner_profile,
                "weekly_hours": weekly_hours,
                "total_weeks": total_weeks,
                "version": version,
                "assessment_answers": assessment_answers or {},
            },
            output_schema=GeneratedRoadmap,
        )
        available_hours = weekly_hours * total_weeks
        if roadmap.total_estimated_hours() > available_hours:
            raise ValueError(
                f"roadmap requires {roadmap.total_estimated_hours():g} hours, "
                f"but only {available_hours:g} hours are available"
            )
        vague_terms = ("理解", "掌握", "熟悉", "了解")
        for stage in roadmap.stages:
            for task in stage.tasks:
                if not task.learning_steps or not task.deliverables:
                    raise ValueError(
                        f"roadmap task {task.id} must define learning steps and deliverables"
                    )
                if any(item.strip().startswith(vague_terms) for item in task.acceptance):
                    raise ValueError(
                        f"roadmap task {task.id} has non-observable acceptance criteria"
                    )
        return roadmap
