# Installing the harness documentation

The original 2026-11-23 harness packaging design described two archive forms;
this page does not claim newly generated or tested archives:

- **Integrated project:** unpacks as `factoryprep/` with existing v0.1.0 source code, profiles, tests, examples and the full documentation.
- **Docs-only overlay:** unpacks as `factoryprep/` with `AGENTS.md`, `ARCHITECTURE.md`, `docs/`, and `scripts/check_docs.py`; copy these into an existing FactoryPrep v0.1.0 checkout. Existing code/config/test files remain untouched.

Start with `AGENTS.md`, then `docs/index.md` and `docs/progress/CURRENT_STATE.md`. The package does not contain the original factory manual or raw production data.

## Check after unzipping

```bash
uv sync --extra dev
uv run python scripts/check_docs.py
uv run pytest -q
```

The current checkout includes tracked `uv.lock`. Use `uv sync --extra dev` for
the development environment. With dependencies already installed, offline checks
can use `uv run --offline ...`; set a workspace-local `UV_CACHE_DIR` where needed.
The old archive layout does not imply an updated EXE or artifact release.

The docs checker compares both profile directories and requires runbook coverage.
Current source has eleven profiles including FAGL, not the original ten. A
docs-only overlay is not a source/config migration; use matching code, profiles
and docs from the same checkout. The checker does not certify business accuracy.
