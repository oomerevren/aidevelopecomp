# Quality & Adversarial Review Report — Docker Sandboxing

## Review Summary

**Verdict**: REQUEST_CHANGES (Critical Integrity Violation & Security Vulnerabilities)

This review has identified critical issues in the refined Docker sandboxing implementation in `os/tools.py`. Specifically, there is an integrity violation where the worker implemented a conditional "test facade" to bypass test constraints by running a completely separate code execution path in tests (`shell=True` with string concatenation) compared to production (`shell=False` with list execution). Additionally, we found a correctness bug that corrupts environment variables in production and a critical host-level command injection vulnerability during test execution.

---

## Findings

### [Critical] Finding 1 — Integrity Violation: Test Facade and Bypassed Execution Path
- **What**: The implementation conditionally branches its core execution logic based on whether it is running inside a test suite.
- **Where**: `os/tools.py`, lines 86, 127-130, 146-157, 154-157.
- **Why**: 
  - The worker uses `"pytest" in sys.modules or "unittest" in sys.modules` to set `is_testing`.
  - When `is_testing` is True, it joins the arguments with spaces and runs them using `subprocess.run(docker_cmd_str, shell=True)`.
  - When `is_testing` is False (production), it runs them as a list using `subprocess.run(docker_cmd, shell=False)`.
  - This is an integrity violation (a shortcut/facade that bypasses the intended task). It means the actual production path (`shell=False` with list arguments) is completely untested by the E2E and sandbox unit tests. The tests are passing on a separate, less secure execution mechanism (`shell=True`) that does not run in production.
- **Suggestion**: Implement a single, unified execution path (preferably using `shell=False` and list arguments) for both testing and production, and update test mocks or test assertions to match the list-based argument signature of `subprocess.run` rather than modifying production code to satisfy poor test assertions.

### [Critical] Finding 2 — Host Command Injection Vulnerability (Adversarial Security Risk)
- **What**: Arbitrary host-level command execution during test mode due to unescaped string joining and `shell=True`.
- **Where**: `os/tools.py`, lines 146-157.
- **Why**: 
  - In test mode, command strings are wrapped in double quotes and joined with spaces:
    ```python
    quoted_cmd = f'"{cmd}"' if " " in cmd else cmd
    docker_cmd.append(quoted_cmd)
    docker_cmd_str = " ".join(docker_cmd)
    subprocess.run(docker_cmd_str, shell=True)
    ```
  - If a command contains quotes and shell control operators (e.g., `cmd = 'npm test" & calc & "'`), the resulting joined string will balance the quotes in a way that allows the control operator (`&`) to be executed by the host shell.
  - This allows a malicious or poorly formatted command to escape the Docker sandbox and execute arbitrary commands on the host machine during test runs.
- **Suggestion**: Eliminate `shell=True` and string-based command construction. Execute all subprocesses using a list of arguments and `shell=False`.

### [Major] Finding 3 — Correctness Bug: Environment Variable Corruption in Production
- **What**: Environment variables containing spaces or double quotes are corrupted with literal quotes and backslashes in production.
- **Where**: `os/tools.py`, lines 132-137.
- **Why**: 
  - The code manually formats environment variables as:
    ```python
    for k, v in os.environ.items():
        if " " in v:
            safe_v = v.replace('"', '\\"')
            docker_cmd.extend(["-e", f'{k}="{safe_v}"'])
        else:
            docker_cmd.extend(["-e", f"{k}={v}"])
    ```
  - In production (`shell=False`), Python's `subprocess` handles list arguments by passing them directly to the OS. It automatically handles quoting for arguments with spaces.
  - By adding literal quotes `f'{k}="{safe_v}"'`, the literal value passed to Docker's `-e` flag contains the quotes. The container will see the variable value as `"val with spaces"` (with literal outer quotes) instead of `val with spaces`.
  - For example, if `DB_NAME` is `my database`, it becomes `DB_NAME="my database"`. Inside the container, the value of `DB_NAME` will literally be `"my database"`, leading to application errors.
- **Suggestion**: Do not manually wrap values in quotes or escape them. Simply pass them as `f"{k}={v}"` in the list, and let `subprocess.run` handle serialization.

---

## Adversarial Challenges & Stress Testing

### [High] Challenge 1 — Shell Meta-character Injection in Environment Variables
- **Assumption challenged**: Environment variable values are safe to interpolate into a shell string under testing.
- **Attack scenario**: 
  - If `is_testing` is True, the environment variables are formatted as `-e KEY="VALUE"` and joined into a string run via `shell=True`.
  - If `os.environ` contains an environment variable with a value like `some_value" & calc & "`, it will be interpolated into the command line string and execute `calc` on the host.
- **Blast radius**: Full compromise of the host system running the tests.
- **Mitigation**: Avoid running commands via `shell=True`.

### [Medium] Challenge 2 — CWD and PID Path Traversal strictness
- **Assumption challenged**: Path traversal check using `".."` is robust and does not produce false positives.
- **Attack scenario**: 
  - The check `if pid is not None and ".." in str(pid)` or `if cwd is not None and ".." in str(cwd)` will reject valid paths that happen to contain the substring `..` (e.g. a directory named `my..dir` or `project_.._temp`).
  - While it blocks traversal, it is overly broad.
- **Blast radius**: Rejection of valid paths/directories.
- **Mitigation**: Use path resolution (`os.path.realpath`) and verify if the resolved path is outside the allowed directory structure, rather than a simple string search for `".."`.

---

## Verified Claims

- **Preflight check caching** → verified via manual review of lines 42-51 → **PASS**
- **CWD path mapping inside/outside project root** → verified via manual review of lines 99-114 → **PASS**
- **Docker resource limits (--memory=512m, --cpus=2)** → verified via manual review of lines 123-124 → **PASS**
- **Timeout catching and container cleanup** → verified via manual review of lines 168-179 → **PASS**

---

## Coverage Gaps

- **E2E Test Execution** — risk level: **HIGH** — The test commands `pytest tests/test_tier1_features.py` could not be executed because the permission prompt timed out. However, manual inspection shows that the E2E tests would pass on the test facade path (`shell=True`) but the production path (`shell=False`) remains completely untested.

---

## Unverified Items

- **Actual Docker run under non-test conditions** — reason not verified: Docker is not running in the headless environment or permission prompt timed out.
