import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from career_os_bridge.adapters.obsidian_rest import ObsidianRestAdapter


class Response:
    def __init__(self, body: bytes = b"") -> None: self.body = body
    def __enter__(self): return self
    def __exit__(self, *args): return None
    def read(self): return self.body


class Transport:
    def __init__(self, responses): self.responses, self.requests = responses, []
    def urlopen(self, request, timeout):
        self.requests.append(request)
        response = self.responses.pop(0)
        if isinstance(response, Exception): raise response
        return response


class ObsidianRestTests(unittest.TestCase):
    def test_reads_and_writes_encoded_vault_paths(self) -> None:
        transport = Transport([Response("内容".encode()), Response()])
        adapter = ObsidianRestAdapter("https://127.0.0.1:27124", "key", "AI-Career-OS", transport=transport)

        self.assertEqual(adapter.read_note("Profile/个人画像.md"), "内容")
        adapter.write_note("Profile/个人画像.md", "新内容")

        self.assertIn("Profile/%E4%B8%AA%E4%BA%BA%E7%94%BB%E5%83%8F.md", transport.requests[0].full_url)
        self.assertEqual(transport.requests[1].method, "PUT")
        self.assertEqual(transport.requests[1].headers["Authorization"], "Bearer key")

    def test_rejects_path_escape(self) -> None:
        adapter = ObsidianRestAdapter("https://127.0.0.1:27124", "key", "AI-Career-OS", transport=Transport([]))
        with self.assertRaises(ValueError): adapter.read_note("../secret.md")

    @patch("career_os_bridge.adapters.obsidian_rest.urlopen")
    def test_allows_self_signed_tls_only_for_loopback(self, mocked_urlopen) -> None:
        mocked_urlopen.return_value = Response()
        local = ObsidianRestAdapter("https://127.0.0.1:27124", "key", "AI-Career-OS")
        local.write_note("test.md", "ok")
        self.assertFalse(mocked_urlopen.call_args.kwargs["context"].check_hostname)

        remote = ObsidianRestAdapter("https://example.com", "key", "AI-Career-OS")
        remote.write_note("test.md", "ok")
        self.assertTrue(mocked_urlopen.call_args.kwargs["context"].check_hostname)


if __name__ == "__main__": unittest.main()
