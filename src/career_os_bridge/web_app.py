from datetime import date, datetime
from pathlib import Path
import json
import concurrent.futures

import streamlit as st

from career_os_bridge.config import Settings, load_dotenv
from career_os_bridge.services.document_text import SUPPORTED_DOCUMENT_TYPES, extract_document_text
from career_os_bridge.services.jd_extraction import JDExtractionService, RawJobInput
from career_os_bridge.services.jd_splitting import JDSplittingService
from career_os_bridge.services.career_analysis import build_skill_map
from career_os_bridge.services.skill_normalization import SkillNormalizer
from career_os_bridge.services.ai_question_generator import generate_skill_questions
from career_os_bridge.adapters.llm import StructuredLLMClient
from career_os_bridge.adapters.deepseek_provider import DeepSeekProvider
from career_os_bridge.services.ai_roadmap_builder import AIRoadmapBuilder
from career_os_bridge.services.assessment_analyzer import AssessmentAnalyzer

ROOT = Path(__file__).resolve().parents[2]
def _initialize() -> None:
    st.set_page_config(page_title="AI Career OS", page_icon=":material/explore:", layout="wide")
    load_dotenv(ROOT / ".env")
    defaults: dict[str, object] = {
        "jobs": [],
        "skills": [],
        "questionnaire": None,
        "answers": [],
        "profile": [],
        "roadmap": None,
        "ai_questions": None,
        "ai_answers": {},
        "assessment_analysis": None,
        "assessment_version": "v0",
        "extracted_texts": [],
        "job_candidates": [],
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def _clear_downstream(from_module: str) -> None:
    dependencies = {
        "jobs": ("skills", "ai_questions", "ai_answers", "assessment_analysis", "profile", "roadmap"),
        "skills": ("ai_questions", "ai_answers", "assessment_analysis", "profile", "roadmap"),
        "assessment": ("assessment_analysis", "profile", "roadmap"),
    }
    empty_values = {
        "skills": [], "ai_questions": None, "ai_answers": {},
        "assessment_analysis": None, "profile": [], "roadmap": None,
    }
    for key in dependencies[from_module]:
        st.session_state[key] = empty_values[key]
def _llm_client() -> StructuredLLMClient:
    settings = Settings.from_environment()
    return StructuredLLMClient(
        DeepSeekProvider(
            api_key=settings.require_deepseek(),
            base_url=settings.deepseek_base_url,
            model=settings.deepseek_model,
            timeout_seconds=max(settings.request_timeout_seconds, 180),
            max_retries=settings.max_retries,
        )
    )


def _render_upload() -> None:
    st.title("上传目标岗位 JD")
    st.caption("上传或粘贴 JD，提取文字后确认岗位信息，再生成目标技能地图")

    uploads = st.file_uploader(
        "选择 JD 文件（支持 PDF、DOCX、TXT、MD、RTF，可多选）",
        type=SUPPORTED_DOCUMENT_TYPES,
        accept_multiple_files=True,
        key="upload-jd-files",
    )
    manual_text = st.text_area("或直接粘贴 JD 原文", height=180, key="upload-jd-text")

    if st.button("提取文字并预览", type="secondary", disabled=not (manual_text.strip() or uploads)):
        _do_extract_text(uploads, manual_text)

    _render_text_preview()
    _render_job_confirmation()


def _do_extract_text(
    uploads: list | None,
    manual_text: str | None,
) -> None:
    candidates: list[tuple[str, str]] = []
    if manual_text and manual_text.strip():
        candidates.append(("manual.txt", manual_text.strip()))
    for upload in uploads or []:
        try:
            text = extract_document_text(upload.name, upload.getvalue())
            candidates.append((upload.name, text))
        except Exception as e:
            st.error(f"文件 {upload.name} 提取失败：{e}")

    if not candidates:
        st.warning("没有可提取的文字内容。")
        return

    st.session_state.extracted_texts = candidates
    st.success(f"已提取 {len(candidates)} 个来源的文字，请预览并确认。")
    st.session_state.job_candidates = []
    st.rerun()


def _render_text_preview() -> None:
    extracted = st.session_state.extracted_texts
    if not extracted:
        return

    st.subheader("📄 文字提取预览")
    for filename, text in extracted:
        with st.expander(f"📄 {filename}", expanded=True):
            st.text_area(
                f"{filename} 内容",
                value=text,
                height=200,
                key=f"preview-{filename}",
                disabled=True,
            )


def _try_split_jobs(text: str, filename: str) -> list[dict]:
    """Attempt to split text into job descriptions. Falls back to single entry."""
    try:
        client = _llm_client()
        splitter = JDSplittingService(client)
        split_jobs = splitter.split(text, "目标岗位")
        return [
            {
                "source": filename,
                "index": idx,
                "title": sj.title,
                "company": sj.company or "",
                "city": sj.city or "",
                "raw_text": sj.raw_text,
            }
            for idx, sj in enumerate(split_jobs)
        ]
    except Exception:
        return [
            {
                "source": filename,
                "index": 0,
                "title": "目标岗位",
                "company": "",
                "city": "",
                "raw_text": text,
            }
        ]


def _render_job_confirmation() -> None:
    extracted = st.session_state.extracted_texts
    if not extracted:
        return

    existing = st.session_state.job_candidates
    if not existing:
        with st.spinner("正在识别岗位信息..."):
            # 并行调用 AI 拆分多个文件的 JD，大幅缩短等待时间
            all_candidates: list[dict] = []
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                futures = {
                    pool.submit(_try_split_jobs, text, filename): filename
                    for filename, text in extracted
                }
                for future in concurrent.futures.as_completed(futures):
                    try:
                        all_candidates.extend(future.result())
                    except Exception as exc:
                        st.warning(f"文件 {futures[future]} 拆分失败：{exc}")
            st.session_state.job_candidates = all_candidates
            st.rerun()
        return

    st.subheader("确认岗位信息")
    st.caption("以下岗位信息由 AI 识别，请确认后点击「确认文字并识别 JD」")

    confirmed: list[dict] = []
    for i, job in enumerate(existing):
        with st.expander(f"岗位 {i + 1}：{job['title']}（来自 {job['source']}）", expanded=True):
            col1, col2, col3 = st.columns(3)
            with col1:
                title = st.text_input("岗位名称", value=job["title"], key=f"job-title-{i}")
            with col2:
                company = st.text_input("公司", value=job["company"], key=f"job-company-{i}")
            with col3:
                city = st.text_input("城市", value=job["city"], key=f"job-city-{i}")
            confirmed.append({
                "title": title,
                "company": company,
                "city": city,
                "raw_text": job["raw_text"],
                "source": job["source"],
            })

    if st.button("确认文字并识别 JD", type="primary"):
        _do_parse_jds(confirmed)


def _do_parse_jds(confirmed: list[dict]) -> None:
    with st.spinner("正在解析 JD 并生成技能地图..."):
        try:
            _clear_downstream("jobs")
            client = _llm_client()
            extractor = JDExtractionService(client)
            raw_jobs = []
            for idx, jc in enumerate(confirmed):
                raw_jobs.append(
                    RawJobInput(
                        id=f"web-{jc['source']}-{idx}",
                        title=jc["title"],
                        company=jc["company"] or None,
                        city=jc["city"] or None,
                        source=jc["source"],
                        collected_at=date.today(),
                        raw_text=jc["raw_text"],
                    )
                )
            jobs = [extractor.extract(raw).job for raw in raw_jobs]
            st.session_state.jobs = [job.model_dump(mode="json") for job in jobs]

            aliases_path = ROOT / "config" / "skill_aliases.example.json"
            if aliases_path.exists():
                aliases = json.loads(aliases_path.read_text(encoding="utf-8"))
            else:
                aliases = {}

            st.session_state.skills = [
                skill.model_dump(mode="json")
                for skill in build_skill_map(jobs, SkillNormalizer(aliases))
            ]
            st.success(
                f"✅ 已解析 {len(jobs)} 个岗位，"
                f"生成 {len(st.session_state.skills)} 项目标技能。"
                "请进入「技能地图」查看。"
            )
        except Exception as error:
            st.error(f"JD 解析失败：{error}")
            st.info("请检查 JD 文本是否完整，或尝试重新提取。")


def _render_skill_map() -> None:
    st.header("目标技能地图")
    if not st.session_state.skills:
        st.info("请先在「上传 JD」页面导入 JD 并生成技能地图。")
        return

    skills_df = [
        {
            "技能名称": s["name"],
            "分类": s["category"],
            "目标等级": f"{s.get('target_level', 3)}/5",
            "岗位覆盖率": f"{s.get('job_coverage', 0):.0%}",
            "优先级": s.get("priority", ""),
        }
        for s in st.session_state.skills
    ]
    st.dataframe(skills_df, width="stretch", hide_index=True)

    if st.session_state.skills and st.button("生成 AI 情境问题", type="primary"):
        with st.spinner("正在生成 AI 情境评估问题..."):
            try:
                client = _llm_client()
                questions = generate_skill_questions(client, st.session_state.skills)
                _clear_downstream("skills")
                st.session_state.ai_questions = questions.model_dump(mode="json")
                st.session_state.assessment_version = datetime.now().strftime("%Y%m%d-%H%M%S")
                st.success("✅ AI 情境问题已生成，请前往「能力评估」页面作答。")
                st.rerun()
            except Exception as e:
                st.error(f"AI 情境题生成失败：{e}")

    if st.session_state.ai_questions:
        st.subheader("AI 生成的情境问题")
        for q in st.session_state.ai_questions["questions"]:
            with st.expander(f"🔄 {q['question']}"):
                st.caption(f"技能 ID：{q['skill_id']} | 类型：{q['question_type']}")
                if q.get("options"):
                    for opt in q["options"]:
                        st.write(f"- {opt['label']}")
                if q.get("help_text"):
                    st.info(q["help_text"])


def _render_assessment() -> None:
    st.header("能力评估")
    ai_questions = st.session_state.ai_questions
    if not ai_questions:
        st.info("请先在「技能地图」页面点击「生成 AI 情境问题」。")
        return

    version = st.session_state.get("assessment_version", "v0")

    with st.form("assessment-form"):
        for section_index, skill in enumerate(st.session_state.skills):
            skill_name = skill["name"]
            target_level = skill.get("target_level", 3)

            with st.expander(
                f"{skill_name} · 目标 {target_level}/5", expanded=True
            ):
                prefix = f"assessment-{version}-s{section_index}-{skill_name}"

                skill_ai_qs = [
                    q for q in ai_questions["questions"]
                    if q["skill_id"] == skill_name
                ]

                if not skill_ai_qs:
                    st.caption("该技能暂无 AI 情境题。")
                    continue

                st.caption("请根据真实情况回答以下情境题。")
                for qi, aq in enumerate(skill_ai_qs):
                    aq_key = f"{prefix}-ai-{qi}"
                    if aq["question_type"] == "choice":
                        opts = [opt["label"] for opt in aq["options"]]
                        st.radio(aq["question"], options=opts, key=aq_key)
                    elif aq["question_type"] == "multi_choice":
                        st.markdown(f"**{aq['question']}** *(可多选)*")
                        for oi, opt in enumerate(aq["options"]):
                            st.checkbox(opt["label"], key=f"{aq_key}-opt-{oi}")
                    elif aq["question_type"] == "text":
                        st.text_area(aq["question"], key=aq_key)
                    if aq.get("help_text"):
                        st.caption(f"💡 {aq['help_text']}")

        submitted = st.form_submit_button("提交评估", type="primary", width="stretch")

    if submitted:
        ai_answers = {}
        for section_index, skill in enumerate(st.session_state.skills):
            skill_name = skill["name"]
            skill_ai_qs = [
                q for q in ai_questions["questions"]
                if q["skill_id"] == skill_name
            ]
            for qi, aq in enumerate(skill_ai_qs):
                aq_key = f"assessment-{version}-s{section_index}-{skill_name}-ai-{qi}"
                if aq["question_type"] == "choice":
                    val = st.session_state.get(aq_key)
                    if val:
                        ai_answers[f"{skill_name}_{qi}"] = val
                elif aq["question_type"] == "multi_choice":
                    selected = []
                    for oi in range(len(aq.get("options", []))):
                        if st.session_state.get(f"{aq_key}-opt-{oi}"):
                            selected.append(aq["options"][oi]["value"])
                    if selected:
                        ai_answers[f"{skill_name}_{qi}"] = selected
                elif aq["question_type"] == "text":
                    val = st.session_state.get(aq_key, "")
                    if val and val.strip():
                        ai_answers[f"{skill_name}_{qi}"] = val.strip()

        if not ai_answers:
            st.warning("请至少回答一道评估题。")
            return

        _clear_downstream("assessment")
        st.session_state.ai_answers = ai_answers
        with st.spinner("正在分析能力差距并生成个性化学习路线..."):
            client = _llm_client()
            try:
                analysis = AssessmentAnalyzer(client).analyze(
                    skills=st.session_state.skills,
                    questions=ai_questions["questions"],
                    answers=ai_answers,
                )
                analysis_data = analysis.model_dump(mode="json")
                st.session_state.assessment_analysis = analysis_data
                st.session_state.profile = analysis_data["skills"]
            except Exception as error:
                st.error(f"能力诊断失败：{error}")
                return

            try:
                roadmap = AIRoadmapBuilder(client).build(
                    skill_map=st.session_state.skills,
                    learner_profile=analysis_data["skills"],
                    weekly_hours=10,
                    total_weeks=8,
                    version=version,
                    assessment_answers=ai_answers,
                )
                st.session_state.roadmap = roadmap.model_dump(mode="json")
                st.success("能力诊断和学习路线草案已生成，请前往「学习路线」查看。")
            except Exception as error:
                st.error(f"学习路线生成失败：{error}")
                st.info("能力诊断已保留。你可以前往「学习路线」页面重新生成路线。")


def _roadmap_to_markdown(roadmap: dict) -> str:
    """Convert roadmap dict to a formatted Markdown string."""
    lines = [
        f"# 📋 学习路线",
        f"",
        f"- **总周数**：{roadmap.get('total_weeks', 8)} 周",
        f"- **版本**：{roadmap.get('version', 'unknown')}",
        f"",
        f"---",
        f"",
    ]
    for stage_idx, stage in enumerate(roadmap.get("stages", [])):
        weeks = stage.get("weeks", [])
        week_range = f"第 {weeks[0]}-{weeks[-1]} 周" if weeks else ""
        lines += [
            f"## 阶段 {stage_idx + 1}：{stage.get('title', '')} {week_range}",
            f"",
            f"**技能领域**：{', '.join(stage.get('skills', []))}",
            f"",
        ]
        mode_labels = {
            "theory_first": "理论优先",
            "project_driven": "项目驱动",
            "hybrid": "混合模式",
            "verification_first": "先验证",
        }
        for task_idx, task in enumerate(stage.get("tasks", [])):
            lines += [
                f"### 任务 {task_idx + 1}：{task.get('title', '')}",
                f"",
                f"- ⏱ **预估时间**：{task.get('estimated_hours', 0)} 小时",
                f"- **学习方式**：{mode_labels.get(task.get('learning_mode'), '混合模式')}",
                f"- **采用原因**：{task.get('learning_reason', '')}",
                f"- **学习目标**：{task.get('objective', '')}",
                f"- 📖 **理论学习**：{', '.join(task.get('theory', []))}",
            ]
            if task.get("learning_steps"):
                lines += [f"- **学习步骤**：", *[f"  - {step}" for step in task["learning_steps"]]]
            if task.get("deliverables"):
                lines += [f"- **交付物**：", *[f"  - {d}" for d in task["deliverables"]]]
            lines += [
                f"- ✅ **验收标准**：",
                *[f"  - {acc}" for acc in task.get("acceptance", [])],
                f"- **未通过时**：{task.get('remediation', '')}",
                f"- 📝 **证据笔记**：`{task.get('evidence_note', '')}`",
                f"",
            ]
    return "\n".join(lines)


def _render_roadmap() -> None:
    st.header("学习路线")
    if not st.session_state.profile:
        st.info("完成「能力评估」后，这里会生成个性化的 8-12 周学习路线。")
        return

    analysis = st.session_state.assessment_analysis
    if analysis:
        st.info(analysis.get("summary", ""))

    # Show current profile summary
    with st.expander("当前能力画像", expanded=False):
        profile_data = [
            {
                "技能": p.get("skill_id", ""),
                "当前等级": f"{p.get('current_level', 0)}/5",
                "目标等级": f"{p.get('target_level', 0)}/5",
                "差距": p.get("target_level", 0) - p.get("current_level", 0),
                "可信度": f"{p.get('confidence', 0):.0%}",
            }
            for p in st.session_state.profile
        ]
        st.dataframe(profile_data, width="stretch", hide_index=True)

    # Roadmap generation
    if not st.session_state.roadmap:
        st.subheader("生成学习路线")
        col1, col2 = st.columns(2)
        with col1:
            weekly_hours = st.number_input(
                "每周可投入时间（小时）",
                min_value=1.0,
                max_value=80.0,
                value=10.0,
                step=1.0,
                key="roadmap-weekly-hours",
            )
        with col2:
            total_weeks = st.number_input(
                "总周数",
                min_value=4,
                max_value=16,
                value=8,
                step=1,
                key="roadmap-total-weeks",
            )

        if st.button("生成学习路线", type="primary"):
            with st.spinner("正在根据能力画像生成个性化学习路线..."):
                try:
                    client = _llm_client()
                    builder = AIRoadmapBuilder(client)
                    roadmap = builder.build(
                        skill_map=st.session_state.skills,
                        learner_profile=st.session_state.profile,
                        weekly_hours=weekly_hours,
                        total_weeks=total_weeks,
                        version=st.session_state.get("assessment_version", "v0"),
                        assessment_answers=st.session_state.ai_answers,
                    )
                    st.session_state.roadmap = roadmap.model_dump(mode="json")
                    st.success("学习路线已生成！")
                    st.rerun()
                except Exception as e:
                    st.error(f"生成学习路线失败：{e}")
    else:
        # Display generated roadmap
        roadmap = st.session_state.roadmap
        st.subheader(f"📋 {roadmap.get('total_weeks', 8)} 周学习路线")
        st.caption(f"版本：{roadmap.get('version', 'unknown')}")

        for stage_idx, stage in enumerate(roadmap.get("stages", [])):
            with st.expander(
                f"阶段 {stage_idx + 1}：{stage.get('title', '')} "
                f"（第 {stage['weeks'][0]}-{stage['weeks'][-1]} 周）",
                expanded=True,
            ):
                st.caption(f"技能领域：{', '.join(stage.get('skills', []))}")
                for task_idx, task in enumerate(stage.get("tasks", [])):
                    st.markdown(f"**任务 {task_idx + 1}：{task.get('title', '')}**")
                    st.markdown(f"- ⏱ 预估时间：{task.get('estimated_hours', 0)} 小时")
                    mode_labels = {
                        "theory_first": "理论优先",
                        "project_driven": "项目驱动",
                        "hybrid": "混合模式",
                        "verification_first": "先验证",
                    }
                    st.markdown(f"- 学习方式：{mode_labels.get(task.get('learning_mode'), '混合模式')}")
                    st.markdown(f"- 采用原因：{task.get('learning_reason', '')}")
                    st.markdown(f"- 学习目标：{task.get('objective', '')}")
                    st.markdown(f"- 📖 理论：{', '.join(task.get('theory', []))}")
                    if task.get("learning_steps"):
                        st.markdown("- 学习步骤：")
                        for step in task["learning_steps"]:
                            st.markdown(f"  - {step}")
                    if task.get("deliverables"):
                        st.markdown("- 交付物：")
                        for deliverable in task["deliverables"]:
                            st.markdown(f"  - {deliverable}")
                    st.markdown(f"- ✅ 验收标准：")
                    for acc in task.get("acceptance", []):
                        st.markdown(f"  - {acc}")
                    st.markdown(f"- 未通过时：{task.get('remediation', '')}")
                    st.markdown(f"- 📝 证据笔记：`{task.get('evidence_note', '')}`")
                    st.divider()

        col1, col2, col3 = st.columns([1, 1, 1])
        with col1:
            roadmap_json = json.dumps(roadmap, ensure_ascii=False, indent=2)
            st.download_button(
                label="📥 下载路线图（JSON）",
                data=roadmap_json.encode("utf-8"),
                file_name=f"learning-roadmap-{roadmap.get('version', 'unknown')}.json",
                mime="application/json",
            )
        with col2:
            roadmap_md = _roadmap_to_markdown(roadmap)
            st.download_button(
                label="📥 下载路线图（Markdown）",
                data=roadmap_md.encode("utf-8"),
                file_name=f"learning-roadmap-{roadmap.get('version', 'unknown')}.md",
                mime="text/markdown",
            )
        with col3:
            if st.button("重新生成路线图"):
                st.session_state.roadmap = None
                st.rerun()


def _render_extensions() -> None:
    st.header("扩展工具")
    st.caption("集成 DeepWiki 仓库分析和 Resume Matcher 简历匹配")

    settings = Settings.from_environment()
    deepwiki_url = settings.deepwiki_base_url
    resume_matcher_url = settings.resume_matcher_base_url

    tab1, tab2 = st.tabs(["🔍 DeepWiki 仓库分析", "📄 Resume Matcher 简历匹配"])

    with tab1:
        _render_deepwiki(deepwiki_url)

    with tab2:
        _render_resume_matcher(resume_matcher_url)


def _render_deepwiki(base_url: str) -> None:
    st.subheader("DeepWiki 仓库分析")
    st.caption("分析 GitHub 仓库的架构和代码结构")

    repo_url = st.text_input(
        "GitHub 仓库 URL",
        placeholder="https://github.com/owner/repo",
        key="deepwiki-repo-url",
    )
    learning_goal = st.text_area(
        "学习目标（可选）",
        placeholder="例如：了解项目的整体架构和技术栈",
        height=80,
        key="deepwiki-goal",
    )

    if st.button("分析仓库", type="primary", key="deepwiki-analyze"):
        if not repo_url:
            st.warning("请输入 GitHub 仓库 URL。")
            return
        try:
            from career_os_bridge.adapters.deepwiki import DeepWikiHTTPAdapter

            with st.spinner("正在分析仓库架构..."):
                adapter = DeepWikiHTTPAdapter(base_url)
                result = adapter.analyze_repository(
                    repository_url=repo_url,
                    learning_goal=learning_goal or "了解项目架构",
                )
                st.success("分析完成！")
                st.markdown(f"**仓库：** {result.repository}")
                if result.summary:
                    st.markdown("**总结：**")
                    st.markdown(result.summary)
                if result.modules:
                    st.markdown("**模块：**")
                    for module in result.modules:
                        st.markdown(f"- **{module.name}**（{module.path}）：{module.description}")
                if result.reading_order:
                    st.markdown("**推荐阅读顺序：**")
                    for idx, item in enumerate(result.reading_order, 1):
                        st.markdown(f"{idx}. {item}")
                if result.uncertainties:
                    with st.expander("⚠️ 不确定性", expanded=False):
                        for uncertainty in result.uncertainties:
                            st.markdown(f"- {uncertainty}")
        except Exception as e:
            st.error(f"分析失败：{e}")
            st.info(f"请确认 DeepWiki 服务在 {base_url} 上运行。")


def _render_resume_matcher(base_url: str) -> None:
    st.subheader("Resume Matcher 简历匹配")
    st.caption("将简历与岗位描述进行匹配分析")

    resume_text = st.text_area(
        "粘贴简历内容",
        height=200,
        placeholder="粘贴你的简历内容...",
        key="resume-text",
    )
    jd_text = st.text_area(
        "粘贴岗位描述（JD）",
        height=200,
        placeholder="粘贴目标岗位描述...",
        key="rm-jd-text",
    )

    if st.button("开始匹配", type="primary", key="resume-match"):
        if not resume_text.strip() or not jd_text.strip():
            st.warning("请同时填写简历内容和岗位描述。")
            return
        try:
            from career_os_bridge.adapters.resume_matcher import ResumeMatcherAdapter

            with st.spinner("正在匹配分析..."):
                adapter = ResumeMatcherAdapter(base_url)
                result = adapter.match(
                    resume_text=resume_text.strip(),
                    job_description=jd_text.strip(),
                )
                st.success("匹配完成！")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("匹配分数", f"{result.match_score:.1f}%")
                with col2:
                    st.metric("匹配技能", len(result.skills))
                with col3:
                    st.metric("缺少技能", len(result.missing_skills))

                if result.skills:
                    st.markdown("**✅ 已匹配的技能：**")
                    st.markdown(", ".join(result.skills))
                if result.missing_skills:
                    st.markdown("**❌ 缺少的技能：**")
                    st.markdown(", ".join(result.missing_skills))
                if result.suggestions:
                    st.markdown("**💡 改进建议：**")
                    for suggestion in result.suggestions[:5]:
                        st.markdown(f"- {suggestion}")
        except Exception as e:
            st.error(f"匹配失败：{e}")
            st.info(f"请确认 Resume Matcher 服务在 {base_url} 上运行。")


def main() -> None:
    _initialize()

    # Sidebar
    st.sidebar.title("AI Career OS")
    st.sidebar.caption("职业成长数据和服务状态")

    st.sidebar.metric("已导入 JD", len(st.session_state.jobs))
    st.sidebar.metric("目标技能", len(st.session_state.skills))
    profile = st.session_state.profile
    if profile:
        avg_level = sum(p.get("current_level", 0) for p in profile) / len(profile)
        avg_gap = sum(
            p.get("target_level", 0) - p.get("current_level", 0) for p in profile
        ) / len(profile)
        st.sidebar.metric("平均能力等级", f"{avg_level:.1f}/5")
        st.sidebar.metric("平均能力差距", f"{avg_gap:.1f}")
    st.sidebar.metric("学习路线", "已生成" if st.session_state.roadmap else "未生成")

    st.sidebar.divider()
    settings = Settings.from_environment()
    st.sidebar.subheader("服务配置")
    st.sidebar.write("DeepSeek", "已配置" if settings.deepseek_api_key else "未配置")
    st.sidebar.caption(f"模型：{settings.deepseek_model}")
    st.sidebar.caption(f"DeepWiki: {settings.deepwiki_base_url}")
    st.sidebar.caption(f"Resume Matcher: {settings.resume_matcher_base_url}")

    # Navigation
    pages = [
        st.Page(_render_upload, title="1. 上传 JD", icon=":material/upload_file:"),
        st.Page(_render_skill_map, title="2. 技能地图", icon=":material/account_tree:"),
        st.Page(_render_assessment, title="3. 能力评估", icon=":material/checklist:"),
        st.Page(_render_roadmap, title="4. 学习路线", icon=":material/route:"),
        st.Page(_render_extensions, title="5. 扩展工具", icon=":material/extension:"),
    ]
    st.navigation(pages).run()


if __name__ == "__main__":
    main()
