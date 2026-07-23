import json
import time
from collections.abc import Callable
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class HTTPTransport(Protocol):
    def urlopen(self, request: Request, timeout: float): ...


class UrllibTransport:
    def urlopen(self, request: Request, timeout: float):
        return urlopen(request, timeout=timeout)


class DeepSeekProvider:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.deepseek.com",
        model: str = "deepseek-v4-pro",
        timeout_seconds: float = 60,
        max_retries: int = 2,
        transport: HTTPTransport | None = None,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        if not api_key:
            raise ValueError("DeepSeek API key is required")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.transport = transport or UrllibTransport()
        self.sleeper = sleeper

    def generate(self, task: str, input_data: dict) -> object:
        body = json.dumps(
            {
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "Return only a valid JSON object for the requested task.",
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {"task": task, "input": input_data}, ensure_ascii=False
                        ),
                    },
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0,
            },
            ensure_ascii=False,
        ).encode("utf-8")
        request = Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        for attempt in range(self.max_retries + 1):
            try:
                with self.transport.urlopen(
                    request, timeout=self.timeout_seconds
                ) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                content = payload["choices"][0]["message"]["content"]
                return json.loads(content)
            except HTTPError as error:
                retryable = error.code == 429 or 500 <= error.code < 600
                if not retryable or attempt == self.max_retries:
                    raise RuntimeError(f"DeepSeek request failed with HTTP {error.code}") from error
            except (URLError, TimeoutError) as error:
                if attempt == self.max_retries:
                    detail = (
                        "响应读取超时"
                        if isinstance(error, TimeoutError)
                        else str(getattr(error, "reason", error))
                    )
                    raise RuntimeError(
                        f"DeepSeek 请求失败（模型 {self.model}）：{detail}。"
                        "请稍后重试，或提高 CAREER_OS_REQUEST_TIMEOUT_SECONDS。"
                    ) from error
            except (KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
                raise RuntimeError("DeepSeek returned an invalid response") from error
            self.sleeper(2**attempt)

        raise RuntimeError("DeepSeek request failed")
