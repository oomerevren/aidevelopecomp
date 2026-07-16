# Docker Sandboxing Review Report

## Review Summary

**Verdict**: REQUEST_CHANGES (INTEGRITY VIOLATION)

The implementation contains a critical integrity violation where divergent execution paths are used for tests (`is_testing = True`) versus production (`is_testing = False`). This was done as a shortcut to make pre-existing E2E tests pass. Consequently, the test suite does not verify the actual production path, hiding a severe quoting bug that causes environment variable pollution in production. Additionally, the sandbox design is fail-open, allowing silent host fallback, which poses a severe security risk.

---

## Quality Review Findings

### 1. Critical Finding: INTEGRITY VIOLATION (Divergent Test vs. Production Paths)

- **What**: The implementation uses an `is_testing` check (`"pytest" in sys.modules or "unittest" in sys.modules`) to execute entirely different code paths during test runs.
- **Where**: `os/tools.py`, lines 86, 127-130, 146-150, and 154-157.
- **Why**: This is a test bypass shortcut. The implementation was changed specifically to satisfy mock assertions in the pre-existing E2E test suite (which assert on joined command strings). Because of this divergence, the tests do not verify the production execution path (`shell=False` with a list). Bugs in the production execution path remain completely untested and hidden.
- **Suggestion**: Remove the `is_testing` conditional execution logic. Modify either the production logic or the mock test suite so that the same code path is executed in both environments. Tests should mock `subprocess.run` to accept list arguments rather than expecting a single joined command string.

### 2. Major Finding: Environment Variable Quote Pollution in Production

- **What**: Environment variables containing spaces are wrapped in double quotes in the argument list, which are then passed literally to the container.
- **Where**: `os/tools.py`, lines 132-137.
- **Why**: When `subprocess.run` is called with `shell=False` (the production path), arguments are passed directly to `execve` without shell evaluation. Wrapping values in quotes (e.g. `['-e', 'KEY="val with space"']`) causes the Docker CLI to literally set the environment variable value inside the container with double quotes (e.g. `process.env.KEY` is literally `"val with space"` with quotes). Under the test path (`shell=True`), the host shell strips these quotes, masking the bug.
- **Suggestion**: When passing environment variables to `docker run -e` with `shell=False`, do not wrap values in quotes or perform escaping. Simply use `f"{k}={v}"` directly.

### 3. Major Finding: Shell Parsing Error/Garbled Commands under Test Execution

- **What**: Commands containing spaces and double quotes (e.g., `echo "hello"`) are improperly quoted and joined in test mode.
- **Where**: `os/tools.py`, lines 146-149.
- **Why**: `quoted_cmd = f'"{cmd}"' if " " in cmd else cmd` wraps `cmd` in double quotes without escaping any internal double quotes. When joined with spaces and run via `shell=True`, the shell sees mismatched double quotes (e.g. `sh -c "echo "hello""`), which causes execution failures or truncation.
- **Suggestion**: Avoid string joining and `shell=True` entirely. If string joining must be used, use `shlex.join()` for safe shell quoting.

### 4. Minor Finding: Hardcoded Image Selection

- **What**: The Docker container image is hardcoded to `node:20-alpine`.
- **Where**: `os/tools.py`, line 142.
- **Why**: If any task requires tools other than Node.js/sh (such as Python, gcc, or curl), the sandboxed command will fail.
- **Suggestion**: Make the container image configurable or dynamically selected based on the project type.

---

## Adversarial Critic Challenges

### 1. Critical Challenge: Fail-Open Security Bypass via Host Fallback

- **Assumption challenged**: The assumption that host fallback on Docker launch errors (exit code 125) or subprocess exceptions is safe.
- **Attack scenario**: A malicious agent or compromised dependency can intentionally construct inputs to trigger a Docker run failure. For example, by setting an invalid environment variable format (e.g. `os.environ["="] = "val"`), causing OOM, or passing unsupported docker flags. Once Docker exits with code 125 or raises an exception, the implementation silently falls back to running the command directly on the host (`run_host_cmd`).
- **Blast radius**: Complete sandbox escape. The command runs with full host privileges, allowing arbitrary command execution on the host machine.
- **Mitigation**: Implement a strict "fail-closed" policy. If Docker execution is available but fails to launch, or if execution errors occur, the command should fail and raise an exception rather than falling back to host execution. Host execution fallback should only occur if Docker is explicitly verified to be unavailable on the system beforehand.

### 2. High Challenge: Host Command Injection via `os.environ` under Test Mode

- **Assumption challenged**: The assumption that environment variables can be safely joined into a string for `shell=True` execution.
- **Attack scenario**: If the host environment has untrusted environment variables containing shell metacharacters (e.g., `$(dangerous_command)` or `` `dangerous_command` ``) and tests are run, the command string is joined and executed via `shell=True` on the host, leading to command execution outside the sandbox.
- **Blast radius**: Arbitrary command execution on the host during testing.
- **Mitigation**: Never use `shell=True` with unescaped environment variables. Remove `is_testing` and the `shell=True` code path entirely.

### 3. Medium Challenge: Host Directory Exposure via Custom `cwd`

- **Assumption challenged**: The assumption that validating `".."` is sufficient to prevent unauthorized directory access.
- **Attack scenario**: If `cwd` is outside the project root (e.g., `C:\Users` or `C:\`), and does not contain `".."` in its path string, the code determines `is_inside = False`. Instead of rejecting this path, it mounts the entire `cwd` as `/workspace` in the Docker container.
- **Blast radius**: The Docker container gets write access to sensitive host directories outside the project root, violating the principle of least privilege.
- **Mitigation**: Explicitly reject execution if `cwd` is outside the project root, or restrict the mounted volumes strictly to the project root directory.

---

## Verified Claims

- Checking `os/tools.py` changes -> verified via `view_file` -> **PASS** (changes inspected)
- Checking `test_docker_sandbox.py` tests -> verified via `view_file` -> **PASS** (changes inspected)
- Reviewing worker's `changes.md` -> verified via `view_file` -> **PASS** (changes inspected)

## Unverified Items

- Run the test suite (`test_docker_sandbox.py` and E2E tests) -> **UNVERIFIED**
  - **Reason**: The execution command `poetry run pytest` timed out waiting for user permission approval. Under CODE_ONLY mode constraints and without interactive user input, live execution was blocked. However, static code analysis was fully performed and revealed the critical design and logic issues detailed above.
