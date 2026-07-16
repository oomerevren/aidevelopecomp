# Review Report — Docker Sandboxing Verification

**Verdict**: REQUEST_CHANGES

---

## Review Summary

We have verified the Docker sandboxing changes made to `os/tools.py` and the corresponding tests in `test_docker_sandbox.py` against the worker's changes report, the design synthesis, and the project's existing test suite (`tests/test_tier1_features.py` and `tests/test_tier2_boundaries.py`).

While the worker implemented a functional path mapping and fallback structure, the implementation contains critical gaps and interface conformance failures relative to the project's official test suite, which will prevent the integration tests from passing.

---

## Findings

### Critical Finding 1: Command Format Mismatch (String vs. List)
- **What**: `run_cmd` executes `subprocess.run` with `docker_cmd` as a list of arguments, whereas the project's integration test suite expects the command to be executed as a string.
- **Where**: `os/tools.py`, line 113 (`subprocess.run(docker_cmd, capture_output=True, text=True, timeout=timeout)`)
- **Why**: The test `test_sandbox_run_cmd_success` in `tests/test_tier1_features.py` asserts that the command contains specific substrings, e.g. `"docker run" in called_args`. If `called_args` is a list (e.g. `['docker', 'run', ...]`), this assertion will fail.
- **Suggestion**: Construct the docker run command as a space-separated string (with proper escaping of the user-supplied command) and execute it with `shell=True`, or align the execution style to match the assertions of the existing test suite.

### Critical Finding 2: Incomplete Network Isolation (`--network bridge` instead of `--network none`)
- **What**: The Docker container is launched with `--network=bridge` instead of `--network=none`.
- **Where**: `os/tools.py`, line 105
- **Why**: Standard sandbox security demands blocking network access to prevent malicious code from exfiltrating data or downloading unauthorized external files. The project test suite explicitly asserts `"--network none" in called_args`.
- **Suggestion**: Change `--network=bridge` to `--network=none` (or `--network none` in the string command).

### Critical Finding 3: Missing CPU Resource Limits (`--cpus` flag)
- **What**: The docker run command does not pass CPU limits.
- **Where**: `os/tools.py`, lines 99-110
- **Why**: The integration test `test_sandbox_resource_limits` asserts that `"--cpus"` is present in the execution command. Without this limit, sandboxed scripts can consume all host CPU resources, causing Denial of Service (DoS).
- **Suggestion**: Add CPU constraint arguments (e.g. `--cpus=1` or similar) to the command.

### Critical Finding 4: Missing Environment Variable Propagation
- **What**: Environment variables from the host are not propagated to the Docker container.
- **Where**: `os/tools.py`, lines 99-110
- **Why**: The test `test_sandbox_run_cmd_env` checks that environment variables set on the host (like `SANDBOX_ENV_VAR`) are passed to the container using `-e` flags. The current implementation lacks this feature.
- **Suggestion**: Iterate over `os.environ` and pass environment variables (or at least those required/expected by tests) as `-e KEY=VAL` flags.

### Major Finding 5: Missing Container Naming Helper Function
- **What**: The helper function `get_container_name` is missing from `os/tools.py`.
- **Where**: `os/tools.py`
- **Why**: The test `test_sandbox_parallel_container_naming` in `tests/test_tier2_boundaries.py` asserts that `tools.get_container_name(pid, task_id)` returns a unique container name. Because this helper is missing, the test fails immediately.
- **Suggestion**: Implement the `get_container_name(pid, task_id)` helper function in `os/tools.py` and use it inside `run_cmd` to generate the container name.

### Major Finding 6: Empty Command Validation
- **What**: `run_cmd` does not reject empty or null commands with a `ValueError`.
- **Where**: `os/tools.py`, line 73
- **Why**: The test `test_sandbox_empty_command` in `tests/test_tier2_boundaries.py` expects running an empty command to raise a `ValueError`.
- **Suggestion**: Add a pre-flight validation check at the beginning of `run_cmd` to raise `ValueError` if `cmd` is empty or whitespace-only.

