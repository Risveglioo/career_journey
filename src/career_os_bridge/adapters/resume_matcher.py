import json
from io import BytesIO
from uuid import uuid4
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile
from pydantic import BaseModel, Field
from urllib.request import Request, urlopen


class ResumeMatchResult(BaseModel):
    skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    match_score: float = Field(ge=0, le=100)
    suggestions: list[str] = Field(default_factory=list)


class _Transport:
    def urlopen(self, request, timeout):
        return urlopen(request, timeout=timeout)


class ResumeMatcherAdapter:
    def __init__(self, base_url: str, timeout_seconds: float = 120, transport=None) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.transport = transport or _Transport()

    def _post(self, endpoint: str, body: bytes, content_type: str) -> dict:
        request = Request(
            f"{self.base_url}/{endpoint.lstrip('/')}",
            data=body,
            headers={"Content-Type": content_type},
            method="POST",
        )
        with self.transport.urlopen(request, timeout=self.timeout_seconds) as response:
            return json.loads(response.read())

    def _post_json(self, endpoint: str, payload: dict) -> dict:
        return self._post(
            endpoint,
            json.dumps(payload, ensure_ascii=False).encode(),
            "application/json",
        )

    def _upload_resume(self, resume_text: str) -> str:
        boundary = f"career-os-{uuid4().hex}"
        prefix = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="resume.docx"\r\n'
            "Content-Type: application/vnd.openxmlformats-officedocument.wordprocessingml.document\r\n\r\n"
        ).encode("utf-8")
        body = prefix + self._build_docx(resume_text) + f"\r\n--{boundary}--\r\n".encode()
        payload = self._post(
            "/api/v1/resumes/upload", body, f"multipart/form-data; boundary={boundary}"
        )
        if payload.get("processing_status") != "ready":
            raise RuntimeError("Resume Matcher resume processing failed")
        resume_id = payload.get("resume_id")
        if not resume_id:
            raise RuntimeError("Resume Matcher did not return a resume ID")
        return resume_id

    @staticmethod
    def _build_docx(text: str) -> bytes:
        paragraphs = "".join(
            f'<w:p><w:r><w:t xml:space="preserve">{escape(line)}</w:t></w:r></w:p>'
            for line in text.splitlines()
        )
        document = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body>{paragraphs}<w:sectPr/></w:body></w:document>"
        )
        content_types = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>"
        )
        relationships = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>"
        )
        output = BytesIO()
        with ZipFile(output, "w", ZIP_DEFLATED) as archive:
            archive.writestr("[Content_Types].xml", content_types)
            archive.writestr("_rels/.rels", relationships)
            archive.writestr("word/document.xml", document)
        return output.getvalue()

    def match(self, resume_text: str, job_description: str) -> ResumeMatchResult:
        if not resume_text.strip() or not job_description.strip():
            raise ValueError("resume and JD text are required")

        resume_id = self._upload_resume(resume_text)
        job_payload = self._post_json(
            "/api/v1/jobs/upload",
            {"job_descriptions": [job_description], "resume_id": resume_id},
        )
        job_ids = job_payload.get("job_id") or []
        if not job_ids:
            raise RuntimeError("Resume Matcher did not return a job ID")

        preview = self._post_json(
            "/api/v1/resumes/improve/preview",
            {"resume_id": resume_id, "job_id": job_ids[0]},
        ).get("data", {})
        ats = preview.get("ats_score") or {}
        additional = (preview.get("resume_preview") or {}).get("additional") or {}
        suggestions = list(ats.get("recommendations") or [])
        suggestions.extend(
            item["suggestion"]
            for item in preview.get("improvements") or []
            if isinstance(item, dict) and item.get("suggestion")
        )
        return ResumeMatchResult(
            skills=additional.get("technicalSkills") or [],
            missing_skills=ats.get("missing_keywords") or [],
            match_score=ats.get("overall_score") or 0,
            suggestions=list(dict.fromkeys(suggestions)),
        )
