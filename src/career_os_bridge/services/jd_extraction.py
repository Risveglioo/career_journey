from datetime import date

from pydantic import BaseModel, Field

from career_os_bridge.adapters.llm import StructuredLLMClient
from career_os_bridge.schemas.job import ExperienceYears, JobSample, SkillMention
from career_os_bridge.services.jd_import import hash_jd_text


class RawJobInput(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    company: str | None = None
    city: str | None = None
    source: str = Field(min_length=1)
    source_url: str | None = None
    collected_at: date
    raw_text: str = Field(min_length=1)

    @classmethod
    def _validate_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("raw JD text cannot be blank")
        return value

    model_config = {"str_strip_whitespace": False}

    def model_post_init(self, __context: object) -> None:
        self.raw_text = self._validate_text(self.raw_text)


class ExtractedJDFields(BaseModel):
    experience_years: ExperienceYears | None = None
    skills: list[SkillMention] = Field(default_factory=list)
    education: str | None = None
    responsibilities: list[str] = Field(default_factory=list)
    preferred_qualifications: list[str] = Field(default_factory=list)


class ExtractedJob(BaseModel):
    job: JobSample
    education: str | None = None
    responsibilities: list[str] = Field(default_factory=list)
    preferred_qualifications: list[str] = Field(default_factory=list)


class JDExtractionService:
    def __init__(self, llm: StructuredLLMClient) -> None:
        self.llm = llm

    def extract(self, raw: RawJobInput) -> ExtractedJob:
        fields = self.llm.generate_structured(
            task=(
                "Extract experience years, skills, education, responsibilities, and "
                "preferred qualifications from a job description. Do not infer facts "
                "that are absent. Skill requirement must be required, preferred, or unknown."
            ),
            input_data={"title": raw.title, "raw_text": raw.raw_text},
            output_schema=ExtractedJDFields,
        )
        job = JobSample(
            id=raw.id,
            title=raw.title,
            company=raw.company,
            city=raw.city,
            source=raw.source,
            source_url=raw.source_url,
            collected_at=raw.collected_at,
            experience_years=fields.experience_years,
            skills=fields.skills,
            raw_text=raw.raw_text,
            raw_text_hash=hash_jd_text(raw.raw_text),
        )
        return ExtractedJob(
            job=job,
            education=fields.education,
            responsibilities=fields.responsibilities,
            preferred_qualifications=fields.preferred_qualifications,
        )
