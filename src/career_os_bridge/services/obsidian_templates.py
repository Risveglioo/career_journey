from typing import Protocol


class AutoSectionAdapter(Protocol):
    def patch_auto_section(self, path: str, content: str) -> None: ...


TEMPLATES = {
    "Dashboard.md": """## Current Focus

- [[Profile/Learner-Profile|Learner Profile]]
- [[Career/Skill-Maps/Target-Skill-Map|Target Skill Map]]
- [[Roadmaps/Current-Roadmap|Current Roadmap]]
- [[Reviews/Weekly-Review-Index|Weekly Reviews]]
- [[Projects/Repo-Learning-Index|Repository Learning]]
""",
    "Profile/Learner-Profile.md": """## Skill Profile

No generated learner profile yet. Run `build-profile` and sync the result.
""",
    "Career/Skill-Maps/Target-Skill-Map.md": """## Target Skill Map

No generated skill map yet. Run `build-skill-map` and sync the result.
""",
    "Roadmaps/Current-Roadmap.md": """## Current Roadmap

No active roadmap yet. Run `build-ai-roadmap` and confirm it before execution.
""",
    "Reviews/Weekly-Review-Index.md": """## Weekly Reviews

Mentor recommendations remain pending until explicitly confirmed.
""",
    "Projects/Repo-Learning-Index.md": """## Repository Learning

Repository analyses include source paths, reading order, architecture, and uncertainties.
""",
}


def sync_core_templates(adapter: AutoSectionAdapter) -> list[str]:
    for path, content in TEMPLATES.items():
        adapter.patch_auto_section(path, content)
    return list(TEMPLATES)
