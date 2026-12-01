"""The author's file for a section: inputs/<section>.md.

One file per section holds whatever the author has: nothing, notes, a draft with marks, or the finished text.
  - A [WRITE: ...] or [CHANGE: ...] mark leaves that part to the model: the section goes through plan,
    approve and write, and the build uses the draft those steps produce.
  - Text with no such mark can go into the paper as it is. The build takes it while the pipeline has
    written nothing for the section. Once there is a draft in drafts/, the build uses the draft.
Reading and counting only. No model is called here.
"""
from __future__ import annotations

import re
from pathlib import Path

# Lines the scaffold writes into the input files. They do not count as content.
TEMPLATE_LINES = {
    "paste the full methods section here, as it appears in the manuscript.",
    "paste the full results section here: text, tables and figure captions.",
    "three to five points the paper must get across. one per line.",
    "known limitations and assumptions: design, sample, missing data, unmeasured factors,",
    "and which model assumptions were tested and which were not.",
    "your notes for the introduction: what is known, what is not known, and what this study set out to do.",
}
BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])(?:\s+|$)")
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
MARKS = re.compile(r"\[(?:WRITE|CHANGE)\b[^\]]*\]|\[KEEP\]")     # every mark an author can put into the file
FOR_MODEL = re.compile(r"\[(?:WRITE|CHANGE)\b")                   # the two marks that leave a part to the model
TITLE = re.compile(r"\A#(?!#)[^\n]*\n?")                          # a first-level heading at the top: the file's own title


def path(root: str | Path, sec_id: str) -> Path:
    return Path(root) / "inputs" / f"{sec_id}.md"


def content_lines(file: Path) -> list[str]:
    """Lines that carry content: no headings, no scaffold placeholders, no empty bullets."""
    if not file.is_file():
        return []
    out = []
    for line in HTML_COMMENT.sub("", file.read_text(encoding="utf-8")).splitlines():
        text = BULLET.sub("", line).strip()
        if text and not text.startswith("#") and text.lower() not in TEMPLATE_LINES:
            out.append(text)
    return out


def text(root: str | Path, sec_id: str) -> str:
    """The author's text for a section as the planner and the writer get it. The marks stay.

    Taken out: the explanatory comment, the file's own title line, the scaffold's placeholder lines and empty
    bullets. Empty when nothing of the author's is in the file, so an untouched file changes nothing.
    """
    file = path(root, sec_id)
    if not content_lines(file):
        return ""
    raw = TITLE.sub("", HTML_COMMENT.sub("", file.read_text(encoding="utf-8")).lstrip(), count=1)
    rows = [row for row in raw.splitlines()
            if row.strip().lower() not in TEMPLATE_LINES and not (BULLET.match(row) and not BULLET.sub("", row).strip())]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(row.rstrip() for row in rows)).strip()


def without_marks(found: str) -> str:
    """Text with every mark taken out, for readers that have nothing to do with them."""
    return re.sub(r"[ \t]*(?:" + MARKS.pattern + ")", "", found).strip()


def own_text(root: str | Path, sec_id: str) -> str:
    """The author's text as it goes into the paper. Empty when a mark leaves part of it to the model."""
    found = text(root, sec_id)
    if not found or FOR_MODEL.search(found):
        return ""
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]*\[KEEP\]", "", found)).strip() + "\n"


def written(root: str | Path, sec_id: str) -> bool:
    """True once the pipeline has written a draft of the section: the finished one, or the draft of any round."""
    drafts = Path(root) / "drafts"
    return (drafts / f"{sec_id}.md").exists() or any(
        re.fullmatch(rf"{re.escape(sec_id)}\.r\d+", f.stem) for f in drafts.glob(f"{sec_id}.r*.md"))


def uses_own_text(root: str | Path, sec_id: str) -> bool:
    """True if the build takes this section from inputs/<section>.md as it is."""
    return not written(root, sec_id) and bool(own_text(root, sec_id))


def for_readers(root: str | Path, sec_id: str) -> str:
    """The section as a later section should read it: the finished draft if the pipeline wrote one, otherwise
    the author's text. No marks and no claim tags."""
    final = Path(root) / "drafts" / f"{sec_id}.md"
    if final.exists():
        return HTML_COMMENT.sub("", final.read_text(encoding="utf-8")).strip()
    return without_marks(text(root, sec_id))
