## Running scripts (ESSENTIAL)
- When running the project scripts manually (chaine.py, homogeneise_sets.py, equilibrage.py, tts.py), ALWAYS pass `--no-clipboard` (relance_tous.py adds it itself; manabase.py never copies). Without it, xclip stays alive holding the output pipe and the command never returns.

## Data flow
- `originaux/` (raw Moxfield exports, input) -> `chaine.py` [`manabase.py` -> `equilibrage` -> `manabase.py` again if cards changed -> `homogeneise_sets.py`] -> `decklist/<deck>.txt` (reference list) -> `vault_obsidian.py` -> `vault/`.
- `manabase.py` only does the mana base: it writes `rapports/` and nothing else. `chaine.py` chains the steps and rewrites `decklist/`, the clipboard and the vault; to only produce reports in `rapports/`, pass `--no-homogeneise --no-vault --no-clipboard`.
- `decklist/`, `originaux/`, `config/`, `rapports/`, `vault/`, `scryfall_data/` are gitignored user data: never assume git can restore them.

## Known pitfalls
- `config/sets_config.json` (sets, prints) and `config/choix_cartes.json` (card choices: `terrains_bannis`, core, exclusions, floors) hold the user's preferences. An invalid JSON stops the scripts on purpose: never "fix" it by rewriting defaults.
- Card tables (FORCED_PRINTS, LAND_NAMES...) are keyed by the Scryfall name: use `oracle_key()`, never the decklist name (Barrow-Downs -> bojuka bog).
- Decklist lines are read by `scryfall_bulk.LINE_RE` only; do not add another parser.

## Code changes
- Investigate first: read the code or reproduce the problem before stating a root cause or a fix.
- Fail fast: no silent fallback and no broad `except` that hides an error; an unexpected state stops the script with a clear message (as for an invalid `config/*.json`).
- Comments explain why (what triggers the case, what it prevents), never restate the code.
- A special case for a named card (exception, table entry, rule-breaking card) gets a comment `# [[Cartes/<note name>]] : why` right above it (several cards: `[[Cartes/A]] ; [[Cartes/B]]`). The note name is the Scryfall name as written in `vault/Cartes/` (`//` becomes `--`). `vault_obsidian.py` copies these links into `Code/<module>.md` and the card note; a link to an unknown card stops the vault and fails `tests/test_vault.py`.
- This file holds guidance for working on the code. How to use the tools belongs in `README.md`.

## Checks
- Tests: `python3 -m unittest discover -s tests -t tests` (stdlib only, offline). Run them after any change in `src/`. Also run `.venv/bin/python -m pyflakes src lanceur.py tests` and fix what it reports in the code you touched.
- Before reporting a behavior change on decks, compare outputs written to the scratchpad (`--sortie`, `--vault`), not the user's files.
- Never commit if the tests fail on the content being committed (staged snapshot, e.g. `git checkout-index -a --prefix=<scratch>/`): refuse the commit, even when asked, report the failing tests and fix them first.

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
- **TODO**: owns `.claude/chantiers/TODO.md` and keeps the chantiers running smoothly. It decides when an obstacle, a conflict between sessions or a priority question comes up; the other sessions apply its decision.
- **Agent principal**: large changes, overhauls and refactors. When it needs to widen its scope or plan side tasks, it does not add them to the TODO itself: it notifies the TODO session, which adds them according to relevance and priority.
- **Utilitaire**: side tasks and small projects that do not conflict with the chantiers in progress. It may work in parallel with Agent principal but never has priority over it: if they meet on a file, Utilitaire stops and waits until Agent principal's work on that file is finished (committed), then resumes.

## End of session
- When the user writes "Agent, terminé.": reply with a summary of the work done in the session (changes, commits, tests, what is left open, chantier files still present). Close any chantier of yours that is finished and committed. Claude cannot run `/compact` or end the session itself: finish the summary by asking the user to type `/compact`, then `/exit`.
- How to address the user on a given PC lives in `.claude/rules/*.local.md` (gitignored, local only).
