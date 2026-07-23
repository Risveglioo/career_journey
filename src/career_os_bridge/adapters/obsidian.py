from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Protocol

from career_os_bridge.services.markdown_sections import patch_auto_section


class NoteAdapter(Protocol):
    def write_note(self, path: str, content: str) -> None: ...


@dataclass(frozen=True)
class WriteResult:
    synced: bool
    export_path: Path | None = None


class ResilientNoteWriter:
    def __init__(self, adapter: NoteAdapter, export_root: Path) -> None:
        self.adapter = adapter
        self.export_root = export_root

    def write_note(self, path: str, content: str) -> WriteResult:
        try:
            self.adapter.write_note(path, content)
            return WriteResult(synced=True)
        except (ConnectionError, OSError, TimeoutError):
            relative = PurePosixPath(path)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("note path must stay inside the export directory")
            export_path = self.export_root.joinpath(*relative.parts)
            export_path.parent.mkdir(parents=True, exist_ok=True)
            export_path.write_text(content, encoding="utf-8")
            return WriteResult(synced=False, export_path=export_path)


class FileSystemObsidianAdapter:
    def __init__(self, vault_root: Path) -> None:
        self.vault_root = vault_root.resolve()

    def _resolve(self, path: str) -> Path:
        relative = PurePosixPath(path)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("note path must stay inside the vault root")
        resolved = self.vault_root.joinpath(*relative.parts).resolve()
        if not resolved.is_relative_to(self.vault_root):
            raise ValueError("note path must stay inside the vault root")
        return resolved

    def read_note(self, path: str) -> str:
        return self._resolve(path).read_text(encoding="utf-8")

    def write_note(self, path: str, content: str) -> None:
        destination = self._resolve(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")

    def patch_auto_section(self, path: str, content: str) -> None:
        destination = self._resolve(path)
        note = destination.read_text(encoding="utf-8") if destination.exists() else ""
        self.write_note(path, patch_auto_section(note, content))
