<!-- Written by scaffold.py. UPDATE_CODE=1 bash setup.sh rewrites this file, so change the text in scaffold.py. -->
# paperkit

Writes the sections of a scientific paper from finished results, with AI agents.

Code decides the order of the steps. A model is called for one step at a time, with a clean context.
Three things hold throughout: the model proposes, code checks, and you approve.

## Before you start

This file is in the `paperkit` folder, next to `setup.sh`. Setup is described in `start_here.txt` in the same folder: run `bash setup.sh` first, then put your key in `.env`.

The paper is in the project folder: `sci_paper_writing_agent/`, unless you gave `setup.sh` another name. Every file path below is inside that folder unless it says otherwise.

Every command below needs the environment to be active:

```bash
cd paperkit
source .venv/bin/activate
paperkit start
```

`paperkit start` shows the checklist of inputs and then a menu. The menu lists the steps below in the same order and under the same numbers: step 6 is menu 6. Two more entries can be used at any time: `v` validates the current draft and `s` shows the section statuses.
`paperkit` works from this folder and from the project folder.

## The order of work

"Required" means the paper cannot be written without the step. "Optional" steps improve the result and can be left out.

| # | Step | Command | Needed | Calls the model |
|---|---|---|---|---|
| 1 | Fill in the inputs | edit the files, or `paperkit start` | Required | no |
| 2 | Choose the model and test the connection | `paperkit ping` | Recommended | a small test |
| 3 | Dry run on a stand-in model | `paperkit dry-run` | Optional | no |
| 4 | Draft facts and key messages from the Results | `paperkit extract facts`, `paperkit extract key-messages` | Optional | yes |
| 5 | Writing rules from guides | `paperkit rules extract`, then `check`, then `approve` | Optional | yes |
| 6 | Plan the claim table | `paperkit plan discussion` | Required | yes |
| 7 | Search the literature | `paperkit evidence search discussion`, then `review`, then `apply` | Optional | yes |
| 8 | Read and approve the claim table | `paperkit approve discussion` | Required | no |
| 9 | Write: writer, gates, reviewer | `paperkit run discussion` | Required | yes |
| 10 | Build the paper and the report | `paperkit build` | Required | no |

The shortest path is 1, 6, 8, 9, 10. Steps 6 to 9 are done once for each section in `paper.yaml` that the model writes.

A section you have already written needs none of steps 6 to 9. Put its text in `inputs/<section>.md` with no `[WRITE: ...]` or `[CHANGE: ...]` mark, and step 10 takes it into the paper as it is.

At any time: `paperkit status` (menu `s`) shows where each section stands, `paperkit check` prints the input checklist, and `paperkit validate discussion` (menu `v`) runs the checks on the current draft without calling a model.
Menu `v` and step 10 can also go on although something did not pass: see "Forcing" after step 10.

### 1. Fill in the inputs (required)

See the table under "Inputs". `paperkit start` goes through the missing ones with you.
`plan` and `run` do not call the model while a required input is missing. `--force` overrides that.

### 2. Test the connection (recommended)

`paperkit ping` shows which model each agent uses and sends each one a small request. Do this before the first real step.

### 3. Dry run (optional)

`paperkit dry-run` runs every step on a stand-in model, in a scratch copy under `.cache/dryrun/`. It needs no key and costs nothing, and your files are not changed. It shows that the inputs fit together.

### 4. Draft facts and key messages (optional)

Use this if you have not written `inputs/facts.csv` or `inputs/key_messages.md` by hand.

- `paperkit extract facts` reads the Results and Methods a few paragraphs at a time. A fact is kept only if it appears word for word in your text.
- `paperkit extract key-messages` drafts three to five messages from the Results.
- Both only fill a file that is empty or still holds the examples. `--force` replaces real content; the menu asks first.

Read both files afterwards and correct them. If you edit `inputs/facts.csv` by hand, run `paperkit facts` to rebuild `facts/facts.json`.

### 5. Writing rules from guides (optional)

Put the journal's guide for authors, reporting guidelines and style guides in `.writing_guides/journal`, `reporting` or `general`, as PDF, `.md` or `.txt`. Then, in this order:

```bash
paperkit rules extract      # reads the guides and proposes rules -> rules/candidates.json
paperkit rules check        # drops rules that repeat another, flags rules that contradict each other
paperkit rules approve      # asks about each rule; or: paperkit rules approve R1 R4, or --all
```

