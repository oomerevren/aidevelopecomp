# Project: Megacorp OS Architectural Improvements

## Architecture
- `os/tools.py`: Low-level utilities for writing files, running commands, and applying patches.
- `os/llm.py`: Interaction with OpenRouter, API key failover, token cost estimation.
- `os/engine.py`: Orchestrates task execution flow (Planner -> Router -> Worker -> Consensus -> Critic -> Self-Heal).
- `os/db.py`: Database operations, models logging, usage logs, audit logging.

## Milestones
| # | Name | Scope | Dependencies | Status | Conv ID |
|---|---|---|---|---|---|
| 1 | Docker Sandboxing | Update `run_cmd` in `os/tools.py` to use Docker when available with mount of project dir, internet access, memory limit, timeout kill, fallback to host. | None | PLANNED | TBD |
| 2 | Intelligent Patching | Update `apply_patches` in `os/tools.py` to normalize newlines, fuzzy match using SequenceMatcher window, avoid blind appends. | None | PLANNED | TBD |
| 3 | Dynamic Cost Optimization | Limit worker counts dynamically based on priority/budget in `os/engine.py`. Downgrade models in `os/llm.py` dynamically if budget > 85% used or priority is P3. Prune long prompt contexts (>12k tokens) in `os/llm.py`. Escalate fix_generator model on retries. | None | PLANNED | TBD |
| 4 | E2E Testing & Audit | Run E2E test verification and Forensic Audit on all improvements. | M1, M2, M3 | PLANNED | TBD |

## Interface Contracts
### os/tools.py ↔ os/engine.py
- `run_cmd(pid, cmd, timeout=120, cwd=None)`: returns dict with keys `cmd`, `returncode`, `stdout`, `stderr`, and `sandboxed` (boolean indicator if it ran in Docker).
- `apply_patches(pid, patches)`: returns a list of dictionaries with status/error info. Failing patches must NOT write to files or cause syntax errors; they report failure instead.
- `chat` parameter adjustments in `os/llm.py` to support context and priority metadata (such as passing `project_id` to allow database checks).
