from urllib.parse import urlparse
import json
import re
from pydantic import BaseModel, Field
from urllib.request import Request, urlopen


def validate_public_github_url(repository_url: str) -> str:
    parsed = urlparse(repository_url)
    if parsed.scheme != "https" or parsed.hostname != "github.com":
        raise ValueError("repository must use HTTPS on github.com")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("repository URL cannot include credentials or parameters")
    segments = [segment for segment in parsed.path.split("/") if segment]
    if len(segments) != 2:
        raise ValueError("repository URL must contain only owner and repository")
    owner, repository = segments
    repository = repository.removesuffix(".git")
    if not owner or not repository:
        raise ValueError("repository owner and name are required")
    return f"https://github.com/{owner}/{repository}"


class RepoModule(BaseModel):
    name: str
    path: str
    description: str


class RepoAnalysis(BaseModel):
    repository: str
    summary: str
    modules: list[RepoModule] = Field(default_factory=list)
    architecture_mermaid: str = ""
    reading_order: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)


class _Transport:
    def urlopen(self, request, timeout): return urlopen(request, timeout=timeout)


class DeepWikiHTTPAdapter:
    def __init__(self, base_url: str, endpoint: str = "/chat/completions/stream", timeout_seconds: float = 600, provider: str = "openai", model: str | None = None, transport=None) -> None:
        self.url = f"{base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        self.timeout_seconds = timeout_seconds
        self.provider = provider
        self.model = model
        self.transport = transport or _Transport()

    @staticmethod
    def _decode_stream(raw: bytes) -> str:
        text = raw.decode("utf-8-sig")
        stripped = text.strip()
        if stripped.startswith("{") or stripped.startswith("```"):
            return stripped
        chunks = []
        for line in text.splitlines():
            value = line.strip()
            if not value:
                continue
            if value.startswith("data:"):
                value = value[5:].strip()
            if value == "[DONE]":
                continue
            try:
                payload = json.loads(value)
            except json.JSONDecodeError:
                chunks.append(value)
                continue
            if isinstance(payload, dict):
                content = payload.get("content")
                if content is None:
                    content = (
                        ((payload.get("choices") or [{}])[0].get("delta") or {}).get("content")
                    )
                chunks.append(content if isinstance(content, str) else value)
            elif isinstance(payload, str):
                chunks.append(payload)
        combined = "".join(chunks).strip()
        if combined.startswith("```"):
            first_newline = combined.find("\n")
            if first_newline != -1:
                combined = combined[first_newline + 1 :]
            if combined.rstrip().endswith("```"):
                combined = combined.rstrip()[:-3].rstrip()
        return combined

    @staticmethod
    def _repair_json(text: str) -> str:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end < start:
            return text
        candidate = text[start : end + 1]
        return re.sub(r",\s*([}\]])", r"\1", candidate)

    @staticmethod
    def _loads_model_json(text: str) -> dict:
        try:
            return json.loads(text, strict=False)
        except json.JSONDecodeError:
            return json.loads(DeepWikiHTTPAdapter._repair_json(text), strict=False)

    @staticmethod
    def _build_mermaid(modules: list[RepoModule]) -> str:
        if not modules:
            return ""
        lines = ["flowchart TD"]
        for index, module in enumerate(modules):
            label = f"{module.name}\\n{module.path}".replace('"', "'")
            lines.append(f'  N{index}["{label}"]')
            if index:
                lines.append(f"  N{index - 1} --> N{index}")
        return "\n".join(lines)

    def analyze_repository(self, repository_url: str, learning_goal: str) -> RepoAnalysis:
        repository = validate_public_github_url(repository_url)
        prompt = (
            f"Analyze this repository for the learning goal: {learning_goal}. "
            "Return one valid JSON object and no Markdown or commentary. Use exactly these "
            "types: repository string, summary string, modules array of objects with string "
            "name/path/description, architecture_mermaid must be an empty string, reading_order array of "
            "strings, uncertainties array of strings. Escape every newline inside JSON "
            "strings as \\n and do not use trailing commas. Mark uncertain relationships "
            "explicitly and keep source file paths."
        )
        request = Request(
            self.url,
            data=json.dumps(
                {
                    "repo_url": repository,
                    "messages": [{"role": "user", "content": prompt}],
                    "provider": self.provider,
                    **({"model": self.model} if self.model else {}),
                }
            ).encode(),
            headers={"Content-Type":"application/json"},
            method="POST",
        )
        last_error = None
        for _ in range(2):
            try:
                with self.transport.urlopen(request, timeout=self.timeout_seconds) as response:
                    raw_text = self._decode_stream(response.read())
                    decoded = self._loads_model_json(raw_text)
                if isinstance(decoded.get("uncertainties"), str):
                    decoded["uncertainties"] = [decoded["uncertainties"]]
                result = RepoAnalysis.model_validate(decoded)
                result.architecture_mermaid = self._build_mermaid(result.modules)
                return result
            except (json.JSONDecodeError, ValueError) as error:
                last_error = error
        raise last_error
