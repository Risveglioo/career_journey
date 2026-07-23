import json
from pathlib import Path

from pydantic import TypeAdapter

from career_os_bridge.schemas.assessment import AssessmentAnswer
from career_os_bridge.services.skill_assessment import assess_skill


def build_profile_from_file(source_path: Path, output_path: Path) -> int:
    data = json.loads(source_path.read_text(encoding="utf-8"))
    answers = TypeAdapter(list[AssessmentAnswer]).validate_python(data)
    profiles = [assess_skill(answer).model_dump(mode="json") for answer in answers]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(profiles, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return len(profiles)
