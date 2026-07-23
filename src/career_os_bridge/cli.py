import argparse
import json
import ssl
from collections.abc import Sequence
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from career_os_bridge.adapters.deepwiki import DeepWikiHTTPAdapter
from career_os_bridge.adapters.deepseek_provider import DeepSeekProvider
from career_os_bridge.adapters.llm import StructuredLLMClient
from career_os_bridge.adapters.obsidian_rest import ObsidianRestAdapter
from career_os_bridge.adapters.resume_matcher import ResumeMatcherAdapter
from career_os_bridge.config import Settings, load_dotenv
from career_os_bridge.services.jd_extraction import JDExtractionService
from career_os_bridge.services.ai_mentor import AIMentor
from career_os_bridge.services.ai_roadmap_builder import AIRoadmapBuilder
from career_os_bridge.workflows.assessment import build_profile_from_file
from career_os_bridge.workflows.assessment_agent import confirm_assessment, start_assessment, submit_assessment
from career_os_bridge.workflows.ai_career import (
    build_ai_roadmap_from_files,
    build_ai_weekly_review_from_files,
    extract_jobs_from_file,
)
from career_os_bridge.workflows.career import run_career_workflow
from career_os_bridge.workflows.learning import (
    build_roadmap_from_files,
    build_weekly_review_from_file,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="career-os")
    commands = parser.add_subparsers(dest="command", required=True)
    skill_map = commands.add_parser(
        "build-skill-map", help="Build a traceable skill map from JSON JD samples."
    )
    skill_map.add_argument("--jobs", type=Path, required=True)
    skill_map.add_argument("--aliases", type=Path, required=True)
    skill_map.add_argument("--output", type=Path, required=True)

    roadmap = commands.add_parser("build-roadmap", help="Rank skill gaps.")
    roadmap.add_argument("--skills", type=Path, required=True)
    roadmap.add_argument("--profiles", type=Path, required=True)
    roadmap.add_argument("--output", type=Path, required=True)

    review = commands.add_parser("weekly-review", help="Summarize learning tasks.")
    review.add_argument("--tasks", type=Path, required=True)
    review.add_argument("--blocked", nargs="*", default=[])
    review.add_argument("--output", type=Path, required=True)

    extract = commands.add_parser(
        "extract-jds", help="Extract structured fields from raw JD text with DeepSeek."
    )
    extract.add_argument("--input", type=Path, required=True)
    extract.add_argument("--output", type=Path, required=True)
    extract.add_argument("--env-file", type=Path, default=Path(".env"))

    profile = commands.add_parser("build-profile", help="Build an evidence-based learner profile.")
    profile.add_argument("--answers", type=Path, required=True)
    profile.add_argument("--output", type=Path, required=True)

    ai_roadmap = commands.add_parser("build-ai-roadmap", help="Generate an 8-12 week AI roadmap.")
    ai_roadmap.add_argument("--skills", type=Path, required=True)
    ai_roadmap.add_argument("--profiles", type=Path, required=True)
    ai_roadmap.add_argument("--output", type=Path, required=True)
    ai_roadmap.add_argument("--history", type=Path, required=True)
    ai_roadmap.add_argument("--weekly-hours", type=float, required=True)
    ai_roadmap.add_argument("--weeks", type=int, choices=range(8, 13), required=True)
    ai_roadmap.add_argument("--version", required=True)
    ai_roadmap.add_argument("--env-file", type=Path, default=Path(".env"))

    ai_review = commands.add_parser("ai-weekly-review", help="Generate pending Mentor suggestions.")
    ai_review.add_argument("--tasks", type=Path, required=True)
    ai_review.add_argument("--logs", type=Path, required=True)
    ai_review.add_argument("--blocked", nargs="*", default=[])
    ai_review.add_argument("--output", type=Path, required=True)
    ai_review.add_argument("--env-file", type=Path, default=Path(".env"))

    assessment = commands.add_parser(
        "start-career-assessment", help="Generate a Chinese skill questionnaire."
    )
    assessment.add_argument("--source", type=Path, required=True)
    assessment.add_argument("--source-type", choices=["jd", "repo"], required=True)
    assessment.add_argument("--label", required=True)
    assessment.add_argument("--output", type=Path, required=True)

    submit = commands.add_parser(
        "submit-career-assessment", help="Build a profile and pending roadmap from answers."
    )
    submit.add_argument("--answers", type=Path, required=True)
    submit.add_argument("--skills", type=Path, required=True)
    submit.add_argument("--output", type=Path, required=True)
    submit.add_argument("--weekly-hours", type=float, required=True)
    submit.add_argument("--weeks", type=int, choices=range(8, 13), required=True)
    submit.add_argument("--version", required=True)
    submit.add_argument("--env-file", type=Path, default=Path(".env"))

    confirm = commands.add_parser(
        "confirm-career-assessment", help="Promote a pending roadmap after user confirmation."
    )
    confirm.add_argument("--assessment", type=Path, required=True)
    confirm.add_argument("--current-roadmap", type=Path, required=True)
    confirm.add_argument("--history", type=Path, required=True)

    repo = commands.add_parser("analyze-repo", help="Analyze a public GitHub repository with DeepWiki.")
    repo.add_argument("--repository", required=True)
    repo.add_argument("--goal", required=True)
    repo.add_argument("--output", type=Path, required=True)
    repo.add_argument("--provider", default="openai")
    repo.add_argument("--model")
    repo.add_argument("--env-file", type=Path, default=Path(".env"))

    match = commands.add_parser("match-resume", help="Match a text resume against a JD.")
    match.add_argument("--resume", type=Path, required=True)
    match.add_argument("--jd", type=Path, required=True)
    match.add_argument("--output", type=Path, required=True)
    match.add_argument("--env-file", type=Path, default=Path(".env"))

    sync = commands.add_parser("sync-obsidian", help="Sync a Markdown file into an Obsidian note.")
    sync.add_argument("--source", type=Path, required=True)
    sync.add_argument("--note", required=True)
    sync.add_argument("--env-file", type=Path, default=Path(".env"))

    doctor = commands.add_parser("doctor", help="Check external service availability.")
    doctor.add_argument("--env-file", type=Path, default=Path(".env"))
    return parser