- A rule is kept only if its quote is really in the guide. Code works out the page.
- Only rules for the sections in your `paper.yaml` are compared and asked about.
- Nothing is used until you approve it. Approved rules go to `rules/active_rules.json`, and the writer and reviewer get the ones for their section.
- `.writing_guides/general/discussion_rules.md` is a starter set of general rules for the Discussion. Edit it as you like: setup never overwrites it, but creates it again if you delete it. Its rules are used only if you approve them. Your own rules go in a text file like it: one rule per sentence, and at most 15 rules per file.
- A rule that bans specific words is also checked by code.
- `paperkit rules list` shows every rule. `paperkit rules reject R4` takes one out. `paperkit rules restore R7` brings back a rule that `check` dropped.
- Word limits and required headings from a guide still go in `paper.yaml` by hand.

### 6. Plan the claim table (required)

`paperkit plan discussion` builds `state/claims/discussion.json`: one row for each claim the section will make, with its category, its facts and its sources.

If `inputs/<section>.md` has text of yours, the planner also notes on each claim which mark it comes from (`draft_mark`: KEEP, CHANGE or WRITE). Step 8 shows it as "from your draft: [WRITE]", and step 7 can search for those claims only.

### 7. Search the literature (optional)

Run this after planning, because it searches for the claims in the table. It uses Semantic Scholar; put a free key in `.env` as `SEMANTIC_SCHOLAR_API_KEY`, because searches without a key are often refused.

```bash
paperkit evidence search discussion              # searches and screens -> build/evidence_discussion.md
paperkit evidence search discussion --to-write   # only the claims from the [WRITE] and [CHANGE] parts of your draft
paperkit evidence search discussion C4 C7        # only the claims you name
paperkit evidence review discussion              # asks about each suggestion: accept, reject or later
paperkit evidence accept discussion --all        # accepts all papers with a checked label at once
paperkit evidence apply discussion               # carries accepted suggestions into the claim table
```

- For each claim it looks for studies that support it, studies that contradict it, and other ways to read the finding.
- Every paper is a real record from the search service. A label is kept only if the sentence it rests on is in the abstract.
- The labels come from abstracts only: read a paper before you accept it.
- An accepted paper must be in `refs/library.bib` before a claim can cite it. Papers that are not there are written to `refs/suggested.bib`: import that file into Zotero and run `apply` again. If Zotero does not write `library.bib`, use `--add-to-library`.
- Accepted papers and interpretations become new claims. The claim table then loses its approval.
- A narrower search (`--to-write`, or claim ids) leaves what was found for the other claims as it is. `--to-write` needs a claim table that was planned from an `inputs/<section>.md` with `[WRITE: ...]` or `[CHANGE: ...]` marks.
- `accept --all` takes every undecided paper labelled supports, contradicts or mixed, because code found the sentence behind those labels in the abstract. Papers with an unclear label or no abstract, and the other interpretations, stay for `review`: decide those one by one.

### 8. Read and approve the claim table (required)

This is the one manual check for each section. Open `state/claims/discussion.json` (or menu 8), correct what is wrong, then run `paperkit approve discussion`.
Nothing is written from a table you have not approved.

### 9. Write (required)

`paperkit run discussion` runs writer, then gates, then reviewer, for up to `max_rounds` rounds. It prints each stage as it happens.
`paperkit run` with no section name does this for every section.

- If the gates find a problem, the draft goes back to the writer without reaching the reviewer.
- The finished section is `drafts/discussion.md`. The draft of each round is `drafts/discussion.r1.md`, `r2` and so on.
- If problems remain after the last round, the status is ESCALATED and the open problems are in `state/reviews/discussion.open.json`. Nothing is accepted silently.
- If an earlier run had finished the section, a run that ends ESCALATED moves that draft to `drafts/discussion.previous.md`. So `drafts/discussion.md` is never a leftover from an older run.

### 10. Build (required)

`paperkit build` joins the finished sections into `build/paper.md`, puts the numbers in, and writes `build/report.md`.

- `build/paper.docx` is also made if pandoc is installed and nothing blocking is left.
- Which text a section gets:
  - the draft the pipeline produced, if step 9 has written one (`drafts/<section>.md`);
  - otherwise your own text in `inputs/<section>.md`, as it is, if it has text and no `[WRITE: ...]` or `[CHANGE: ...]` mark. Only the `[KEEP]` marks, the header comment and a `# Title` line at the top are taken out.
