# Repository Guidelines

## Project Purpose

This repository supports multidisciplinary research on Large Language Models in
healthcare using Revalida exams. The active work has two complementary goals:

- analyze the linguistic properties of Revalida questions; and
- evaluate the behavior, capabilities, and limitations of LLMs on medical tasks.

Treat the repository as scientific software. Preserve data provenance,
reproducibility, and methodological validity over generic engineering
preferences. Use `docs/project_context.md` for detailed research background when
the task requires it; keep routine work guided by this file.

## Active Scope and Repository Structure

- `data/pdfs-revalida/`: original exams and primary source of truth.
- `data/jsonl/`: mostly intermediate extraction and model-call artifacts.
- `data/csv-questions/`: principal structured question datasets used by
  experiments.
- `data/conllu/`: linguistically processed, derived representations.
- `data/questoes-selecionadas/` and thematic CSV files: task-specific or
  exploratory subsets, not canonical datasets.
- `notebooks/`: exploratory analysis, hypotheses, experiments, visualizations,
  and presentation of results.
- `scripts/`: focused, standalone data preparation or one-off research tasks.
- `src/`: central and reusable functionality. `llm_calls.py` abstracts LLM
  providers; `UD_pipeline.py` implements the linguistic processing pipeline.
- `docs/`: project context and supporting documentation.

Put code according to its role:

- exploration or results to inspect or present -> `notebooks/`;
- a focused, auxiliary, or intermediate task -> `scripts/`;
- reusable or structurally important behavior -> `src/`.

Move stable notebook logic into `src/` or `scripts/` when it becomes reusable.
Use the paths and filenames that actually exist in the repository; do not rename
legacy misspellings or reorganize data as an incidental cleanup.

## Out-of-Scope CIIA Content

Ignore every file or directory identified by `CIIA` or `ciia`, case-insensitively,
unless the user explicitly requests work on it. This includes, for example,
`notebooks/CIIA/` and `data/ciia/`.

During normal work, do not:

- inspect CIIA content to infer the active architecture or methodology;
- use it as an implementation reference;
- modify, refactor, integrate, test, or summarize it; or
- include it in repository-wide searches or analyses when an exclusion is
  practical.

Pre-existing changes under CIIA are unrelated user work and must remain
untouched.

## Scientific and Data Integrity

- Treat PDFs as the original evidence, CSV question files as primary structured
  data, JSONL files as mostly intermediate artifacts, and CoNLL-U files as
  derived linguistic data. Do not conflate these roles.
- Never overwrite original PDFs, canonical datasets, existing experimental
  outputs, or model responses unless the user explicitly requests that exact
  change.
- Prefer writing generated artifacts to a clearly designated output path. Do not
  duplicate large files or commit generated binaries without a stated need.
- Preserve Portuguese question text and dataset labels exactly unless an
  approved preprocessing step requires a transformation. Keep raw and
  transformed values distinguishable.
- Make transformations traceable: identify inputs, outputs, filters, and relevant
  parameters in code or experiment documentation.
- When implementing experiments, preserve enough metadata to reproduce them,
  including provider and model identifier, prompt version, relevant parameters,
  input dataset/version, and random seed when applicable.

## Methodological Decision Boundary

Do not silently decide anything that could change the research methodology,
data, results, comparability, or scientific interpretation. If the choice has
not already been made explicitly by the user or an authoritative project
specification, explain the decision and ask before implementing it.

This boundary includes:

- inclusion, exclusion, sampling, cleaning, normalization, or missing-data rules;
- changes to dataset schemas or transformations of question text;
- model, prompt, decoding parameter, parser, or pipeline choices;
- benchmark design, metrics, evaluation criteria, or statistical methods;
- medical, linguistic, or theoretical interpretations; and
- changes that could invalidate or alter existing experiments.

State uncertainty instead of presenting a plausible assumption as fact. When a
decision is needed, briefly describe the alternatives and their likely effects.
For low-risk implementation details that do not affect scientific results, use
the simplest convention already present in the repository and disclose any
material assumption in the final response.

## Autonomy and Safety

- For requests to explain, review, diagnose, or plan, inspect relevant material
  and report findings without changing files.
- For requests to implement, fix, or build, make the requested in-scope local
  changes and run safe, relevant validation without asking for routine approval.
- Ask before destructive actions, modifying research data or established
  outputs, adding or upgrading dependencies, external writes, or materially
  expanding the requested scope.
- Do not execute paid LLM calls, submit batch jobs, or invoke remote UDPipe or
  other external services unless the user explicitly authorizes that execution.
- Keep API keys in `.env`; never commit credentials, secrets, or sensitive model
  responses. Avoid printing secrets in logs or command output.
- Preserve unrelated working-tree changes. Inspect the current state before
  editing and never revert user changes unless explicitly requested.

## Python and Code Quality

Use Python 3, four-space indentation, UTF-8, and PEP 8 conventions:

- `snake_case` for modules, functions, and variables;
- `PascalCase` for classes;
- `UPPER_SNAKE_CASE` for constants;
- type hints for new or changed public functions; and
- `pathlib.Path` for filesystem paths in new code.

Prioritize clarity, then simplicity, organization, and reuse when it is actually
needed. Prefer descriptive names, direct control flow, and small cohesive units.
Avoid premature abstractions, unnecessary classes, speculative generalization,
excessive fragmentation into tiny functions, and design patterns without a
concrete benefit.

Match the surrounding language in comments and user-facing messages. Keep
Portuguese domain terminology intact. Add concise docstrings where behavior,
inputs, outputs, or scientific assumptions are not obvious.

## Testing and Validation

There is no build step or complete automated test suite. From the repository
root, the current safe baseline is:

```bash
python -m compileall src scripts
python src/UD_pipeline.py --help
```

For reusable behavior, add focused `pytest` tests under `tests/`, named
`test_<module>.py`, with tests named `test_<behavior>()`. Run relevant tests when
available:

```bash
pytest
```

Use small fixtures and temporary output paths. Unit tests must not call paid LLM
APIs, submit real batch jobs, invoke remote UDPipe, or overwrite repository data;
mock those boundaries. Do not run `scripts/select_pregnacy_questions.py` merely
as validation because it rewrites `data/questoes-selecionadas/output.csv`.

`requirements.txt` is currently empty and does not fully describe the runtime
dependencies. Do not assume a fresh environment can run the full pipeline.
Document and pin dependencies when the user approves adding them.

## Working Process and Definition of Done

Before changing code:

- inspect the relevant active files and current working-tree state;
- identify whether the task touches scientific methodology or data; and
- confirm any consequential ambiguity before implementation.

A change is complete when:

- it is placed in the correct directory and remains focused on the request;
- source data and unrelated work are preserved;
- relevant local checks pass, or unrun checks and blockers are clearly reported;
- external or paid services were not invoked without authorization; and
- the final response summarizes modified files, validation performed, and any
  methodological assumptions or remaining risks.
