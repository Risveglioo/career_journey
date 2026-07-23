from career_os_bridge.adapters.llm import StructuredLLMClient
from career_os_bridge.schemas.assessment_analysis import AssessmentAnalysis


class AssessmentAnalyzer:
    def __init__(self, llm: StructuredLLMClient) -> None:
        self.llm = llm

    def analyze(
        self,
        skills: list[dict],
        questions: list[dict],
        answers: dict,
    ) -> AssessmentAnalysis:
        return self.llm.generate_structured(
            task=(
                "你是职业能力评估专家。根据目标技能、情境题和用户原始回答，生成中文能力诊断。"
                "结论必须基于回答中可观察到的证据；证据不足时降低 confidence 并填写 verification_needed。"
                "不要因为用户自信或措辞流畅而高估能力。current_level 使用 0-5 级。"
                "为每项技能选择学习方式：theory_first 适合核心概念缺失；project_driven 适合已有基础但缺实践；"
                "hybrid 适合知识不系统；verification_first 适合疑似已达标或证据不足。"
                "priority 从 1 开始，数字越小越优先，并综合岗位重要性、能力差距和前置依赖。"
            ),
            input_data={"skills": skills, "questions": questions, "answers": answers},
            output_schema=AssessmentAnalysis,
        )
