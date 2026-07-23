import json
import unittest
from urllib.error import HTTPError

from career_os_bridge.adapters.deepseek_provider import DeepSeekProvider


class FakeResponse:
    def __init__(self, data: dict) -> None:
        self.data = data

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.data).encode("utf-8")


class FakeTransport:
    def __init__(self, responses: list[object]) -> None:
        self.responses = responses
        self.requests = []

    def urlopen(self, request, timeout: float):
        self.requests.append((request, timeout))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return FakeResponse(response)


class DeepSeekProviderTests(unittest.TestCase):
    def test_sends_chat_completion_and_decodes_json_content(self) -> None:
        transport = FakeTransport(
            [
                {
                    "choices": [
                        {"message": {"content": '{"skills": ["Python"]}'}}
                    ],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                }
            ]
        )
        provider = DeepSeekProvider(
            api_key="secret",
            model="deepseek-chat",
            transport=transport,
            sleeper=lambda _: None,
        )

        result = provider.generate("extract JD", {"raw_text": "Python"})

        self.assertEqual(result, {"skills": ["Python"]})
        request, timeout = transport.requests[0]
        self.assertEqual(request.full_url, "https://api.deepseek.com/chat/completions")
        self.assertEqual(request.headers["Authorization"], "Bearer secret")
        body = json.loads(request.data)
        self.assertEqual(body["model"], "deepseek-chat")
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertEqual(timeout, 60)

    def test_retries_429_and_server_errors(self) -> None:
        transport = FakeTransport(
            [
                self._http_error(429),
                self._http_error(503),
                {"choices": [{"message": {"content": '{"ok": true}'}}]},
            ]
        )
        delays = []
        provider = DeepSeekProvider(
            api_key="secret",
            transport=transport,
            sleeper=delays.append,
            max_retries=2,
        )

        self.assertEqual(provider.generate("task", {}), {"ok": True})
        self.assertEqual(delays, [1, 2])

    def test_does_not_retry_client_errors_or_leak_api_key(self) -> None:
        transport = FakeTransport([self._http_error(400)])
        provider = DeepSeekProvider(
            api_key="top-secret", transport=transport, sleeper=lambda _: None
        )

        with self.assertRaisesRegex(RuntimeError, "HTTP 400") as captured:
            provider.generate("task", {})

        self.assertNotIn("top-secret", str(captured.exception))
        self.assertEqual(len(transport.requests), 1)

    @staticmethod
    def _http_error(status: int) -> HTTPError:
        return HTTPError("https://api.deepseek.com", status, "error", {}, None)


if __name__ == "__main__":
    unittest.main()
