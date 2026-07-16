# Scope: Milestone 1 - Docker Sandboxing

## Architecture
- `os/tools.py` provides the `run_cmd` utility used to execute terminal commands on behalf of agents.
- Docker will be used to execute these commands in a sandboxed container when Docker is available.
- If Docker is not available or if execution fails, the command execution falls back to the host system.

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| 1 | Docker Sandboxing Analysis | Explorer analyzes codebase and suggests sandboxing design | none | PLANNED |
| 2 | Docker Sandboxing Implementation | Worker implements Docker sandboxing in tools.py | M1 | PLANNED |
| 3 | Verification & Correctness | Reviewers verify correctness of Docker sandboxing | M2 | PLANNED |
| 4 | Robustness & Stress Testing | Challengers stress test sandboxing and limits | M3 | PLANNED |
| 5 | Integrity Audit | Auditor runs forensics check for any cheating | M4 | PLANNED |

## Interface Contracts
### `os/tools.py` ↔ Calling Modules
- Function signature: `run_cmd(pid, cmd, timeout=120, cwd=None)`
- Input: `pid` (str) - project ID, `cmd` (str) - command to run, `timeout` (int) - timeout in seconds, `cwd` (str, optional) - working directory.
- Output: `dict` with keys:
  - `cmd` (str): original command
  - `returncode` (int): execution exit code
  - `stdout` (str): stdout output (truncated if long)
  - `stderr` (str): stderr output (truncated if long)
  - `sandboxed` (bool): `True` if executed inside Docker container, `False` if host fallback.
