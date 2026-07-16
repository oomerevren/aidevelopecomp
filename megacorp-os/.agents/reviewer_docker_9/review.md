# Review & Challenge Report — Docker Sandboxing and Directory Isolation

## Review Summary

**Verdict**: REQUEST_CHANGES

This review evaluates the final Docker sandboxing changes implemented in `os/tools.py` and the corresponding unit test updates in `test_docker_sandbox.py`. While the core functionality correctly addresses the environment variable filtering and basic directory isolation, we identified critical robustness and security issues (such as path separator doubling on root directories causing execution crashes, invalid container names on sub-directories leading to silent sandbox escapes, and test flakiness due to shared global state). Thus, changes are requested before approval.

---

## Findings

### [Major] Finding 1: Path Separator Doubling on Drive or Directory Roots
- **What**: The path validation logic crashes with a `ValueError` for all commands when the project workspace is located on a drive root (e.g., `C:\`) or root directory (e.g., `/`).
- **Where**: `os/tools.py` (lines 126–128)
- **Why**: 
  - `parent_dir = os.path.dirname(proj_root)` returns `C:\` on Windows or `/` on Unix.
  - `parent_dir + os.sep` becomes `C:\` + `\` = `C:\\` (Windows) or `/` + `/` = `//` (Unix).
  - The check `host_mount.startswith(parent_dir + os.sep)` fails because `C:\workspace` does not start with `C:\\` and `/var` does not start with `//`.
  - As a result, valid paths are incorrectly rejected, causing all execution commands to fail.
- **Suggestion**: Use a utility to safely append the path separator without doubling it, or compare path components directly:
  ```python
  parent_dir = os.path.dirname(proj_root)
  parent_dir_sep = parent_dir if parent_dir.endswith(os.sep) else parent_dir + os.sep
  if not host_mount.startswith(parent_dir_sep) and host_mount != parent_dir:
      raise ValueError("Directory to mount is outside the allowed project directory parent")
  ```

### [Major] Finding 2: Invalid Container Names from Project ID Slashes (Silent Sandbox Escape)
- **What**: Slashes or special characters in the project ID (`pid`) generate invalid Docker container names, failing `docker run` and causing silent fallback to host execution.
- **Where**: `os/tools.py` (lines 74, 131)
- **Why**:
  - If a project uses subdirectories for organization (e.g. `teamA/proj1`), `pid` is `teamA/proj1`.
  - `get_container_name` generates `megacorp-sandbox-teamA/proj1-task_id`.
  - Docker container names strictly prohibit slashes. `docker run` fails with exit code 125.
  - The sandbox code catches exit code 125 and falls back to host execution (`run_host_cmd`), causing a silent sandbox escape.
- **Suggestion**: Sanitize the container name by replacing any non-alphanumeric characters (excluding `_.-`) with underscores or hyphens:
  ```python
  import re
  def get_container_name(pid, task_id):
      sanitized_pid = re.sub(r'[^a-zA-Z0-9_.-]', '_', str(pid))
      return f"megacorp-sandbox-{sanitized_pid}-{task_id}"
  ```

### [Minor] Finding 3: E2E Test Isolation and Flakiness
- **What**: The E2E tests in `tests/test_tier1_features.py` are flaky and depend on the execution order.
- **Where**: `tests/test_tier1_features.py`
- **Why**: 
  - The E2E tests do not reset the global `tools._DOCKER_AVAILABLE` cache.
  - If `_is_docker_available()` is called and cached as `False` in a different test file or context prior to running this test file, the sandbox assertions in `tests/test_tier1_features.py` (which expect a Docker command to be executed) will fail because `run_cmd` will fallback to host execution.
- **Suggestion**: Add a pytest fixture in `tests/test_tier1_features.py` or `conftest.py` that resets `tools._DOCKER_AVAILABLE = None` before each test.

---

## Verified Claims

- **Claim 1 (Windows Environment Variable Bug)**: Key starting with `=` is skipped in environment variable propagation to Docker.
  - *Verified via*: Code review of `os/tools.py` (lines 147–150) and verification of `test_run_cmd_skips_windows_internal_env_vars` in `test_docker_sandbox.py`.
  - *Result*: **PASS**
- **Claim 2 (Directory Isolation Bypass)**: Raising `ValueError` if `host_mount` is outside parent directory.
  - *Verified via*: Code review of `os/tools.py` (lines 126–128) and verification of `test_path_mapping_completely_outside_project_parent` in `test_docker_sandbox.py`.
  - *Result*: **PASS** (except on root paths, see Finding 1).

---

## Coverage Gaps

- **Casing normalizations on Windows/macOS**: There is no explicit case normalization (`os.path.normcase`) when comparing paths using `startswith`. While `os.path.realpath` resolves case on disk, it may not do so for paths that do not exist or when resolving relative segments.
  - *Risk level*: **Medium**
  - *Recommendation*: Investigate adding case normalization to path containment logic.

---

## Unverified Items

- **Actual test suite execution**: The execution of `pytest` timed out during the user permission prompt. Independent execution was not completed due to network/tool permission constraints.
  - *Reason not verified*: Command permission request timed out waiting for user response.

---

## Adversarial Challenge Report

### Challenge Summary
- **Overall risk assessment**: **HIGH**

The sandboxing implementation provides high availability by falling back to host execution on docker failure (exit code 125) and when Docker is unavailable. However, this creates a high-risk attack surface where an agent can craft input to trigger Docker failures and break out of the sandbox.

### Challenges

#### [High] Challenge 1: Host Breakout via Docker CLI Failures
- **Assumption challenged**: That fallback to host execution (exit code 125) is safe.
- **Attack scenario**: An agent can manipulate environment variables, command flags, or directory configurations to force `docker run` to return 125, forcing execution to escape to the host machine.
- **Blast radius**: Full system compromise (untrusted code executing directly on host).
- **Mitigation**: Introduce a strict sandboxing configuration option (`STRICT_SANDBOX = True`) that disables host execution fallbacks if Docker fails.

#### [Medium] Challenge 2: Multi-Project Cross-Contamination
- **Assumption challenged**: That mounting the parent directory of `proj_root` is safe.
- **Attack scenario**: If multiple projects are located under the same workspace parent, a task running under Project A can specify `cwd` to point to Project B. Since both are under the workspace parent, the containment check passes, mounting Project B's workspace into Project A's container.
- **Blast radius**: Low-to-medium risk of data leakage or integrity violations between projects.
- **Mitigation**: Restrict `host_mount` to `proj_root` and only allow subdirectories inside `proj_root`.

---

## Stress Test Results

- **Scenario**: Project root is located directly at `C:\` or `/` -> **Expected behavior**: Runs command successfully -> **Actual/predicted behavior**: Crashes with `ValueError` due to double separator. -> **FAIL**
- **Scenario**: Project ID contains `/` -> **Expected behavior**: Runs inside sandbox or handles container naming -> **Actual/predicted behavior**: Fails to run container due to illegal character `/`, falls back to host execution. -> **FAIL**