- Your own text is checked against `paper.yaml` and the library: required headings and their order, no other heading, the word limit, and every `[@key]`. A problem blocks the build until you fix the file or force the build. Citations typed as "(Author, year)" give a warning, because they do not reach the reference list. Typed numbers and the wording are not checked.
- The report and `paperkit status` say "your own text from inputs/<section>.md, used as it is" for such a section. `paperkit check` says the same in a note under the file.
- Once the pipeline has written a draft of a section, the build uses that draft. To go back to your own text, delete `drafts/<section>*.md`.
- A section in `paper.yaml` with neither is reported as blocking. Remove a section from `paper.yaml` if it is not part of this paper.
- For a draft over its word limit, the report says where to shorten it.

### Forcing: going on although something did not pass (optional)

Two separate things can be forced. Both are your decision, and neither hides a problem: what is still open stays in `build/report.md`.

| What | Command | Menu | What it does |
|---|---|---|---|
| Accept a draft | `paperkit validate discussion --force` | `v`, then answer yes | The current draft becomes `drafts/discussion.md` and the status becomes FORCED |
| Build anyway | `paperkit build --force` | 10, then answer yes | `build/paper.md` and the `.docx` are made although blocking problems are open. A section with no finished draft goes in with the draft of its latest round. No status changes |

- "The current draft" is `drafts/discussion.md` if it exists, otherwise the draft of the latest round. Menu `v` prints which file it checked. `--file` accepts any other file.
- The menu asks only when there is something to force, and the default answer is no.
- For a FORCED section the report lists what is still open as `[forced]`. The gates run again at each build, so the list follows your own edits to `drafts/discussion.md`. Problems the reviewer left open stay listed, because only the reviewer can clear them.
- Step 9 replaces a forced draft: with the new draft if that one passes, and if it does not, the forced draft is moved to `drafts/discussion.previous.md`.
- With `--force` both commands end with exit code 0.

## If you change something later

Nothing that is already written changes by itself. A change takes effect when the step that reads the file runs again.

| You changed | Run again |
|---|---|
| `inputs/<section>.md`, for a section the model writes: wording or marks | 9, 10 |
| `inputs/<section>.md`, for a section the model writes: what the section says | 6, 8, 9, 10 |
| `inputs/<section>.md`, for a section that goes in as your own text | 10 |
| `inputs/introduction.md`, when the Discussion is already planned | 6, 8, 9, 10 for the Discussion, if what the Introduction says has changed |
| Methods, Results, key messages, limitations or introduction notes | 6, 8, 9, 10 |
| `inputs/facts.csv`: a corrected value under the same id | `paperkit facts`, then 10 |
| `inputs/facts.csv`: facts added or removed | `paperkit facts`, then 6, 8, 9, 10 |
| `refs/library.bib`: new references the section should cite | 6, 8, 9, 10 |
| The claim table, by hand | 8, 9, 10 |
| Approved writing rules, word limits or headings in `paper.yaml` | 9, 10 |
| A page in `wiki/` | 9, 10 |
| The finished draft `drafts/<section>.md`, by hand | `paperkit validate <section>` (menu `v`), then 10. Step 9 would write it again from scratch |

Step 6 replaces the claim table for that section. If you used the literature search, run `paperkit evidence apply <section>` after step 6: it adds the accepted suggestions again for every claim that is unchanged. For claims that changed, run `paperkit evidence search <section>` again.

Setup and the rules from the guides (step 5) never need repeating because of such a change. Step 4 is worth repeating only if the Results changed.

## Inputs

"Required" inputs are the ones `plan` and `run` insist on. `paperkit check` shows the state of each.

| File or folder | What goes in it | Needed |
|---|---|---|
| `paper.yaml` | Title, study design, and for each section its word limit and headings | Required; the title itself is recommended |
| `inputs/methods.md` | The full Methods section, as in the manuscript (at least 30 words) | Required |
| `inputs/results.md` | The full Results section: text, tables, figure captions | Required |
| `inputs/key_messages.md` | Three to five points the paper must get across, one per line | Required; step 4 can draft it |
| `inputs/limitations.md` | Known limitations and untested assumptions, one per line | Required |
| `inputs/facts.csv` | Every number the text may use: `id,text,source` | Required; step 4 can draft it |
| `inputs/introduction.md` | Your Introduction: notes, a draft with marks, or the finished text | Required only if `paper.yaml` has an `introduction` section |
| `.env` (in the `paperkit` folder, not in the project) | The key of your model provider | Required for every step that calls a model |
| `refs/library.bib` | Your references, best as a Better BibTeX auto-export from Zotero | Recommended: without it nothing can be cited |
| `inputs/<section>.md` | Your own text for a section: a starting point for the model, or the finished section | Optional, except `introduction.md` |
| `.writing_guides/` | Guides for step 5 | Optional |
| `wiki/<citation key>.md` | One page per cited source: what it found, with quotes | Optional: the reviewer checks citations against these pages |
| `.papers/`, `inputs/tables/` | Source PDFs and result tables | Not read by any command yet |

