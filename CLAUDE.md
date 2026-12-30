<!-- Généré par .claude/maj_claude_md.py depuis .claude/regles_generiques.md et .claude/regles_projet.md : modifier ces sources, pas ce fichier. -->

# Approach & Token Efficiency

## Behavior & Verification
- Read existing files before writing. Do not re-read unless changed.
- Thorough in reasoning, concise in output.
- No sycophantic openers or closing fluff.
- No emojis or em-dashes.
- Do not guess APIs, versions, flags, commit SHAs, or package names. Verify by reading code or docs before asserting.

## CLI Tools & Targeted Reading
- Search: Always use `rg` and `fd` instead of `grep` and `find`.
- Structure: Use `tree -L 2 -I '.venv|venv|node_modules|target|__pycache__|.git'` to inspect directories.
- Structured data: Use `jq` or `yq` to query JSON/YAML files (`package.json`, `tsconfig.json`, etc.) instead of reading whole files.
- Targeted reads: Use `rg -n` and read only relevant line ranges. Skip files over 100KB unless explicitly required.

## Strict Exclusions (never read, search, or list)
- Python: `.venv/`, `venv/`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `*.egg-info/`
- JS/TS: `node_modules/`, `dist/`, `build/`, `.next/`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`
- Rust: `target/`, `Cargo.lock`

## Execution Conventions
- Python: Run directly via `.venv/bin/python` or `.venv/bin/pytest` without shell activation.
- Rust / JS: Prefer quiet flags (`cargo check -q`, `npm test -- --silent`) to reduce output logs on success.

## Running the program (ESSENTIAL)
- `lanceur.py` is the only entry point: the atelier (TUI), or `lanceur.py <entry> [options]` without it (entries: `src/controleurs/entrees.py`). No file in `src/` runs on its own (`tests/test_lanceur_dossiers.py` checks it).
- When running entries manually (chaine, homogeneise, equilibrage, tts), ALWAYS pass `--no-clipboard` (relance adds it itself; manabase never copies). Without it, xclip stays alive holding the output pipe and the command never returns.

## Data flow
- `originaux/` (raw Moxfield exports, input) -> entry `chaine` [manabase -> equilibrage -> manabase again if cards changed -> homogeneise] -> `decklist/<deck>.txt` (reference list) -> vault -> `vault/`. The steps run in one process, chained by `src/controleurs/deck.py`.
- Models (`src/*.py`) compute; controllers (`src/controleurs/`) chain the steps and are, once the refactor is over, the only code that reads or writes files, uses the network or the clipboard. The manabase only does the mana base: it writes `rapports/` and nothing else. The chain rewrites `decklist/`, the clipboard and the vault; to only produce reports in `rapports/`, pass `--no-homogeneise --no-vault --no-clipboard`.
- `decklist/`, `originaux/`, `config/`, `rapports/`, `vault/`, `scryfall_data/` are gitignored user data: never assume git can restore them.

## Known pitfalls
- `config/sets_config.json` (sets, prints) and `config/choix_cartes.json` (card choices: `terrains_bannis`, core, exclusions, floors) hold the user's preferences. An invalid JSON stops the scripts on purpose: never "fix" it by rewriting defaults.
- Card tables (FORCED_PRINTS, LAND_NAMES...) are keyed by the Scryfall name: use `oracle_key()`, never the decklist name (Barrow-Downs -> bojuka bog).
- Decklist lines are read by `scryfall_bulk.LINE_RE` only; do not add another parser.

## Code changes
- Investigate first: read the code or reproduce the problem before stating a root cause or a fix.
- Fail fast: no silent fallback and no broad `except` that hides an error; an unexpected state stops the script with a clear message (as for an invalid `config/*.json`).
- Comments explain why (what triggers the case, what it prevents), never restate the code.
- A special case for a named card (exception, table entry, rule-breaking card) gets a comment `# [[Cartes/<note name>]] : why` right above it (several cards: `[[Cartes/A]] ; [[Cartes/B]]`). The note name is the Scryfall name as written in `vault/Cartes/` (`//` becomes `--`). The `doc` entry (run by the CI) copies these links into `Projet/Code/<module>.md` and the vault (`controleurs/vault.py`) into the card note; a link to an unknown card stops the vault and fails `tests/test_vault.py`.
- This file holds guidance for working on the code. How to use the tools belongs in `README.md`.

## Checks
- Tests: run them after any change in `src/`, with both interpreters (offline): `.venv/bin/python -m unittest discover -s tests -t tests` (the project venv), then `env -u VIRTUAL_ENV /usr/bin/python3 -m unittest discover -s tests -t tests` (system Python, without the venv packages: checks that `src/` needs only the standard library). Sessions started from the editor have `VIRTUAL_ENV` set, so a bare `python3` is the venv Python. Also run `.venv/bin/ruff check --ignore-noqa src lanceur.py tests` (blocking in CI: fix every warning in the code you touched; `# noqa` is forbidden and has no effect, an exception goes in `per-file-ignores` of `ruff.toml` with its reason), then `.venv/bin/ruff format src lanceur.py tests` (blocking in CI as `ruff format --check`), `.venv/bin/mypy` (blocking in CI; checks the annotated modules listed in `mypy.ini`, an annotated module enters its `files` and leaves the ANN pattern of `ruff.toml`) and the coverage: `.venv/bin/coverage run -m unittest discover -s tests -t tests`, then `.venv/bin/coverage report` (`.coveragerc` sets the threshold, 75 % with branches; below it, CI fails: add behavior tests, never filler).
- Before reporting a behavior change on decks, compare outputs written to `<main folder>/.claude/chantiers/tmp/<session>/` (`--sortie`, `--vault`), not the user's files.
- Never commit if the tests fail on the content being committed (staged snapshot, e.g. `git checkout-index -a --prefix=<main folder>/.claude/chantiers/tmp/<session>/<snapshot>/`): refuse the commit, even when asked, report the failing tests and fix them first.

## Worktrees (ESSENTIAL)
- The main folder of the repository stays on `main`: the user runs the stable app there. Never switch its branch or edit tracked files there. Only the TODO session updates it, by fast-forward (`git merge --ff-only origin/main`) after a merge into `main`, and only if its tree is clean.
- Each agent works in its own worktree, one branch per chantier: Agent principal in `.claude/chantiers/agent-principal`, Utilitaire in `.claude/chantiers/utilitaire` (`git worktree add <path> <branch>`). The worktree stays between chantiers.
- The launcher only runs with `.venv` at the root of its tree: in a worktree, link the main folder's one (`ln -s <main folder>/.venv <worktree>/.venv`).
- The user's data (`decklist/`, `config/`, `vault/`...) exists only in the main folder: read it by explicit path, never write into it.
- Temporary files (snapshots, measures, outputs, diffs to review) go to `.claude/chantiers/tmp/<session>/` of the main folder (gitignored), not the scratchpad: `/tmp` holds only 2.7 GB. Each session uses its own subfolder (`todo`, `agent-principal`, `utilitaire`) and deletes its snapshots after use. That folder is inside the main repository: run `git init -q` in each tree or snapshot placed there before running anything in it, or a git command run inside it (the vault runs `git -C <tree> fetch origin doc`) reaches the main folder's `.git`, and `git archive` there yields only an empty subfolder.

## Subagents
- One subagent at a time is always allowed, without asking first. Never more than one at once.
- That subagent may run its work in parallel (threads, processes, concurrent commands) to finish faster. Size it to this PC: read `nproc` and free memory first, stay below them, and leave room for the user's session.

## Chantiers in progress (ESSENTIAL)
- Before changing any code or project file, list `.claude/chantiers/`. If an active chantier there touches the same files, do not edit them in parallel: tell the user and wait.
- Never delete `.claude/chantiers/TODO.md`. When asked to start work on a task listed there, remove that entry from `TODO.md`, create its dedicated `.claude/chantiers/<short-name>.md` file, and follow the chantier workflow below.
- Before starting a chantier, create `.claude/chantiers/<short-name>.md`: start date, problem, files touched, plan, status checklist. Keep the status up to date.
- Commit only your own changes (stage your hunks with `git apply --cached` if another agent has uncommitted edits in the same file). Once the work is finished and committed, delete the chantier file.

## Session roles (ESSENTIAL)
The user runs several Claude sessions on this project, each named after its role. A session that does not know its role asks the user before changing anything. Sessions reach each other by name (`ListAgents`, then `SendMessage`).
- **TODO**: owns `.claude/chantiers/TODO.md` and keeps the chantiers running smoothly. It decides when an obstacle, a conflict between sessions or a priority question comes up; the other sessions apply its decision. It also reviews and integrates: before asking the user to approve a commit, the other sessions send it the staged diff (`git diff --cached`); it checks the project rules (tests on the staged snapshot, ruff check, ruff format, mypy and coverage threshold, `[[Cartes/...]]` comments, no HTML/CSS/JS in code strings, only the session's own files staged) and gives the user its opinion. The user still approves every commit. It tracks branches until they are merged into `main` and lifts TODO dependencies once they are. It never edits code.
- **Agent principal**: large changes, overhauls and refactors. When it needs to widen its scope or plan side tasks, it does not add them to the TODO itself: it notifies the TODO session, which adds them according to relevance and priority.
- **Utilitaire**: side tasks and small projects that do not conflict with the chantiers in progress. It may work in parallel with Agent principal but never has priority over it: if they meet on a file, Utilitaire stops and waits until Agent principal's work on that file is finished (committed), then resumes.

## End of session
- When the user writes "Agent, terminé.": reply with a summary of the work done in the session (changes, commits, tests, what is left open, chantier files still present). Close any chantier of yours that is finished and committed. Claude cannot run `/compact` or end the session itself: finish the summary by asking the user to type `/compact`, then `/exit`.
- How to address the user on a given PC lives in `.claude/rules/*.local.md` (gitignored, local only).
