from career_os_bridge.adapters.llm import StructuredLLMClient
from career_os_bridge.schemas.ai_questions import AIGeneratedQuestions


def generate_skill_questions(
    llm: StructuredLLMClient,
    skills: list[dict],
    max_skills: int = 8,
    questions_per_skill: int = 2,
) -> AIGeneratedQuestions:
    """Generate scenario-based assessment questions for high-priority skills.

    Filters to skills with priority <= 2 (closest to the job target),
    capped at *max_skills* to keep the API call compact.
    """
    # 按优先级排序，取最需要优先掌握的技能
    # priority 字段为 "high" / "medium" / "low" 字符串，映射为数值以便排序
    _PRIORITY_RANK = {"high": 1, "medium": 2, "low": 3}
    sorted_skills = sorted(
        skills,
        key=lambda s: _PRIORITY_RANK.get(s.get("priority", "low"), 99),
    )
    target_skills = [
        s for s in sorted_skills
        if _PRIORITY_RANK.get(s.get("priority", "low"), 99) <= 2
    ][:max_skills]

    if not target_skills:
        target_skills = sorted_skills[:max_skills]

    skills_input = [
        {"name": s["name"], "category": s.get("category", ""), "target_level": s.get("target_level", 3)}
        for s in target_skills
    ]

    result = llm.generate_structured(
        task=(
            "你是一位资深技术面试官。请为以下每个技能生成实用性情景题，"
            "用于评估候选人的真实能力水平。\n\n"
            "要求：\n"
            f"- 每个技能生成 {questions_per_skill} 道题\n"
            "- 题目应基于真实工作场景，而非纯理论问答\n"
            "- 多选题(multi_choice) 给出 3-4 个选项，可多选\n"
            "- 单选题(choice) 给出 3-4 个选项，只选一个\n"
            "- 文本题(text) 无需选项，候选人自由作答\n"
            "- 所有题目、选项、说明必须使用中文，不得使用英文\n"
            "- 如果技能适合选择题则用 choice/multi_choice，否则用 text\n\n"
            "请严格按以下 JSON 格式返回（不要添加额外字段）：\n"
            '{\n'
            '  "questions": [\n'
            '    {\n'
            '      "skill_id": "技能名称",\n'
            '      "question": "题目内容",\n'
            '      "question_type": "choice",\n'
            '      "options": [{"value": "A", "label": "选项文字"}]\n'
            '    }\n'
            '  ]\n'
            '}\n\n'
            "注意：\n"
            '- "skill_id" 必须使用输入 skills 列表中的 name，完全一致\n'
            '- "question_type" 只能是 "choice"、"multi_choice" 或 "text"\n'
            '- "choice"/"multi_choice" 必须有 "options"，且每个 option 有 "value" 和 "label"\n'
            '- "text" 类型不要 "options"\n'
            '- "help_text" 可选'
        ),
        input_data={
            "questions_per_skill": questions_per_skill,
            "skills": skills_input,
        },
        output_schema=AIGeneratedQuestions,
    )

    return result
