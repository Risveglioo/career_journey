import ssl
from pathlib import PurePosixPath
from urllib.parse import quote
from urllib.parse import urlparse
from urllib.request import Request, urlopen


class Transport:
    def __init__(self, allow_loopback_self_signed: bool = False) -> None:
        self.allow_loopback_self_signed = allow_loopback_self_signed

    def urlopen(self, request: Request, timeout: float):
        context = ssl.create_default_context()
        if self.allow_loopback_self_signed:
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
        return urlopen(request, timeout=timeout, context=context)


class ObsidianRestAdapter:
    def __init__(self, base_url: str, api_key: str, vault_root: str, timeout_seconds: float = 30, transport=None) -> None:
        if not api_key: raise ValueError("OBSIDIAN_API_KEY is required")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.vault_root = vault_root.strip("/")
        self.timeout_seconds = timeout_seconds
        host = urlparse(self.base_url).hostname
        self.transport = transport or Transport(host in {"127.0.0.1", "localhost", "::1"})

    def _url(self, path: str) -> str:
        relative = PurePosixPath(path)
        if relative.is_absolute() or ".." in relative.parts: raise ValueError("note path must stay inside the configured Vault root")
        full_path = "/".join([self.vault_root, *relative.parts])
        return f"{self.base_url}/vault/{quote(full_path, safe='/')}"

    def _request(self, path: str, method: str, content: str | None = None) -> bytes:
        request = Request(self._url(path), data=content.encode("utf-8") if content is not None else None, headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "text/markdown; charset=utf-8"}, method=method)
        with self.transport.urlopen(request, timeout=self.timeout_seconds) as response:
            return response.read()

    def read_note(self, path: str) -> str:
        return self._request(path, "GET").decode("utf-8")

    def write_note(self, path: str, content: str) -> None:
        self._request(path, "PUT", content)

    def patch_auto_section(self, path: str, content: str) -> None:
        from career_os_bridge.services.markdown_sections import patch_auto_section
        try: note = self.read_note(path)
        except Exception: note = ""
        self.write_note(path, patch_auto_section(note, content))
