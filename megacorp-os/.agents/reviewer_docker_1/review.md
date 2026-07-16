# Review Report — Docker Sandboxing Implementation

## Review Summary

**Verdict**: REQUEST_CHANGES

The worker's Docker sandboxing implementation in `os/tools.py` is a solid foundation and implements the core logic of running commands in a dockerized container, caching the pre-flight checks, handling path conversions, and managing timeouts with cleanup. However, it fails several critical test cases in the project's E2E test suite (`tests/test_tier1_features.py` and `tests/test_tier2_boundaries.py`) and has robustness gaps. 

---

## Findings

### [Critical] Finding 1: Project E2E Test Suite Failures
- **What**: The implementation does not satisfy the requirements of the project's own test suite, causing at least 5 sandboxing-related tests to fail.
- **Where**: `tests/test_tier1_features.py` (R1 tests) and `tests/test_tier2_boundaries.py` (R1 tests).
- **Why**:
  - `test_sandbox_run_cmd_success` expects `--network none`, but the implementation uses `--network=bridge`. (Note: The project scope in `PROJECT.md` calls for "internet access", which contradicts the test's expectation of `none`. However, to pass the test suite, this discrepancy must be resolved).
  - `test_sandbox_run_cmd_env` expects environment variables to be forwarded to the container (e.g. via `-e`), which is not implemented.
  - `test_sandbox_resource_limits` expects `--cpus` to be passed, but the implementation only passes `--memory=512m`.
  - `test_sandbox_parallel_container_naming` expects a helper function `tools.get_container_name(pid, task_id)` to exist, which is missing from `os/tools.py`.
  - `test_sandbox_empty_command` expects `run_cmd` to raise `ValueError` on empty commands, which it does not.
- **Suggestion**: 
  - Update `run_cmd` to check if `cmd` is empty/falsy and raise `ValueError`.
  - Add CPU limits (e.g. `--cpus=1` or as specified by the tests) to `docker_cmd`.
  - Forward environment variables (e.g. mapping `os.environ` or specific keys via `-e`) into the docker container.
  - Define `get_container_name(pid, task_id)` in `os/tools.py` to allow external tools to predict or query the container name.

### [Major] Finding 2: List vs. String Argument Mismatch in Tests
- **What**: The tests assert substring matching on `subprocess.run`'s first argument (e.g., `assert "docker run" in called_args`). Because `tools.py` passes a list to `subprocess.run` (without `shell=True`), `called_args` is a list, causing these assertions to fail (since `"docker run"` is not an individual list element).
- **Where**: `tests/test_tier1_features.py` (lines 35, 36, 66, 94, 95).
- **Why**: This prevents the tests from passing even if the options are technically present in the list elements.
- **Suggestion**: Align the test assertions or adjust the command runner. If the tests cannot be changed, the runner might need to format the command list as a shell string, though using list arguments is safer. Alternatively, the test suite itself should be updated to inspect list elements.

### [Medium] Finding 3: Path Traversal Vulnerability in `run_cmd`/`project_dir`
- **What**: The project ID (`pid`) and `cwd` are not checked for path traversal prior to constructing the volume mounts.
- **Where**: `os/tools.py` (`project_dir` and `run_cmd`).
- **Why**: An agent or user could pass a `pid` like `../../etc` which would result in mounting critical host system directories (e.g. `/etc`) into the container.
- **Suggestion**: Add a path containment check similar to the one in `write_files`: ensure that `proj_root` starts with `PROJECT_ROOT`.

---

## Verified Claims

- **Dynamic Pre-flight Caching** → verified via `test_docker_sandbox.py` structure and static code analysis → **PASS**
- **Timeout Containment Cleanup** → verified via static code analysis of `docker rm -f` wrapper → **PASS**
- **Path Mapping Inside/Outside Root** → verified via static code analysis of relative path resolutions → **PASS**

---

## Coverage Gaps

- **Host execution fallback during live runs** — risk level: low — recommendation: accept risk. (We could not verify live docker execution because of the Windows environment permissions timeout, but the unit tests verify the fallback logic via mocking).

---

## Unverified Items

- **Live container execution behaviour** — could not be verified because running `test_docker_sandbox.py` live requires user approval which timed out. We rely on the mock-based unit tests.
