import hashlib
import re
from collections.abc import Iterable

from career_os_bridge.schemas.job import JobSample


def normalize_jd_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def hash_jd_text(text: str) -> str:
    normalized = normalize_jd_text(text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def deduplicate_jobs(jobs: Iterable[JobSample]) -> list[JobSample]:
    unique: list[JobSample] = []
    seen: set[str] = set()
    for job in jobs:
        digest = hash_jd_text(job.raw_text)
        if digest in seen:
            continue
        seen.add(digest)
        unique.append(job.model_copy(update={"raw_text_hash": digest}))
    return unique

