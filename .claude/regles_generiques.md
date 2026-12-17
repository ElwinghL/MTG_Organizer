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