Notes on single inputs:

- **`paper.yaml`:** `design: observational` bans causal wording; `experimental` allows it. `max_words` is enforced. `required_headings` must appear in that order. `number_whitelist` and `term_whitelist` list tokens the checks should leave alone.
- **`inputs/facts.csv`:** the text never contains a typed number. Each number is a fact with an id, and the writer uses the id.
- **`inputs/<section>.md`** (`introduction.md`, `discussion.md`): the one file for your own text of a section. Leave it empty and the section is written from scratch. Paste a finished text with no `[WRITE: ...]` or `[CHANGE: ...]` mark and the build takes it as it is. Or paste what you have and mark it for the model: `[KEEP]` for final wording, `[CHANGE: what to change]`, and `[WRITE: what it covers]` on its own line where text is missing. The file's own header explains this. Put `[KEEP]` at the end of each paragraph you want kept, with an empty line between paragraphs: a `[KEEP]` on a line of its own marks nothing. One `[WRITE: ...]` line per paragraph, each saying what that paragraph covers, gives more than one general line. `paperkit check` notes how many of the allowed words your own text already uses, a `[KEEP]` that marks nothing, and headings that are not in `paper.yaml`.
- **`inputs/introduction.md` and the Discussion:** the Discussion is planned against the Introduction that will be in the paper. That is the pipeline's finished draft of it if there is one, and your file otherwise. The Introduction never depends on the Discussion. A file named `inputs/<section>_draft.md` from an earlier version is no longer read; `setup.sh` renames it when the new name is free.
- **`wiki/`:** step 7 writes a page for each paper you accept, from its abstract. Add what you find in the full text.

## What the checks enforce in a draft

- The required `## ...` headings from `paper.yaml`, in the given order, and the word limit.
- Every paragraph ends with a claim tag: `<!-- C3 -->` or `<!-- C3,C4 -->`. Every claim in the table is used.
- No digits in the text. Numbers are written as `{{F12}}` and filled in from `facts/facts.json` at build time.
- Citations only as `[@key]`. The key must be in `refs/library.bib` and in the claim table.
- Wording matches the claim category: OBSERVED, INFERRED, ASSUMED or SPECULATIVE.
- No overstated wording, and no causal wording in an observational study.
- A word that an approved writing rule bans is flagged. It blocks the draft if the rule is marked as required.
- No `[KEEP]`, `[CHANGE: ...]` or `[WRITE: ...]` mark left over from your own text.

## Section statuses

| Status | Meaning | What to do |
|---|---|---|
| NEW | Not planned yet | Step 6 |
| CLAIMS_INVALID | The claim table has an error, such as an unknown fact or citation key | Correct the table, or plan again |
| AWAITING_APPROVAL | The claim table is waiting for you | Step 8 |
| APPROVED | Ready to write | Step 9 |
| DONE | The section passed the gates and the reviewer | Step 10 |
| ESCALATED | Problems remained after the last round | Read `state/reviews/<section>.open.json` and the report, fix the cause, run step 9 again. Or accept the draft as it is: see "Forcing" |
| FORCED | You accepted a draft that did not pass | Step 10. What is still open is listed in the report |

## Where the results are

| File | What it is |
|---|---|
| `state/claims/<section>.json` | The claim table |
| `drafts/<section>.md` | The finished section |
| `drafts/<section>.rN.md` | The draft of round N |
| `drafts/<section>.previous.md` | A finished draft that a later run, ending ESCALATED, moved aside |
| `state/reviews/` | What the gates and the reviewer found in each round |
| `build/paper.md`, `build/paper.docx` | The assembled paper |
| `build/report.md` | Statuses, open problems, and where to shorten |
| `build/evidence_<section>.md` | The literature search, to read |
| `rules/candidates.json`, `rules/active_rules.json` | All rules from the guides, and the approved ones |
| `refs/suggested.bib` | Accepted papers that are not in your library yet |
| `state/log/` | Every model call, as JSON |

