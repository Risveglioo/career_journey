import unittest

from career_os_bridge.schemas.assessment_analysis import AssessmentAnalysis
from career_os_bridge.services.assessment_analyzer import AssessmentAnalyzer


class FakeLLM:
    def generate_structured(self, task, input_data, output_schema):
        self.task = task
        self.input_data = input_data
        return output_schema.model_validate({
            "assessed_at": "2026-07-23",
            "summary": "基础概念尚可，但缺少项目证据。",
            "skills": [{
                "skill_id": "Python",
                "current_level": 2,
                "target_level": 4,
                "confidence": 0.7,
                "strengths": ["能够解释基础语法"],
                "gaps": ["缺少工程实践"],
                "learning_mode": "project_driven",
                "learning_mode_reason": "已有基础，需要通过项目形成能力证据。",
                "verification_needed": ["独立完成一个可运行项目"],
                "priority": 1,
            }],
        })


class AssessmentAnalysisTests(unittest.TestCase):
    def test_analyzer_passes_raw_questions_and_answers_to_model(self):
        llm = FakeLLM()
        result = AssessmentAnalyzer(llm).analyze(
            skills=[{"name": "Python", "target_level": 4}],
            questions=[{"skill_id": "Python", "question": "如何处理异常？"}],
            answers={"Python_0": "使用 try/except 并记录日志"},
        )

        self.assertIsInstance(result, AssessmentAnalysis)
        self.assertEqual(llm.input_data["answers"]["Python_0"], "使用 try/except 并记录日志")
        self.assertEqual(result.skills[0].learning_mode, "project_driven")


if __name__ == "__main__":
    unittest.main()
