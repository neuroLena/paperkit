"""Input checklist: what the pipeline needs before a model is called, and whether it is there yet.

Nothing here asks questions. The start screen and the CLI both read this list,
and `plan` and `run` refuse to start while a required item is missing.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import agents, sections, zotero
from .ingestion import rules_ingest
from .schemas import PaperSpec
from .sections import BULLET, HTML_COMMENT, TEMPLATE_LINES, content_lines     # one definition, in sections.py

MIN_WORDS = 30   # below this, a Methods or Results file counts as not filled in
DEFAULT_TITLE = "Working title"


@dataclass
class Check:
    key: str            # stable name: "methods", "facts", ...
    path: str           # where the input lives, relative to the project
    label: str
    level: str          # "required" | "recommended" | "optional"
    ok: bool
    detail: str         # what was found
    hint: str = ""      # what to put there


def read_facts_csv(path: Path) -> list[dict]:
    """Rows of a facts CSV. Raises ValueError if the id, text and source columns are not all there."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not {"id", "text", "source"} <= set(reader.fieldnames or []):
            raise ValueError("needs the columns id, text, source")
        return [{k: (row.get(k) or "").strip() for k in ("id", "text", "source")} for row in reader]


def _text_check(root: Path, key: str, rel: str, label: str, hint: str) -> Check:
    path = root / rel
    if not path.is_file():
        return Check(key, rel, label, "required", False, "file is missing", hint)
    words = sum(len(line.split()) for line in content_lines(path))
    if words == 0:
        return Check(key, rel, label, "required", False, "still the placeholder text", hint)
    if words < MIN_WORDS:
        return Check(key, rel, label, "required", False, f"only {words} words", hint)
    return Check(key, rel, label, "required", True, f"{words} words", hint)


def _list_check(root: Path, key: str, rel: str, label: str, noun: str, hint: str) -> Check:
    path = root / rel
    if not path.is_file():
        return Check(key, rel, label, "required", False, "file is missing", hint)
    count = len(content_lines(path))
    return Check(key, rel, label, "required", count > 0, f"{count} {noun}(s)" if count else "nothing listed yet", hint)


def _section_ids(root: Path) -> list[str]:
    try:
        raw = yaml.safe_load((root / "paper.yaml").read_text(encoding="utf-8")) or {}
        return [sec["id"] for sec in raw.get("sections", []) if isinstance(sec, dict) and sec.get("id")]
    except Exception:
        return []


def draft_notes(root: Path, sec_id: str) -> list[str]:
    """What the author should know about inputs/<section>.md: what the build does with it, and what in it
    will not work the way its author probably meant. Counting only, no model."""
    from . import shorten
    from .validators.common import headings, paragraphs, short

    try:
        text = sections.text(root, sec_id)
        raw = yaml.safe_load((root / "paper.yaml").read_text(encoding="utf-8")) or {}
        sec = next(s for s in raw.get("sections", []) if isinstance(s, dict) and s.get("id") == sec_id)
        limit = int(sec.get("max_words") or 0)
    except Exception:
        return []
    if not text:
        return []                                            # nothing of yours in it: the section is written from scratch
    notes = []
    for_model = bool(sections.FOR_MODEL.search(text))
    if not for_model and sections.written(root, sec_id):
        notes.append(f"the pipeline has written this section, so the build uses its draft in drafts/, not this file. "
                     f"To use this text as it is, delete drafts/{sec_id}*.md")
    elif not for_model:
        notes.append("no [WRITE] or [CHANGE] mark: the build uses this text as it is, "
                     "unless you run the writing steps for this section")
    own = shorten.own_words(text)
    if limit and own >= limit:
        notes.append(f"your own text has {own} words, the limit is {limit}")
    elif limit and own and for_model:
        notes.append(f"{own} of the {limit} words allowed are yours already, {limit - own} left for what is still to write")
    alone = sum(1 for block, _ in paragraphs(text) if shorten.KEEP in block and not shorten.MARKS.sub("", block).strip())
    if alone:
        notes.append(f"{alone} [KEEP] on a line of its own marks nothing: put [KEEP] at the end of each paragraph to keep")
    required = [str(h) for h in sec.get("required_headings") or []]
    unknown = [h for h in headings(text) if h not in required]
    if required and unknown:
        notes.append("not a heading of paper.yaml: " + "; ".join(f"'{short(h, 50)}'" for h in unknown))
    return notes


def _has_section(root: Path, sec_id: str) -> bool:
    try:
        raw = yaml.safe_load((root / "paper.yaml").read_text(encoding="utf-8")) or {}
        return any(isinstance(sec, dict) and sec.get("id") == sec_id for sec in raw.get("sections", []))
    except Exception:
        return False


