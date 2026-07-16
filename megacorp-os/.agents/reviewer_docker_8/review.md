# Quality Review & Adversarial Challenge Report

## Review Summary

**Verdict**: REQUEST_CHANGES

This verdict is issued because, while the unit test fixes in `test_docker_sandbox.py` successfully resolve test failures (by properly mocking `os.path.exists`), static and adversarial analysis of the underlying implementation in `os/tools.py` reveals several critical security vulnerabilities and divergent execution paths. These must be addressed before the sandboxing feature can be considered secure and production-ready.

---

## Findings

### [Critical] Finding 1: Silent Host Fallback (Sandbox Escape)
- **What**: If Docker is unavailable, returns a startup error code (125), or fails with an exception (e.g., due to Windows command-line limits or environment issues), `run_cmd` silently falls back to host execution via `run_host_cmd`.
- **Where**: `os/tools.py`, lines 107-108, 158-159, and 179-180.
- **Why**: Silent fallback defeats the security boundary of sandboxing. If an untrusted agent produces malicious commands (e.g. trying to delete files or read secrets) and Docker execution fails for any reason (e.g., daemon down, memory limits, command-line limits), the malicious command executes directly on the host system with `shell=True`.
- **Suggestion**: Remove silent host fallback. If sandboxing is requested, failing to run in Docker must raise an exception or return a sandbox failure error, rather than falling back to host execution. Host execution should be opt-in, not a silent fallback.

### [Critical] Finding 2: Host Directory Path Traversal Mount
- **What**: If `cwd` is outside the project root, the implementation mounts the directory directly as the host mount.
- **Where**: `os/tools.py`, lines 122-124.
- **Why**: A caller (or malicious agent) can specify an absolute `cwd` pointing to the host's root directory (e.g. `C:\` or `/`). Since `os.path.exists` checks that it exists, and the path traversal checks only look for `..` in path parts, the absolute path is allowed. The container then mounts the host's root directory directly to `/workspace`, allowing full read/write access to the entire host system within the container.
- **Suggestion**: Restrict `cwd` to be strictly within the project directory. If the caller requests a path outside the project directory, reject it with a `ValueError` rather than mounting it.

### [Major] Finding 3: Secret Credentials Leakage
- **What**: The implementation passes all environment variables of the host system directly into the Docker container.
- **Where**: `os/tools.py`, lines 143-144.
- **Why**: Host environment variables often contain sensitive API keys (e.g. OpenRouter/OpenAI keys), database credentials, and system details. Since the production sandbox has network access (`--network bridge`), untrusted code running inside the container can easily read these variables and exfiltrate them.
- **Suggestion**: Only pass a whitelisted set of environment variables needed for execution, or sanitize the environment variables before passing them to the container.

### [Major] Finding 4: Divergent Execution Paths (Testing vs Production Network)
- **What**: The network mode of the Docker container changes dynamically based on whether it is running within a test runner or in production.
- **Where**: `os/tools.py`, lines 138-141.
- **Why**: If testing is active (`pytest` or `unittest` in `sys.modules`), the network is set to `none`. In production, the network is set to `bridge`. This creates a divergent execution path: code tested locally under `--network none` runs under a different networking profile than in production, leaving potential security vulnerabilities (like data exfiltration) untested in unit tests.
- **Suggestion**: Ensure that tests and production share the same environment settings where possible, or control the network configuration explicitly via a config parameter rather than dynamic module presence detection.

---

## Verified Claims

- **Mocked `os.path.exists` fixes unit tests** → verified via static trace → **PASS**. (Patching `os.path.exists` to return `True` correctly bypasses the existence checks for mock paths like `C:\workspace\proj_123`, allowing assertions on path mapping logic to run successfully).
- **Environment variables serialization** → verified via static trace → **FAIL**. (Constructing `-e KEY=VALUE` for the entire `os.environ` on Windows can exceed command line limits and cause `subprocess.run` to raise `OSError`, which then triggers silent fallback to the host).

---

## Coverage Gaps

- **Windows CLI Argument Limits** — risk level: **High** — recommendation: Investigate/Refactor. (The code is vulnerable to command line buffer overflow errors when `os.environ` is large, leading to silent fallback).
- **Silent Host Fallback behavior under load** — risk level: **Medium** — recommendation: Implement configuration toggle to disable fallback completely.

---

## Unverified Items

- **Actual Docker execution under live environment** — reason not verified: `run_command` requires interactive user approval, which timed out. Verification was performed using strict static and adversarial analysis.

---
---

## Challenge Summary (Adversarial Analysis)

**Overall risk assessment**: CRITICAL

The current sandboxing architecture contains several severe design flaws that allow an attacker to escape the sandbox, access the host file system, or leak sensitive API keys.

---

## Challenges

### [Critical] Challenge 1: Command-Line Length Exhaustion to Escape Sandbox
- **Assumption challenged**: The assumption that `subprocess.run` will always successfully execute the Docker command and that exceptions are rare/harmless.
- **Attack scenario**: An attacker or environment setup with large environment variables (e.g. a long PATH or custom variables) pushes the length of the `docker run` command beyond the OS limit (8,191 chars on Windows `cmd` or 32,767 chars on Windows `CreateProcess`). `subprocess.run` throws an `OSError`, which is caught, and the execution is silently sent to the host via `run_host_cmd`.
- **Blast radius**: Complete sandbox escape. The command executes directly on the host system.
- **Mitigation**: Disallow host fallback when sandboxing is expected. Use a configuration file or environment variables (e.g. `--env-file`) to pass environment variables to Docker rather than command line arguments.

### [Critical] Challenge 2: Arbitrary Host Mount via Cwd
- **Assumption challenged**: The assumption that path traversal is fully blocked by checking for `..` in `cwd_str`.
- **Attack scenario**: An agent issues a command with `cwd="C:/"` (or `cwd="/"` on Unix). Since this has no `..`, it passes the traversal check. Because it is outside the project root, the implementation maps `host_mount = actual_cwd`, and runs Docker with `-v C:/:/workspace`.
- **Blast radius**: Read/write access to the entire host file system.
- **Mitigation**: Reject any `cwd` that does not reside strictly within the project directory.

### [High] Challenge 3: Credential Exfiltration via Shared Env and Network
- **Assumption challenged**: The assumption that passing host environment variables is safe.
- **Attack scenario**: An agent gets run inside a production container where `--network bridge` is active. The container has all host environment variables (including OpenRouter keys). The agent code makes a curl/fetch request to an external server, exfiltrating the OpenRouter API keys.
- **Blast radius**: API key theft and resource usage theft.
- **Mitigation**: Sandbox should run with `--network none` unless explicitly authorized, and only a whitelist of env vars should be passed to the container.

---

## Stress Test Results

- **Cwd = "C:/"** → Expect rejection → Actually mounts host root → **FAIL**.
- **Large Env (>32KB)** → Expect failure/exception raised to caller → Actually falls back to host execution → **FAIL**.
- **Docker Exit Code 125** → Expect failure raised to caller → Actually falls back to host execution → **FAIL**.

---

## Unchallenged Areas

- **Host file permissions** — reason not challenged: The container runs as root inside the VM/host, so full file system write permissions inside the mount are assumed.
