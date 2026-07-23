import json
import unittest

from career_os_bridge.adapters.deepwiki import DeepWikiHTTPAdapter
from career_os_bridge.adapters.resume_matcher import ResumeMatcherAdapter


class Response:
    def __init__(self, data): self.data = data
    def __enter__(self): return self
    def __exit__(self, *args): return None
    def read(self): return json.dumps(self.data).encode()


class RawResponse(Response):
    def read(self): return self.data


class Transport:
    def __init__(self, data):
        self.data = list(data) if isinstance(data, list) else [data]
        self.requests = []
    def urlopen(self, request, timeout):
        self.requests.append(request)
        return Response(self.data.pop(0))


class RawTransport(Transport):
    def urlopen(self, request, timeout):
        self.requests.append(request)
        return RawResponse(self.data.pop(0))


class ExternalAdapterTests(unittest.TestCase):
    def test_deepwiki_converts_analysis_response(self) -> None:
        transport = Transport({"repository":"https://github.com/owner/repo","summary":"A repo","modules":[{"name":"core","path":"src/core.py","description":"Core"}],"architecture_mermaid":"flowchart LR\nA-->B","reading_order":["src/core.py"],"uncertainties":["runtime relation"]})
        adapter = DeepWikiHTTPAdapter("http://127.0.0.1:8001", transport=transport)
        result = adapter.analyze_repository("https://github.com/owner/repo", "learn tests")
        self.assertEqual(result.modules[0].path, "src/core.py")
        self.assertEqual(transport.requests[0].method, "POST")
        self.assertTrue(transport.requests[0].full_url.endswith("/chat/completions/stream"))

    def test_deepwiki_parses_streamed_sse_json_content(self) -> None:
        raw = (
            b'data: {"content":"```json\\n{\\"repository\\":\\"https://github.com/owner/repo\\",\\"summary\\":\\"A repo\\","}\n'
            b'data: {"content":"\\"modules\\":[],\\"architecture_mermaid\\":\\"\\",\\"reading_order\\":[],\\"uncertainties\\":[]}\\n```"}\n'
            b'data: [DONE]\n'
        )
        transport = RawTransport(raw)
        adapter = DeepWikiHTTPAdapter("http://127.0.0.1:8001", transport=transport)
        result = adapter.analyze_repository("https://github.com/owner/repo", "learn tests")
        self.assertEqual(result.summary, "A repo")
        request_payload = json.loads(transport.requests[0].data)
        self.assertEqual(request_payload["provider"], "openai")

    def test_deepwiki_normalizes_string_uncertainty_from_model(self) -> None:
        transport = RawTransport(
            b'{"repository":"https://github.com/owner/repo","summary":"A repo",'
            b'"modules":[],"architecture_mermaid":"","reading_order":[],'
            b'"uncertainties":"Build configuration was not available."}'
        )
        adapter = DeepWikiHTTPAdapter("http://127.0.0.1:8001", transport=transport)
        result = adapter.analyze_repository("https://github.com/owner/repo", "learn tests")
        self.assertEqual(result.uncertainties, ["Build configuration was not available."])

    def test_deepwiki_retries_once_after_invalid_model_json(self) -> None:
        valid = (
            b'{"repository":"https://github.com/owner/repo","summary":"A repo",'
            b'"modules":[],"architecture_mermaid":"","reading_order":[],'
            b'"uncertainties":[]}'
        )
        transport = RawTransport([b'{"repository": invalid}', valid])
        adapter = DeepWikiHTTPAdapter("http://127.0.0.1:8001", transport=transport)
        result = adapter.analyze_repository("https://github.com/owner/repo", "learn tests")
        self.assertEqual(result.summary, "A repo")
        self.assertEqual(len(transport.requests), 2)

    def test_deepwiki_repairs_wrapped_json_and_trailing_commas(self) -> None:
        transport = RawTransport(
            b'Here is the result:\n```json\n'
            b'{"repository":"https://github.com/owner/repo","summary":"A repo",'
            b'"modules":[],"architecture_mermaid":"","reading_order":[],'
            b'"uncertainties":[],}\n```\nAnalysis complete.'
        )
        adapter = DeepWikiHTTPAdapter("http://127.0.0.1:8001", transport=transport)
        result = adapter.analyze_repository("https://github.com/owner/repo", "learn tests")
        self.assertEqual(result.summary, "A repo")
        self.assertEqual(len(transport.requests), 1)

    def test_deepwiki_accepts_literal_newlines_inside_model_strings(self) -> None:
        transport = RawTransport(
            b'{"repository":"https://github.com/owner/repo",'
            b'"summary":"First line\nSecond line","modules":[],'
            b'"architecture_mermaid":"","reading_order":[],"uncertainties":[]}'
        )
        adapter = DeepWikiHTTPAdapter("http://127.0.0.1:8001", transport=transport)
        result = adapter.analyze_repository("https://github.com/owner/repo", "learn tests")
        self.assertEqual(result.summary, "First line\nSecond line")

    def test_deepwiki_builds_mermaid_from_validated_modules(self) -> None:
        transport = RawTransport(
            b'{"repository":"https://github.com/owner/repo","summary":"A repo",'
            b'"modules":[{"name":"API","path":"src/api.py","description":"HTTP API"},'
            b'{"name":"Tests","path":"tests/test_api.py","description":"API tests"}],'
            b'"architecture_mermaid":"","reading_order":["src/api.py","tests/test_api.py"],'
            b'"uncertainties":[]}'
        )
        adapter = DeepWikiHTTPAdapter("http://127.0.0.1:8001", transport=transport)
        result = adapter.analyze_repository("https://github.com/owner/repo", "learn tests")
        self.assertIn('N0["API\\nsrc/api.py"]', result.architecture_mermaid)
        self.assertIn("N0 --> N1", result.architecture_mermaid)

    def test_resume_matcher_runs_upload_job_and_preview_contract(self) -> None:
        transport = Transport([
            {"message":"uploaded", "request_id":"req-1", "resume_id":"resume-1", "processing_status":"ready", "is_master":True},
            {"message":"stored", "job_id":["job-1"], "request":{}},
            {"request_id":"req-2", "data": {
                "resume_id":None,
                "job_id":"job-1",
                "resume_preview":{"additional":{"technicalSkills":["Python", "FastAPI"]}},
                "improvements":[{"suggestion":"Quantify API reliability impact"}],
                "ats_score":{"overall_score":78, "missing_keywords":["Kubernetes"], "recommendations":["Add Kubernetes evidence"]},
            }},
        ])
        adapter = ResumeMatcherAdapter("http://127.0.0.1:8002", transport=transport)
        result = adapter.match("resume text", "jd text")
        self.assertEqual(result.match_score, 78)
        self.assertEqual(result.skills, ["Python", "FastAPI"])
        self.assertEqual(result.missing_skills, ["Kubernetes"])
        self.assertEqual(result.suggestions, ["Add Kubernetes evidence", "Quantify API reliability impact"])
        self.assertTrue(transport.requests[0].full_url.endswith("/api/v1/resumes/upload"))
        self.assertIn("multipart/form-data; boundary=", transport.requests[0].headers["Content-type"])
        self.assertIn(b'filename="resume.docx"', transport.requests[0].data)
        self.assertIn(b"PK\x03\x04", transport.requests[0].data)
        self.assertTrue(transport.requests[1].full_url.endswith("/api/v1/jobs/upload"))
        self.assertEqual(json.loads(transport.requests[1].data), {"job_descriptions":["jd text"], "resume_id":"resume-1"})
        self.assertTrue(transport.requests[2].full_url.endswith("/api/v1/resumes/improve/preview"))
        self.assertEqual(json.loads(transport.requests[2].data), {"resume_id":"resume-1", "job_id":"job-1"})

    def test_resume_matcher_rejects_failed_resume_processing(self) -> None:
        transport = Transport({"resume_id":"resume-1", "processing_status":"failed"})
        adapter = ResumeMatcherAdapter("http://127.0.0.1:8002", transport=transport)
        with self.assertRaisesRegex(RuntimeError, "processing failed"):
            adapter.match("resume text", "jd text")


if __name__ == "__main__": unittest.main()
