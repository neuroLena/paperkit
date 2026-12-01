"""Build: join the sections, substitute numbers, run pandoc, write the report."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from . import facts, sections, shorten, zotero
from .schemas import Claim, ClaimTable, Issue, PaperSpec, SectionSpec
from .validators import citations, structure
from .validators.common import COMMENT, MARKER, GateContext, cite_keys, short


def own_issues(root: Path, spec: PaperSpec, sec: SectionSpec, text: str, fact_reg: dict) -> list[Issue]:
    """What code checks in a section that goes into the paper as the author's own text.

    Against paper.yaml: required headings, their order, no other heading, the word limit. Against the library:
    every [@key]. These block the build until they are fixed or the build is forced. Citations typed as
    "(Author, year)" are reported once, as a warning. Typed numbers and the wording are not checked: the text is
    the author's, and there is no claim table to check it against.
    """
    bib = zotero.load_bib(root / "refs" / "library.bib")
    cited = Claim(id="C0", text="the author's own text", category="ASSUMED", cite_keys=sorted(cite_keys(text)))
    ctx = GateContext(spec=spec, sec=sec, claims=ClaimTable(section_id=sec.id, claims=[cited]), facts=fact_reg,
                      bib_keys=set(bib), rules=[])              # no claim table: any key of the library may be cited
    where, out, by_hand = f"{sec.id} (inputs/{sec.id}.md)", [], []
    for found in structure.check(text, ctx) + citations.check(text, ctx):
        if found.message.startswith("Citation typed by hand"):
            by_hand.append(found.excerpt)
        elif found.severity == "blocking":
            out.append(Issue(gate="build", message=f"{where}: {found.message}", excerpt=found.excerpt))
    if by_hand:
        out.append(Issue(gate="build", severity="warning", excerpt=short(by_hand[0]),
                         message=f"{where}: {len(by_hand)} citation(s) typed by hand. They will not be in the "
                                 f"reference list: only [@key] citations are"))
    return out


def assemble(root: Path, spec: PaperSpec, fact_reg: dict, force: bool = False) -> tuple[Path, list[Issue]]:
    """drafts/<section>.md -> build/paper.md. Numbers are substituted here and claim tags removed.

    A section the pipeline has not written, whose inputs/<section>.md has text and no [WRITE] or [CHANGE] mark,
    goes in with that text as it is (see sections.py); own_issues checks it.
    With `force`, a section that has no finished draft goes in with the draft of its latest round. That is still
    reported as blocking: forcing builds the paper anyway, it does not make a problem go away.
    """
    issues: list[Issue] = []
    parts = ["---", f"title: {json.dumps(spec.title, ensure_ascii=False)}", "---", ""]
    for sec in spec.sections:
        path = root / "drafts" / f"{sec.id}.md"
        if sections.uses_own_text(root, sec.id):
            text = sections.own_text(root, sec.id)
            issues += own_issues(root, spec, sec, text, fact_reg)
        else:
            if not path.exists():
                path = latest_draft(root, sec.id) if force else None
                if path is None:
                    issues.append(Issue(gate="build", message=f"No finished draft for section '{sec.id}'"))
                    continue
                issues.append(Issue(gate="build", message=f"Section '{sec.id}' is not finished: its latest draft "
                                                          f"{path.relative_to(root).as_posix()} was used"))
            text = path.read_text(encoding="utf-8")
        for fid in sorted(facts.used(text) - set(fact_reg)):
            issues.append(Issue(gate="build", message=f"{sec.id}: fact {fid} is not in facts.json"))
        text = COMMENT.sub("", facts.render(text, fact_reg))
        for m in MARKER.finditer(text):
            issues.append(Issue(gate="build", severity="warning", message=f"{sec.id}: open marker {m.group(0)}"))
        body = "\n".join(line.rstrip() for line in text.strip().splitlines())
        parts += [f"# {sec.title}", "", body, ""]
    parts += ["# References", ""]
    if force and any(i.severity == "blocking" for i in issues):
        issues.append(Issue(gate="build", severity="warning",
                            message="Forced build: the paper was built although the blocking problems are open"))
    out = root / "build" / "paper.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")
    return out, issues


def pandoc(md_path: Path, root: Path, spec: PaperSpec) -> Path | None:
    """paper.md -> paper.docx with a reference list. Skipped when pandoc is not installed."""
    if shutil.which("pandoc") is None:
        return None
    out = md_path.with_suffix(".docx")
    cmd = ["pandoc", str(md_path), "--citeproc", "--bibliography", str(root / "refs" / "library.bib"), "-o", str(out)]
    if spec.csl:
        cmd += ["--csl", str(root / spec.csl)]
    subprocess.run(cmd, check=True)
    return out


def own_note(root: Path, sec_id: str) -> str:
    """What to add to a section's status when the build takes the author's own text for it."""
    return f" (your own text from inputs/{sec_id}.md, used as it is)" if sections.uses_own_text(root, sec_id) else ""


def latest_draft(root: Path, sec_id: str) -> Path | None:
    """The finished draft of a section, or the draft of its last round if it never finished."""
    final = root / "drafts" / f"{sec_id}.md"
    if final.exists():
        return final
    rounds = [(int(m.group(1)), f) for f in (root / "drafts").glob(f"{sec_id}.r*.md")
              if (m := re.fullmatch(rf"{re.escape(sec_id)}\.r(\d+)", f.stem))]
    return max(rounds)[1] if rounds else None


def where_to_shorten(root: Path, spec: PaperSpec) -> list[str]:
    """Report lines for every section whose latest draft is over its word limit. Counting only, no model."""
    lines: list[str] = []
    for sec in spec.sections:
        path = latest_draft(root, sec.id)
        found = shorten.analyse(path.read_text(encoding="utf-8"), sec.max_words) if path else None
        if not found:
            continue
        try:
            table = json.loads((root / "state" / "claims" / f"{sec.id}.json").read_text(encoding="utf-8"))
            claims = len(table.get("claims") or [])
        except (OSError, ValueError, AttributeError):
            claims = 0
        text = sections.text(root, sec.id)
        lines += [""] + shorten.report_lines(sec.id, path.relative_to(root).as_posix(), found, claims,
                                             shorten.kept_words(text), shorten.own_words(text))
    return lines


def report(root: Path, spec: PaperSpec, status: dict[str, str], issues: list[Issue],
           forced: dict[str, list[Issue]] | None = None) -> Path:
    """build/report.md: section statuses, everything left open for a person, and where to shorten a long draft.

    `forced` has, for each section a person accepted by force, the problems that are still open in it.
    """
    forced = forced or {}
    lines = [f"# Report: {spec.title}", "", "## Sections", ""]
    for sec in spec.sections:
        note = f" (accepted by you, {len(forced[sec.id])} open problem(s))" if sec.id in forced else ""
        lines.append(f"- {sec.id}: {status.get(sec.id, 'NEW')}{note}{own_note(root, sec.id)}")
    lines += ["", "## Open issues", ""]
    rows = [f"- [{i.severity}] {i.gate}: {i.message}" + (f" | {i.excerpt}" if i.excerpt else "") for i in issues]
    for sec in spec.sections:
        path = root / "state" / "reviews" / f"{sec.id}.open.json"
        if status.get(sec.id) == "ESCALATED" and path.exists():
            for item in json.loads(path.read_text(encoding="utf-8")):
                rows.append(f"- [escalated] {sec.id} / {item['gate']}: {item['message']}"
                            + (f" | {item['excerpt']}" if item.get("excerpt") else ""))
        for item in forced.get(sec.id, []):
            rows.append(f"- [forced] {sec.id} / {item.gate}: {item.message}"
                        + (f" | {item.excerpt}" if item.excerpt else ""))
    lines += rows or ["- none"]
    lines += where_to_shorten(root, spec)
    out = root / "build" / "report.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out
