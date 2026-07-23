START_MARKER = "<!-- career-os:auto:start -->"
END_MARKER = "<!-- career-os:auto:end -->"


def patch_auto_section(note: str, generated_content: str) -> str:
    """Insert or replace the single generated section in a Markdown note."""

    start_count = note.count(START_MARKER)
    end_count = note.count(END_MARKER)

    if start_count != end_count:
        raise ValueError("auto-section markers are unbalanced")
    if start_count > 1:
        raise ValueError("multiple auto sections are not supported")

    content = generated_content.strip("\n")
    block = f"{START_MARKER}\n{content}\n{END_MARKER}"

    if start_count == 0:
        return f"{note.rstrip()}\n\n{block}\n"

    start = note.index(START_MARKER)
    end = note.index(END_MARKER, start) + len(END_MARKER)
    return f"{note[:start]}{block}{note[end:]}"

