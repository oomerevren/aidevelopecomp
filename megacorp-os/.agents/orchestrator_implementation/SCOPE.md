# Scope: Megacorp OS Architectural Improvements Implementation Track

## Architecture
- `os/tools.py`: Low-level utilities (`run_cmd`, `apply_patches`).
- `os/llm.py`: LLM API calls, token estimation, cost limits, fallbacks.
- `os/engine.py`: Task pipeline execution (Agent coordination, budgets).
- `os/db.py`: Logging and database operations.

## Milestones
| # | Name | Scope | Dependencies | Status | Conv ID |
|---|---|---|---|---|---|
| 1 | Docker Sandboxing | Update `run_cmd` in `os/tools.py` to use Docker when available with mount of project dir, internet access, memory limit, timeout kill, fallback to host. | None | IN_PROGRESS | 088087f8-9da9-4d67-a6e2-bf27f42d4ae0 |
| 2 | Intelligent Patching | Update `apply_patches` in `os/tools.py` to normalize newlines, fuzzy match using SequenceMatcher window, avoid blind appends. | None | PLANNED | TBD |
| 3 | Dynamic Cost Optimization | Limit worker counts dynamically based on priority/budget in `os/engine.py`. Downgrade models in `os/llm.py` dynamically if budget > 85% used or priority is P3. Prune long prompt contexts (>12k tokens) in `os/llm.py`. Escalate fix_generator model on retries. | None | PLANNED | TBD |
| 4 | E2E Testing & Audit | Verify all the above with full E2E test suite (once TEST_READY.md is published) and Forensic Audit. | 1, 2, 3 | PLANNED | TBD |

## Interface Contracts
### os/tools.py ↔ os/engine.py
- `run_cmd(pid, cmd, timeout=120, cwd=None)`: returns dict with keys `cmd`, `returncode`, `stdout`, `stderr`, and `sandboxed` (boolean indicator if it ran in Docker).
- `apply_patches(pid, patches)`: returns a list of dictionaries with status/error info. Failing patches must NOT write to files or cause syntax errors; they report failure instead.
- `chat` parameter adjustments in `os/llm.py` to support context and priority metadata (such as passing `project_id` to allow database checks).