def _spec_checks(root: Path) -> list[Check]:
    hint = "title, study design, and each section with its required headings and word limit"
    path = root / "paper.yaml"
    if not path.is_file():
        return [Check("spec", "paper.yaml", "Paper specification", "required", False, "file is missing", hint)]
    try:
        spec = PaperSpec.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    except Exception as exc:   # YAML syntax or schema error: report it, do not crash the checklist
        reason = " ".join(str(exc).split())[:70]
        return [Check("spec", "paper.yaml", "Paper specification", "required", False, f"not valid: {reason}", hint)]
    names = ", ".join(sec.id for sec in spec.sections)
    checks = [Check("spec", "paper.yaml", "Paper specification", "required", bool(spec.sections),
                    f"{spec.design}; sections: {names}" if spec.sections else "no sections defined", hint)]
    titled = bool(spec.title.strip()) and spec.title.strip() != DEFAULT_TITLE
    checks.append(Check("title", "paper.yaml", "Paper title", "recommended", titled,
                        spec.title if titled else "still the default title", "the real title of the paper"))
    return checks


def _facts_check(root: Path) -> Check:
    hint = "one row per number the text may use: id (F1, F2...), text as it should print, source"
    rel, path = "inputs/facts.csv", root / "inputs" / "facts.csv"
    if not path.is_file():
        return Check("facts", rel, "Facts registry", "required", False, "file is missing", hint)
    try:
        rows = read_facts_csv(path)
    except (ValueError, csv.Error, UnicodeDecodeError) as exc:
        return Check("facts", rel, "Facts registry", "required", False, f"not readable: {exc}", hint)
    examples = [r for r in rows if "EXAMPLE" in r["text"]]
    real = [r for r in rows if r not in examples]
    if not real:
        return Check("facts", rel, "Facts registry", "required", False,
                     "only the example rows" if examples else "no facts yet", hint)
    if examples:
        return Check("facts", rel, "Facts registry", "required", False,
                     f"{len(real)} fact(s), but {len(examples)} example row(s) are still there", hint)
    expected = {r["id"]: {"text": r["text"], "source": r["source"]} for r in real}
    built = root / "facts" / "facts.json"
    try:
        current = json.loads(built.read_text(encoding="utf-8")) if built.is_file() else {}
    except ValueError:
        current = None
    if current != expected:
        return Check("facts", rel, "Facts registry", "required", False,
                     f"{len(real)} fact(s), but facts/facts.json is out of date: run `paperkit facts`", hint)
    return Check("facts", rel, "Facts registry", "required", True, f"{len(real)} fact(s)", hint)


def _key_check(root: Path) -> Check:
    """A key for every provider the planner, writer and reviewer are routed to."""
    try:
        agents.configure(root)
        providers = sorted({agents.route(kind)[0] for kind in agents.PIPELINE_AGENTS})
    except (ValueError, OSError) as exc:
        reason = " ".join(str(exc).split())[:70]
        return Check("api_key", "config/models.yaml", "API key", "recommended", False,
                     f"model configuration is not valid: {reason}", "a valid config/models.yaml")
    lacking = [p for p in providers if not agents.has_key(p)]
    names = " and ".join(agents.PROVIDERS[p][0] for p in providers)
    detail = (f"no key for {', '.join(lacking)}: needed for plan and run, not for a dry run" if lacking
              else f"set ({', '.join(providers)})")
    return Check("api_key", ".env", "API key", "recommended", not lacking, detail,
                 f"{names} in the environment or in .env")


def _count(folder: Path, patterns: tuple[str, ...]) -> int:
    return sum(1 for pattern in patterns for _ in folder.glob(pattern)) if folder.is_dir() else 0


