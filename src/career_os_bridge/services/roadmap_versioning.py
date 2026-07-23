from pathlib import Path


def save_versioned_roadmap(
    current_path: Path, history_directory: Path, new_content: str, old_version: str
) -> Path:
    history_directory.mkdir(parents=True, exist_ok=True)
    snapshot = history_directory / f"roadmap-{old_version}.json"
    if current_path.exists():
        snapshot.write_text(current_path.read_text(encoding="utf-8"), encoding="utf-8")
    current_path.parent.mkdir(parents=True, exist_ok=True)
    current_path.write_text(new_content, encoding="utf-8")
    return snapshot
