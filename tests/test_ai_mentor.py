import unittest

from career_os_bridge.adapters.llm import StructuredLLMClient
from career_os_bridge.schemas.mentor import MentorReviewResult
from career_os_bridge.services.ai_mentor import AIMentor


class Provider:
    def generate(self, task: str, input_data: dict) -> object:
        return {"summary":"进度偏慢","completion_rate":0.5,"time_variance_hours":2,"blocked_skills":["skill-api"],"recommendations":[{"task_id":"todo-1","action":"reduce_scope","reason":"连续阻塞"}],"next_week_priorities":["todo-1"],"requires_confirmation":True}


class AIMentorTests(unittest.TestCase):
    def test_keeps_only_recommendations_for_todo_tasks(self) -> None:
        mentor = AIMentor(StructuredLLMClient(Provider()))
        tasks = [
            {"id":"done-1","status":"done"},
            {"id":"todo-1","status":"todo"},
        ]

        result = mentor.review(tasks, [], ["todo-1"])

        self.assertIsInstance(result, MentorReviewResult)
        self.assertEqual([item.task_id for item in result.recommendations], ["todo-1"])
        self.assertTrue(result.requires_confirmation)

    def test_rejects_model_recommendation_for_started_task(self) -> None:
        class BadProvider:
            def generate(self, task: str, input_data: dict) -> object:
                return {"summary":"x","completion_rate":0,"time_variance_hours":0,"recommendations":[{"task_id":"doing-1","action":"replace","reason":"x"}],"next_week_priorities":[],"requires_confirmation":True}

        mentor = AIMentor(StructuredLLMClient(BadProvider()))

        with self.assertRaisesRegex(ValueError, "unstarted"):
            mentor.review([{"id":"doing-1","status":"doing"}], [], [])


if __name__ == "__main__":
    unittest.main()