def check_inputs(root: str | Path) -> list[Check]:
    root = Path(root)
    checks = _spec_checks(root)
    checks += [
        _text_check(root, "methods", "inputs/methods.md", "Methods section",
                    "the full Methods section, as in the manuscript"),
        _text_check(root, "results", "inputs/results.md", "Results section",
                    "the full Results section: text, tables, figure captions"),
        _list_check(root, "key_messages", "inputs/key_messages.md", "Key messages", "message",
                    "three to five points the paper must get across, one per line"),
        _list_check(root, "limitations", "inputs/limitations.md", "Limitations", "item",
                    "known limitations and untested assumptions, one per line"),
        _facts_check(root),
    ]
    if _has_section(root, "introduction"):
        checks.insert(len(checks) - 1, _text_check(
            root, "introduction", "inputs/introduction.md", "Introduction",
            "your Introduction: notes, a draft with marks, or the finished text "
            "(needs the introduction section in paper.yaml)"))
    entries = len(zotero.load_bib(root / "refs" / "library.bib"))
    checks.append(Check("bib", "refs/library.bib", "Reference library", "recommended", entries > 0,
                        f"{entries} reference(s)" if entries else "no references: nothing can be cited",
                        "Better BibTeX auto-export from Zotero, or a copy of a .bib file"))
    checks.append(_key_check(root))
    pages = [p for p in (root / "wiki").glob("*.md") if p.stem not in {"index", "SCHEMA"}] if (root / "wiki").is_dir() else []
    checks.append(Check("wiki", "wiki/", "Source pages", "optional", bool(pages),
                        f"{len(pages)} page(s)" if pages else "none: the reviewer cannot check citations",
                        "one page per cited source, named <citation key>.md"))
    if (root / ".papers").is_dir():
        pdfs = _count(root / ".papers", ("*.pdf", "*.PDF"))
        checks.append(Check("papers", ".papers/", "Source PDFs", "optional", pdfs > 0,
                            f"{pdfs} PDF(s)" if pdfs else "none", "the papers you cite, for building source pages"))
    if (root / rules_ingest.GUIDES).is_dir():
        found = rules_ingest.state(root)
        detail = ("none" if not found["guides"] and not found["candidates"]
                  else f"{found['guides']} file(s), no rules yet: run `paperkit rules extract`" if not found["candidates"]
                  else f"{found['guides']} file(s), {found['approved']} of {found['relevant']} rule(s) approved"
                  + (f", {found['candidates'] - found['relevant']} for other sections"
                     if found["candidates"] > found["relevant"] else "")
                  + (f", {found['conflicts']} contradiction(s) to settle" if found["conflicts"] else ""))
        checks.append(Check("guides", ".writing_guides/", "Writing guides", "optional", found["approved"] > 0, detail,
                            "the journal's guide for authors and reporting guidelines, as PDF; then `paperkit rules extract`"))
    listed = {check.path: check for check in checks}
    for sec_id in _section_ids(root):                        # the author's file of each section: inputs/<section>.md
        rel, file = f"inputs/{sec_id}.md", sections.path(root, sec_id)
        notes = "".join(f"\n{' ' * 12}note: {note}" for note in draft_notes(root, sec_id))
        if rel in listed:                                    # introduction, methods, results: the row is there already
            listed[rel].detail += notes
        elif file.is_file():
            lines = len(content_lines(file))
            checks.append(Check(sec_id, rel, f"{sec_id.capitalize()} text", "optional", lines > 0,
                                (f"{lines} line(s) of your own" if lines else "empty: written from scratch") + notes,
                                "your own text for this section, with optional [KEEP], [CHANGE: ...] and [WRITE: ...] marks"))
        old = root / "inputs" / f"{sec_id}_draft.md"         # the file name of earlier versions
        if content_lines(old):
            checks.append(Check(f"{sec_id}_draft", f"inputs/{sec_id}_draft.md", "Old draft file", "optional", False,
                                f"no longer read: move its text into inputs/{sec_id}.md", ""))
    if (root / "inputs" / "tables").is_dir():
        tables = _count(root / "inputs" / "tables", ("*.csv", "*.tsv"))
        checks.append(Check("tables", "inputs/tables/", "Result tables", "optional", tables > 0,
                            f"{tables} table file(s)" if tables else "none",
                            "CSV or TSV result tables, described in manifest.yaml"))
    return checks


def missing(checks: list[Check], level: str = "required") -> list[Check]:
    return [c for c in checks if c.level == level and not c.ok]


def use_color() -> bool:
    return sys.stdout.isatty() and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"


def tag(check: Check) -> tuple[str, str]:
    """Status word and its ANSI colour code."""
    if check.ok:
        return "[ok]", "32"
    return {"required": ("[missing]", "31"), "recommended": ("[to do]", "33")}.get(check.level, ("[--]", "2"))


def line(check: Check, color: bool = False) -> str:
    word, code = tag(check)
    status = f"\033[{code}m{word:<10}\033[0m" if color else f"{word:<10}"
    return f"  {status}{check.path:<28}{check.label:<21}{check.detail}"


def render(checks: list[Check], color: bool = False) -> str:
    required = [c for c in checks if c.level == "required"]
    ready = sum(c.ok for c in required)
    rows = ["Inputs"] + [line(c, color) for c in checks]
    rows.append(f"Required inputs ready: {ready} of {len(required)}")
    return "\n".join(rows)
