# Handoff Report: Docker Sandboxing Design

## 1. Observation
- **Target File**: `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\os\tools.py`
- **Current `run_cmd` function** (lines 40-47 in `os/tools.py`):
  ```python
  def run_cmd(pid, cmd, timeout=120, cwd=None):
      """Komut proje klasorunde calistirir. stdout/stderr/returncode doner."""
      cwd = cwd or project_dir(pid)
      try:
          r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
          return {"cmd":cmd, "returncode":r.returncode, "stdout":r.stdout[-6000:], "stderr":r.stderr[-6000:]}
      except subprocess.TimeoutExpired as e:
          return {"cmd":cmd, "returncode":124, "stdout":(e.stdout or "")[-3000:], "stderr":f"TIMEOUT after {timeout}s\n" + (e.stderr or "")}
  ```
- **Interface Contract** (from `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\sub_orch_docker_sandboxing\SCOPE.md` lines 17-26):
  ```markdown
  17: ## Interface Contracts
  18: ### `os/tools.py` ↔ Calling Modules
  19: - Function signature: `run_cmd(pid, cmd, timeout=120, cwd=None)`
  20: - Input: `pid` (str) - project ID, `cmd` (str) - command to run, `timeout` (int) - timeout in seconds, `cwd` (str, optional) - working directory.
  21: - Output: `dict` with keys:
  22:   - `cmd` (str): original command
  23:   - `returncode` (int): execution exit code
  24:   - `stdout` (str): stdout output (truncated if long)
  25:   - `stderr` (str): stderr output (truncated if long)
  26:   - `sandboxed` (bool): `True` if executed inside Docker container, `False` if host fallback.
  ```
- **Environment Constraints**:
  - The direct command test `docker --version` failed due to prompt timeout waiting for user approval:
    ```
    Permission prompt for action 'command' on target 'docker --version' timed out waiting for user response.
    ```
  - The OS is Windows. The workspace path contains spaces (`Yeni klasör`).

---

## 2. Logic Chain
- **Step 1**: The interface contract requires returning a dictionary containing `sandboxed` (bool) key. The current implementation in `os/tools.py` does not include this key.
- **Step 2**: Since direct environment command execution was blocked, we must build a runtime checker helper `_is_docker_available()` that executes `docker info` to verify both the CLI and daemon presence.
- **Step 3**: To avoid overhead latency of spawning `docker info` on every call, we should cache the daemon availability in a module-level cache variable `_DOCKER_AVAILABLE`.
- **Step 4**: Memory limiting is directly supported by Docker's `--memory="512m"` option.
- **Step 5**: Internet access within the container is enabled by standard bridge networking (`--network="bridge"`).
- **Step 6**: Mounting the project directory requires finding the absolute path on the host (`mount_src = proj_dir`) and mapping the relative sub-path of `cwd` to `/workspace/relative_path` inside the container, utilizing forward slashes to ensure POSIX compatibility.
- **Step 7**: Timeout management is handled by assigning a unique container name per execution (`megacorp-sandbox-{pid}-{uuid}`) and catching `subprocess.TimeoutExpired`. In the exception handler, we run `docker rm -f <name>` to stop and clean up the container immediately, avoiding orphaned containers on host timeout.
- **Step 8**: If Docker is unavailable or fails at initialization (returning Docker exit code `125`), the function catches the failure and falls back to host execution with `sandboxed: False`.

---

## 3. Caveats
- **Image Caching**: The standard sandbox uses `node:20-alpine`. If this image is not pre-pulled, the first command execution will include image pull time, which may trigger a timeout. Pre-pulling during setup is recommended.
- **Command Syntax**: Commands are executed inside a POSIX Linux shell (`sh -c`). Windows-specific shell syntax (e.g. `dir`, `copy`) passed by the agents will fail in sandbox mode.
- **User Execution Approval**: Since the command tool timed out due to no response, direct verification of the docker daemon was not possible in this turn. Fallback and configuration checks must be verified by the implementer.

---

## 4. Conclusion
- A programmatic helper function `_is_docker_available()` with caching is recommended.
- The `run_cmd` logic should construct a `docker run` command with `--rm`, `--init`, `--memory="512m"`, `--network="bridge"`, and volume mount.
- Timeout triggers an explicit cleanup via `docker rm -f`.
- Failure in docker initialization falls back to host execution natively.

---

## 5. Verification Method
1. **Mock Test Script**: Run a test script executing `run_cmd` with simple commands (e.g., `echo "hello"`) and verify `sandboxed` key exists.
2. **Docker Stop Test**: Stop the docker daemon on the host and run `run_cmd`. Verify it executes on the host with `sandboxed: False` instead of raising an error.
3. **Memory Constraint Test**: Run a command that allocates 600MB of RAM inside `run_cmd` (e.g., node command: `node -e 'const a = Array(70000000).fill(1)'`). Verify it gets terminated and returns an OOM-related exit code.
4. **Timeout Test**: Set timeout to `5` and run `sleep 10`. Verify it returns `returncode: 124` within 5 seconds and no container named `megacorp-sandbox-*` is left running.
