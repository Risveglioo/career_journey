import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line_number, raw_line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise ValueError(f"invalid .env entry at line {line_number}")
        key, value = line.split("=", 1)
        key = key.strip()
        if not key or not key.replace("_", "").isalnum() or key[0].isdigit():
            raise ValueError(f"invalid .env entry at line {line_number}")
        os.environ.setdefault(key, value.strip().strip("\"'"))


@dataclass(frozen=True)
class Settings:
    deepseek_api_key: str | None = None
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-v4-pro"
    request_timeout_seconds: float = 60
    max_retries: int = 2
    monthly_budget_cny: float = 100
    obsidian_api_key: str | None = None
    obsidian_base_url: str = "https://127.0.0.1:27124"
    obsidian_vault_root: str = "AI-Career-OS"
    deepwiki_base_url: str = "http://127.0.0.1:8001"
    resume_matcher_base_url: str = "http://127.0.0.1:8000"

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(
            deepseek_api_key=os.getenv("DEEPSEEK_API_KEY") or None,
            deepseek_base_url=os.getenv(
                "DEEPSEEK_BASE_URL", "https://api.deepseek.com"
            ).rstrip("/"),
            deepseek_model=os.getenv("DEEPSEEK_MODEL", "deepseek-v4-pro"),
            request_timeout_seconds=float(
                os.getenv("CAREER_OS_REQUEST_TIMEOUT_SECONDS", "60")
            ),
            max_retries=int(os.getenv("CAREER_OS_MAX_RETRIES", "2")),
            monthly_budget_cny=float(
                os.getenv("CAREER_OS_MONTHLY_BUDGET_CNY", "100")
            ),
            obsidian_api_key=os.getenv("OBSIDIAN_API_KEY") or None,
            obsidian_base_url=os.getenv("OBSIDIAN_BASE_URL", "https://127.0.0.1:27124"),
            obsidian_vault_root=os.getenv("OBSIDIAN_VAULT_ROOT", "AI-Career-OS"),
            deepwiki_base_url=os.getenv("DEEPWIKI_BASE_URL", "http://127.0.0.1:8001"),
            resume_matcher_base_url=os.getenv("RESUME_MATCHER_BASE_URL", "http://127.0.0.1:8000"),
        )

    def require_deepseek(self) -> str:
        if not self.deepseek_api_key:
            raise ValueError("DEEPSEEK_API_KEY is required for AI workflows")
        return self.deepseek_api_key

    def require_obsidian(self) -> str:
        if not self.obsidian_api_key:
            raise ValueError("OBSIDIAN_API_KEY is required for Obsidian REST workflows")
        return self.obsidian_api_key
