from career_os_bridge.schemas.questionnaire import (
    CareerQuestionnaire,
    QuestionnaireQuestion,
    SkillQuestionSection,
)
from career_os_bridge.schemas.skill import TargetSkill


def build_questionnaire(
    skills: list[dict], source_type: str, source_label: str
) -> CareerQuestionnaire:
    targets = [TargetSkill.model_validate(item) for item in skills]
    sections = []
    for skill in targets:
        sections.append(
            SkillQuestionSection(
                skill_id=skill.id,
                skill_name=skill.name,
                target_level=skill.target_level,
                questions=[
                    QuestionnaireQuestion(
                        id="self_level",
                        prompt=f"请评价你目前的 {skill.name} 能力更接近哪一档？",
                        answer_type="choice",
                        options=[
                            {"value": str(i), "label": label}
                            for i, label in enumerate([
                                "0 - 尚未接触", "1 - 了解基本概念", "2 - 可在指导下完成",
                                "3 - 可独立完成常见任务", "4 - 可处理复杂场景",
                                "5 - 可设计方案并指导他人",
                            ])
                        ],
                        help_text="请选择最符合当前真实状态的描述。",
                    ),
                    QuestionnaireQuestion(
                        id="quiz_band",
                        prompt=f"你对 {skill.name} 的知识测试或练习结果更接近哪一档？",
                        answer_type="choice",
                        options=[
                            {"value": "none", "label": "没有做过测试或练习"},
                            {"value": "low", "label": "低于 60 分 / 经常需要帮助"},
                            {"value": "mid", "label": "60–79 分 / 可以完成基础题"},
                            {"value": "high", "label": "80–100 分 / 可以完成综合题"},
                        ],
                        required=False,
                    ),
                    QuestionnaireQuestion(
                        id="experience",
                        prompt=f"你在真实项目或工作中使用过 {skill.name} 吗？",
                        answer_type="choice",
                        options=[
                            {"value": "none", "label": "没有接触过"},
                            {"value": "practice", "label": "做过练习或课程作业"},
                            {"value": "project", "label": "做过个人项目"},
                            {"value": "work", "label": "在工作中独立负责过"},
                            {"value": "lead", "label": "负责设计或指导他人"},
                        ],
                        required=False,
                    ),
                    QuestionnaireQuestion(
                        id="independence",
                        prompt=f"遇到 {skill.name} 的新问题时，你通常需要多少帮助？",
                        answer_type="choice",
                        options=[
                            {"value": "guided", "label": "需要逐步指导"},
                            {"value": "occasional", "label": "偶尔需要提示"},
                            {"value": "independent", "label": "可以独立解决"},
                            {"value": "mentor", "label": "可以帮助他人解决"},
                        ],
                        required=False,
                    ),
                ],
            )
        )
    return CareerQuestionnaire(
        source_type=source_type, source_label=source_label, sections=sections
    )
