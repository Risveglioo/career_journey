from pydantic import BaseModel, Field

from career_os_bridge.adapters.llm import StructuredLLMClient


class SplitJobDescription(BaseModel):
    title: str = Field(min_length=1)
    company: str | None = None
    city: str | None = None
    raw_text: str = Field(min_length=1)


class JobBoundary(BaseModel):
    title: str = Field(min_length=1)
    company: str | None = None
    city: str | None = None
    start_quote: str = Field(min_length=1)
    end_quote: str = Field(min_length=1)


class SplitJobDocument(BaseModel):
    jobs: list[JobBoundary] = Field(min_length=1)


class JDSplittingService:
    def __init__(self, llm: StructuredLLMClient) -> None:
        self.llm = llm

    def split(self, document_text: str, fallback_title: str) -> list[SplitJobDescription]:
        result = self.llm.generate_structured(
            task=(
                "Split the document into separate job descriptions. A document can contain "
                "jobs from multiple companies or multiple roles from one company. Return one "
                "item per actual company-and-role pair, in original order. Extract the job "
                "title, company and city only when present. For each job, start_quote and "
                "end_quote must be short, exact, unique verbatim excerpts from the beginning "
                "and end of that job in the source document. Do not return or summarize the "
                "whole JD. Do not merge companies. If there is only one job, return one item."
            ),
            input_data={"fallback_title": fallback_title, "document_text": document_text},
            output_schema=SplitJobDocument,
        )
        jobs = []
        cursor = 0
        for index, boundary in enumerate(result.jobs):
            start = document_text.find(boundary.start_quote, cursor)
            if start < 0:
                raise ValueError(f"无法定位第 {index + 1} 个 JD 的开头原文")
            end_start = document_text.find(boundary.end_quote, start)
            if end_start < 0:
                raise ValueError(f"无法定位第 {index + 1} 个 JD 的结尾原文")
            end = end_start + len(boundary.end_quote)
            jobs.append(
                SplitJobDescription(
                    title=boundary.title,
                    company=boundary.company,
                    city=boundary.city,
                    raw_text=document_text[start:end].strip(),
                )
            )
            cursor = end
        return jobs
