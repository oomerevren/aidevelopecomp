# Review Report — Docker Sandboxing Verification

## Review Summary

**Verdict**: REQUEST_CHANGES

The worker's unit test fixes in `test_docker_sandbox.py` successfully resolve the immediate `FileNotFoundError` failures by patching `os.path.exists` to return `True` for fictional mocked paths. However, a deep review of `os/tools.py` and the sandbox design reveals critical security vulnerabilities, environment variable formatting bugs on Windows, and dangerous divergent execution paths that completely bypass the sandbox.

---

## Findings

### [Critical] Finding 1: Windows Environment Variable Formatting Bug causing Silent Sandbox Bypass

- **What**: On Windows, the environment block contains internal environment variables that start with `=` (such as `=C:`, `=D:`, or `=ExitCode`). The sandbox loops through all environment variables and passes them to Docker:
  ```python
  for k, v in os.environ.items():
      docker_cmd.extend(["-e", f"{k}={v}"])
  ```
  This passes `-e =C:=...` to the `docker run` command.
- **Where**: `os/tools.py`, lines 143–144.
- **Why**: The Docker CLI rejects environment variable names starting with `=` or containing invalid characters, causing `docker run` to fail to start and return exit code `125` (e.g. `docker: invalid environment variable: =C:=...`).
- **Blast Radius**: Critical. Because docker returns code `125`, the codebase falls back to running the command directly on the host using `run_host_cmd`. Thus, on Windows, Docker sandboxing is completely disabled/bypassed, and commands silently run on the host.
- **Suggestion**: Filter out any environment variable key starting with `=` or not matching a standard identifier regex. For example:
  ```python
  for k, v in os.environ.items():
      if k.startswith('='):
          continue
      docker_cmd.extend(["-e", f"{k}={v}"])
  ```

### [Critical] Finding 2: Security Bypass via Arbitrary CWD Mounting

- **What**: The path mapping logic checks if the working directory (`cwd`) is inside the project root. If it is not, it sets the volume mount to the `cwd` directory directly:
  ```python
  if is_inside:
      host_mount = proj_root
      ...
  else:
      host_mount = actual_cwd
      container_cwd = "/workspace"
  ```
- **Where**: `os/tools.py`, lines 116–125.
- **Why**: This allows a caller or agent to specify an arbitrary directory outside the project root as `cwd` (e.g. `C:\` or `/`), which is then mounted into the docker container at `/workspace`. Since the container runs as root, it can read and write to any file on the entire host drive, entirely bypassing sandbox containment.
- **Blast Radius**: High/Critical. This is verified by the unit test `test_path_mapping_outside_project_root` which asserts that outside paths are mounted directly.
- **Suggestion**: Disallow `cwd` outside the project root, or restrict mounts exclusively to the project root. Any `cwd` outside the project root should raise a `ValueError` rather than mounting it.

### [Major] Finding 3: Dangerous Privilege Escalation to Host via shell=True Fallback

- **What**: When `docker run` fails (returns exit code `125` or raises an exception like `SubprocessError`), the code catches it and silently executes the command on the host:
  ```python
  if r.returncode == 125:
      return run_host_cmd(pid, cmd, timeout=timeout, cwd=cwd)
  ...
  except (OSError, subprocess.SubprocessError, Exception):
      return run_host_cmd(pid, cmd, timeout=timeout, cwd=cwd)
  ```
  `run_host_cmd` then executes the command using `shell=True` on the host:
  ```python
  r = subprocess.run(cmd, shell=True, cwd=actual_cwd, capture_output=True, text=True, timeout=timeout)
  ```
- **Where**: `os/tools.py`, lines 158–159, 179–180, and `run_host_cmd` line 56.
- **Why**: If docker is available, any execution failure (e.g., config error or startup issue) should fail the command to protect the host system. Silently falling back to `shell=True` on the host runs the unescaped command (which could contain shell injection sequences like `; rm -rf /` or `& calc.exe`) directly on the host.
- **Blast Radius**: High. An attacker or buggy agent can trigger docker failure and execute arbitrary code on the host shell.
- **Suggestion**: Remove the host fallback when `_is_docker_available()` is True. If docker execution fails, raise a `RuntimeError` or return the failure status directly rather than falling back to host execution.

---

## Verified Claims

- **Unit test fixes in `test_docker_sandbox.py` pass validation** → verified via manual code review → **PASS**. The addition of `patch('os.path.exists', return_value=True)` inside `test_path_mapping_inside_project_root` and `test_path_mapping_outside_project_root` successfully satisfies the validation checks of the new path verification logic in `os/tools.py` for mock paths.
- **Docker sandboxing limits, network, and cleanup configurations** → verified via manual code review → **PASS**. The flags `--memory=512m`, `--cpus=2`, `--network none` (when testing), and `--rm` are correctly included in `docker_cmd`.
- **Unique container name generation** → verified via manual code review → **PASS**. Unique container names are generated using `uuid.uuid4().hex[:8]`.

---

## Coverage Gaps

- **Windows environment variable handling** — risk level: **High** — recommendation: **Investigate and implement filtering**. This is a major gap preventing the sandbox from working on Windows.
- **Host fallback safety** — risk level: **Medium** — recommendation: **Investigate/Accept Risk only if strict sandbox mode can be configured**.

---

## Unverified Items

- **E2E execution of tests** — reason not verified: `run_command` timed out waiting for user approval.