def _write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def check_service_health(url: str, api_key: str | None = None, timeout: float = 10) -> bool:
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    request = Request(url, headers=headers, method="GET")
    context = ssl.create_default_context()
    if urlparse(url).hostname in {"127.0.0.1", "localhost", "::1"}:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    with urlopen(request, timeout=timeout, context=context) as response:
        response.read(1)
    return True


def _structured_client(env_file: Path) -> StructuredLLMClient:
    load_dotenv(env_file)
    settings = Settings.from_environment()
    provider = DeepSeekProvider(
        api_key=settings.require_deepseek(),
        base_url=settings.deepseek_base_url,
        model=settings.deepseek_model,
        timeout_seconds=settings.request_timeout_seconds,
        max_retries=settings.max_retries,
    )
    return StructuredLLMClient(provider)


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "build-skill-map":
        result = run_career_workflow(args.jobs, args.aliases, args.output)
        print(
            f"Built skill map from {result.sample_count} unique JD samples: "
            f"{result.markdown_path}"
        )
        return 0
    if args.command == "build-roadmap":
        result = build_roadmap_from_files(args.skills, args.profiles, args.output)
        print(f"Ranked {len(result)} skill gaps: {args.output}")
        return 0
    if args.command == "weekly-review":
        build_weekly_review_from_file(args.tasks, args.blocked, args.output)
        print(f"Built weekly review: {args.output}")
        return 0
    if args.command == "extract-jds":
        service = JDExtractionService(_structured_client(args.env_file))
        count = extract_jobs_from_file(args.input, args.output, service)
        print(f"Extracted {count} JD samples: {args.output}")
        return 0
    if args.command == "build-profile":
        count = build_profile_from_file(args.answers, args.output)
        print(f"Built {count} learner skill profiles: {args.output}")
        return 0
    if args.command == "build-ai-roadmap":
        result = build_ai_roadmap_from_files(
            args.skills, args.profiles, args.output, args.history,
            args.weekly_hours, args.weeks, args.version,
            AIRoadmapBuilder(_structured_client(args.env_file)),
        )
        print(f"Built AI roadmap {result.version}: {args.output}")
        return 0
    if args.command == "ai-weekly-review":
        result = build_ai_weekly_review_from_files(
            args.tasks, args.logs, args.output, args.blocked,
            AIMentor(_structured_client(args.env_file)),
        )
        print(f"Built pending Mentor review ({len(result.recommendations)} suggestions): {args.output}")
        return 0
    if args.command == "start-career-assessment":
        result = start_assessment(
            args.source, args.source_type, args.label, args.output
        )
        print(
            f"已生成 {len(result.sections)} 项技能问卷，等待填写："
            f"{args.output / 'answers.json'}"
        )
        return 0
    if args.command == "submit-career-assessment":
        state = submit_assessment(
            args.answers,
            args.skills,
            args.output,
            args.weekly_hours,
            args.weeks,
            args.version,
            AIRoadmapBuilder(_structured_client(args.env_file)),
        )
        print(f"{state['message']} 路线文件：{args.output / state['roadmap_path']}")
        return 0
    if args.command == "confirm-career-assessment":
        state = confirm_assessment(
            args.assessment, args.current_roadmap, args.history
        )
        print(state["message"])
        return 0
    if args.command == "analyze-repo":
        load_dotenv(args.env_file)
        settings = Settings.from_environment()
        result = DeepWikiHTTPAdapter(
            settings.deepwiki_base_url,
            timeout_seconds=settings.request_timeout_seconds * 10,
            provider=args.provider,
            model=args.model,
        ).analyze_repository(args.repository, args.goal)
        _write_json(args.output, result.model_dump(mode="json"))
        print(f"Analyzed repository: {args.output}")
        return 0
    if args.command == "match-resume":
        load_dotenv(args.env_file)
        settings = Settings.from_environment()
        result = ResumeMatcherAdapter(
            settings.resume_matcher_base_url,
            timeout_seconds=settings.request_timeout_seconds * 2,
        ).match(
            args.resume.read_text(encoding="utf-8"),
            args.jd.read_text(encoding="utf-8"),
        )
        payload = result.model_dump(mode="json")
        _write_json(args.output, payload)
        print(f"Matched resume ({payload['match_score']:.0f}/100): {args.output}")
        return 0
    if args.command == "sync-obsidian":
        load_dotenv(args.env_file)
        settings = Settings.from_environment()
        ObsidianRestAdapter(
            settings.obsidian_base_url,
            settings.require_obsidian(),
            settings.obsidian_vault_root,
            timeout_seconds=settings.request_timeout_seconds,
        ).patch_auto_section(args.note, args.source.read_text(encoding="utf-8"))
        print(f"Synced Obsidian note: {args.note}")
        return 0
    if args.command == "doctor":
        load_dotenv(args.env_file)
        settings = Settings.from_environment()
        checks = (
            ("deepwiki", f"{settings.deepwiki_base_url}/health", None),
            ("resume-matcher", f"{settings.resume_matcher_base_url}/api/v1/health", None),
            ("obsidian", settings.obsidian_base_url, settings.obsidian_api_key),
        )
        healthy = True
        for name, url, api_key in checks:
            if name == "obsidian" and not api_key:
                print(f"{name}: unavailable (OBSIDIAN_API_KEY is not configured)")
                healthy = False
                continue
            try:
                check_service_health(url, api_key, settings.request_timeout_seconds)
                print(f"{name}: ok")
            except Exception as error:
                print(f"{name}: unavailable ({type(error).__name__})")
                healthy = False
        return 0 if healthy else 1
    return 1


def entrypoint() -> None:
    raise SystemExit(main())


if __name__ == "__main__":
    entrypoint()