## Models and keys

Every key is in one `.env` file in the `paperkit` folder, next to `setup.sh`. It is never inside the project folder. A value already set in the shell wins over the file.

Each agent uses the provider and model set in `config/models.yaml`. `PAPERKIT_PROVIDER` and `PAPERKIT_MODEL` in `.env` change the default without editing that file. Two providers are built in:

- `nvidia`: key in `NVIDIA_API_KEY`. The free, rate-limited endpoints at build.nvidia.com, or a local NIM through `NVIDIA_BASE_URL`.
- `anthropic`: key in `ANTHROPIC_API_KEY`.

Menu 2 can save the provider, the model and the key, and tests the connection.

### Settings in .env

| Setting | Default | What it does |
|---|---|---|
| `PAPERKIT_PROVIDER`, `PAPERKIT_MODEL` | `anthropic` and its default model | Provider and model for every agent without its own entry in `config/models.yaml` |
| `PAPERKIT_REASONING` | the model's own | `low`, `high` or `max` sets how much a reasoning model thinks; `off` turns thinking off where a model allows it. NVIDIA only |
| `PAPERKIT_MAX_TOKENS` | 8000 | The longest answer a model may give |
| `PAPERKIT_TIMEOUT` | 300 | Seconds to wait without any bytes from the model. NVIDIA only |
| `PAPERKIT_CHUNK_WORDS` | 500 | Words of Results per request in `extract facts` |
| `PAPERKIT_GUIDE_WORDS` | 1500 | Words of a guide per request in `rules extract` |
| `PAPERKIT_CHECK_RULES` | 80 | Rules per request in `rules check` |
| `PAPERKIT_SEARCH_RESULTS` | 5 | Papers per search in `evidence search` |
| `SEMANTIC_SCHOLAR_API_KEY` | none | Key for the literature search |
| `GITHUB_USER`, `GITHUB_TOKEN`, `VISIBILITY` | | Used only by `publish.sh` |

## When something goes wrong

| What you see | What to do |
|---|---|
| `Answer was cut off: raise PAPERKIT_MAX_TOKENS` | Set `PAPERKIT_MAX_TOKENS=16000` (or 32000) in `.env` |
| `HTTP 504`, or no answer from an NVIDIA model | Set `PAPERKIT_REASONING=low`. Run `paperkit ping`: if that fails too, the model is down or busy, so wait or put another model in `config/models.yaml` |
| `Too long: N words, limit M`, section ESCALATED | Run `paperkit build` and read "Where to shorten" in `build/report.md`. Often the claim table has too many claims for the limit. To go on with the draft as it is, see "Forcing" |
| `No finished draft for section 'x'` in the report | Write that section (steps 6 to 9), or put your finished text in `inputs/x.md` with no `[WRITE]` or `[CHANGE]` mark, or remove the section from `paper.yaml`. `paperkit build --force` builds with its latest draft |
| Section is CLAIMS_INVALID | A claim names a fact id or citation key that does not exist. Correct `state/claims/<section>.json` |
| Semantic Scholar is not answering | Put a free key in `.env` as `SEMANTIC_SCHOLAR_API_KEY`, then run the search again |
| A step that failed half way | Run it again. Answers already received are saved in `.cache/` and are not asked for twice |

## Git and publish.sh

`publish.sh`, in this folder, is a development tool: it commits the code and uploads it to GitHub. You do not need it to write a paper. See Part B of `start_here.txt`.

The one `.gitignore` is in this folder too. It keeps `.env`, `.venv/`, `inputs/`, `drafts/`, `state/`, `facts/`, `build/`, `.papers/`, `.writing_guides/` and `.cache/` out of Git. So `publish.sh` does not back up your manuscript text.

## Where to change things

- Provider and model per agent: `config/models.yaml`, or `PAPERKIT_PROVIDER` and `PAPERKIT_MODEL`.
- Prompts: `src/paperkit/agents.py`.
- Banned word lists: `src/paperkit/validators/language.py`.
- A new gate: a module with a `check(draft, ctx)` function, plus one line in `validators/__init__.py`.
- The tests run without a key, on a stand-in model: `python -m pytest -q` in the project folder.