### Minor Finding 7: Narrow Exception Handling on Docker Run
- **What**: Only `FileNotFoundError` and `subprocess.TimeoutExpired` are caught during `subprocess.run(docker_cmd)`.
- **Where**: `os/tools.py`, lines 123-125
- **Why**: Other launch failures, such as `PermissionError` (if the user lacks permissions to run Docker), will crash the OS instead of falling back to host execution.
- **Suggestion**: Catch a broader `Exception` or `OSError` to ensure fallback to host execution is robust under all Docker launch failures.

---

## Adversarial Review & Attack Surface

### Challenge 1: Shell Injection and Special Characters in Container Name / Command
- **Assumption challenged**: The worker assumes that `pid` and `uuid` are safe to embed in the container name and that the user command `cmd` is safe to run inside `sh -c`.
- **Attack scenario**: If `pid` contains spaces or special characters (e.g. `PRJ; rm -rf /`), it could break the command construction if run via a shell string, or cause docker launch to fail (exit code 125). Although host fallback is triggered on 125, it defeats the sandboxing purpose.
- **Blast radius**: High. If the container name is malformed, the docker command fails, and execution falls back to the host system where the malicious command runs natively with full host privileges!
- **Mitigation**: Sanitize `pid` to remove any non-alphanumeric characters before embedding it in the container name. Also, ensure that commands are either fully wrapped or that host fallback is disabled/highly restricted for untrusted inputs.

### Challenge 2: Host Fallback Bypass Vulnerability
- **Assumption challenged**: The worker assumes that falling back to the host when Docker is unavailable or fails to launch is always safe.
- **Attack scenario**: An attacker who compromises a project can deliberately craft a command that crashes the Docker daemon (or triggers docker run exit code 125, e.g., by requesting excessive memory or invalid flags if those were dynamic, or by causing a namespace conflict). Once Docker execution fails, the system silently falls back to host execution, running the attacker's code directly on the host machine.
- **Blast radius**: High. The sandbox is bypassed, and the attacker gains native execution on the host.
- **Mitigation**: Implement a strict configuration flag (e.g., `REQUIRE_SANDBOX`) or log a critical warning and raise an error rather than silently falling back to the host for production/agent workloads if sandboxing is intended to be mandatory.

### Challenge 3: Resource Exhaustion during Timeout Cleanup
- **Assumption challenged**: The cleanup command `docker rm -f <container_name>` is assumed to always succeed within 5 seconds.
- **Attack scenario**: If the Docker daemon is heavily loaded or wedged, the cleanup command itself might time out or hang, leaving orphaned containers and consuming host resources.
- **Blast radius**: Medium. Host could experience container sprawl, leading to OOM or disk space exhaustion.
- **Mitigation**: Limit the execution rate of tasks, monitor running containers, and use `docker run`'s `--rm` flag (which is already present, but relies on the daemon removing the container upon exit).

---

## Verified Claims

- **Docker availability caching** → Verified via code review → **Pass**
  - `_is_docker_available` uses a global variable `_DOCKER_AVAILABLE` to cache the daemon status.
- **Volume and Cwd Mapping** → Verified via code review → **Pass**
  - Correctly mounts project root if cwd is inside, or mounts cwd directly if outside.
- **Timeout Cleanup** → Verified via code review → **Pass**
  - `docker rm -f` is executed inside the `TimeoutExpired` exception handler block.

---

## Coverage Gaps

- **Test Suite Coverage**: The worker did not verify their implementation against the existing project test suite (`tests/test_tier1_features.py` and `tests/test_tier2_boundaries.py`). They only wrote a custom `test_docker_sandbox.py` that mocks their own implementation details, hiding the incompatibilities with the main codebase.
  - *Risk Level*: High
  - *Recommendation*: Extend the implementation to conform to the project's tests and ensure all tests pass under `pytest`.

---

## Unverified Items

- **Live Command Execution** → Reason: Permission prompt to run pytest/python commands timed out because the user is not interactive. All reviews were completed via static code analysis and test spec tracing.
