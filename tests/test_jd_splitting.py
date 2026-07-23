import unittest

from career_os_bridge.services.jd_splitting import JDSplittingService


class FakeLLM:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def generate_structured(self, task, input_data, output_schema):
        self.calls.append((task, input_data, output_schema))
        return output_schema.model_validate(self.result)


class JDSplittingTests(unittest.TestCase):
    def test_splits_multiple_companies_in_original_order(self):
        llm = FakeLLM(
            {
                "jobs": [
                    {
                        "title": "测试工程师",
                        "company": "甲公司",
                        "start_quote": "甲公司",
                        "end_quote": "要求A",
                    },
                    {
                        "title": "AI 测试工程师",
                        "company": "乙公司",
                        "start_quote": "乙公司",
                        "end_quote": "要求B",
                    },
                ]
            }
        )

        jobs = JDSplittingService(llm).split(
            "甲公司\n测试工程师\n要求A\n\n乙公司\nAI 测试工程师\n要求B",
            "目标岗位",
        )

        self.assertEqual([job.company for job in jobs], ["甲公司", "乙公司"])
        self.assertEqual(
            [job.raw_text for job in jobs],
            ["甲公司\n测试工程师\n要求A", "乙公司\nAI 测试工程师\n要求B"],
        )
        self.assertIn("multiple companies", llm.calls[0][0])


if __name__ == "__main__":
    unittest.main()
