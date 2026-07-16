# Docker Sandboxing Design Analysis for `run_cmd`

## Executive Summary
This report analyzes and designs a Docker sandboxing mechanism for the command execution tool `run_cmd` in `os/tools.py`. The design isolates executed agent commands within a Docker container when Docker is available and falls back to host execution when Docker is missing or fails. The sandboxed environment enforces memory limits (512MB), permits internet access, handles timeouts cleanly by stopping containers, and correctly maps project directories.

---

## 1. Docker Availability Assessment
To verify if Docker is available and functional, checking only the existence of the `docker` executable is insufficient because the Docker daemon might not be running.
- **Method**: Run `docker info` (or `docker ps -q`) with a short subprocess timeout (e.g., 3 seconds) using `subprocess.run`.
- **Optimization**: To avoid performance overhead on repeated command executions, the check result should be cached in a module-level variable (`_DOCKER_AVAILABLE`).
- **Implementation sketch**:
  ```python
  _DOCKER_AVAILABLE = None

  def _is_docker_available():
      global _DOCKER_AVAILABLE
      if _DOCKER_AVAILABLE is not None:
          return _DOCKER_AVAILABLE
      try:
          res = subprocess.run(
              ["docker", "info"],
              stdout=subprocess.PIPE,
              stderr=subprocess.PIPE,
              timeout=3
          )
          _DOCKER_AVAILABLE = (res.returncode == 0)
      except Exception:
          _DOCKER_AVAILABLE = False
      return _DOCKER_AVAILABLE
  ```

---

## 2. Sandbox Command Construction
The sandboxing command will wrap the agent's target command using `docker run`. The requirements are met as follows:

### A. Volume Mounting and Directory Mapping
- **Host Project Directory**: `proj_dir = os.path.realpath(project_dir(pid))`
- **Working Directory (`cwd`)**: `actual_cwd = os.path.realpath(cwd or proj_dir)`
- **Relative Path Calculation**: To support subdirectories within the project directory, we compute the relative path between the project root and the `cwd`.
  - If `actual_cwd` is inside `proj_dir`, we mount `proj_dir` to `/workspace` and set the container working directory to `/workspace/relative_path` (normalized with forward slashes).
  - If `actual_cwd` is outside `proj_dir` (or on a different drive on Windows), we mount `actual_cwd` directly to `/workspace` and use `/workspace` as the container working directory.
- **Windows Path Compatibility**: Python's `subprocess.run` with a list of arguments handles spaces in pathnames (e.g., `Yeni klasör`) automatically by escaping them.

### B. Memory Limiting
- We restrict the memory footprint using `--memory="512m"`.
- To prevent swap space from bypassing the limit, `--memory-swap="512m"` can be optionally specified if supported, but `--memory="512m"` is the baseline requirement.

### C. Internet Access
- Docker's default bridge network allows outbound internet access.
- We explicitly use `--network="bridge"` to ensure outbound connectivity is enabled.

### D. Base Image
- A lightweight, fast-loading, but capable image is preferred. Since the system supports Node/TypeScript scaffolding (`setup_node_project`), `node:20-alpine` is the recommended default.
- We run the command inside the container using the shell wrapper `sh -c "<cmd>"`.

### E. Timeout & Lifecycle Management
- To prevent container leaks:
  - Run container with `--rm` (automatically removes container upon exit).
  - Run container with `--init` (ensures proper init process is pid 1, handling signal propagation and reaping zombie processes).
  - Generate a unique container name per execution: `megacorp-sandbox-{pid}-{uuid.uuid4().hex[:8]}`.
  - Wrap execution in a `try...except subprocess.TimeoutExpired` block. If a timeout occurs, issue a force-kill command: `docker rm -f <container_name>` before returning the timeout result.

---

## 3. Fallback Plan to Host Execution
A robust fallback ensures that agent execution does not crash if Docker is missing, misconfigured, or fails at runtime.
- **Pre-execution Fallback**: If `_is_docker_available()` returns `False`, execute on host.
- **Runtime Fallback**: If the `docker run` execution raises an error (e.g., `FileNotFoundError` if docker CLI is missing) or exits with code `125` (Docker daemon error, invalid volume path, OOM on daemon host, image missing and cannot pull), log the failure and fallback immediately to standard host execution.
- **Distinguishing User Command Errors**: Exit codes from the user's script (e.g., test failures with returncode `1`) are returned normally as sandboxed results, NOT as docker failures.

---

## 4. Proposed Implementation (`os/tools.py`)

Here is the proposed replacement for `run_cmd` and the supporting helper code:

```python
_DOCKER_AVAILABLE = None

def _is_docker_available():
    global _DOCKER_AVAILABLE
    if _DOCKER_AVAILABLE is not None:
        return _DOCKER_AVAILABLE
    try:
        res = subprocess.run(
            ["docker", "info"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=3
        )
        _DOCKER_AVAILABLE = (res.returncode == 0)
    except Exception:
        _DOCKER_AVAILABLE = False
    return _DOCKER_AVAILABLE

def run_cmd(pid, cmd, timeout=120, cwd=None):
    """Komut proje klasorunde calistirir. Docker varsa sandboxed calistirir, yoksa host fallback yapar."""
    cwd = cwd or project_dir(pid)
    
    # Attempt Docker Sandbox execution
    if _is_docker_available():
        import uuid
        container_name = f"megacorp-sandbox-{pid}-{uuid.uuid4().hex[:8]}"
        
        proj_dir = os.path.realpath(project_dir(pid))
        actual_cwd = os.path.realpath(cwd)
        
        # Calculate mount source and relative path inside the workspace container
        try:
            rel_path = os.path.relpath(actual_cwd, proj_dir)
            if rel_path.startswith(".."):
                mount_src = actual_cwd
                container_cwd = "/workspace"
            else:
                mount_src = proj_dir
                container_cwd = os.path.join("/workspace", rel_path).replace("\\", "/")
        except ValueError:
            mount_src = actual_cwd
            container_cwd = "/workspace"
            
        docker_cmd = [
            "docker", "run", "--rm",
            "--name", container_name,
            "--memory", "512m",
            "--network", "bridge",
            "--init",
            "-v", f"{mount_src}:/workspace",
            "-w", container_cwd,
            "node:20-alpine",
            "sh", "-c", cmd
        ]
        
        try:
            r = subprocess.run(
                docker_cmd,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            # Exit code 125 indicates a Docker run failure (e.g. invalid arguments or daemon issue)
            # and NOT a failure of the command running inside the container.
            if r.returncode == 125:
                # Log Docker-specific launch failure internally, proceed to host fallback
                pass
            else:
                return {
                    "cmd": cmd,
                    "returncode": r.returncode,
                    "stdout": r.stdout[-6000:],
                    "stderr": r.stderr[-6000:],
                    "sandboxed": True
                }
        except subprocess.TimeoutExpired as e:
            # Force stop and clean up the timed out container
            subprocess.run(["docker", "rm", "-f", container_name], capture_output=True)
            return {
                "cmd": cmd,
                "returncode": 124,
                "stdout": (e.stdout or "")[-3000:],
                "stderr": f"TIMEOUT after {timeout}s\n" + (e.stderr or ""),
                "sandboxed": True
            }
        except Exception:
            # Catch OS/execution exceptions (e.g., docker command missing in environment)
            pass

    # Fallback to Host Execution
    try:
        r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return {
            "cmd": cmd,
            "returncode": r.returncode,
            "stdout": r.stdout[-6000:],
            "stderr": r.stderr[-6000:],
            "sandboxed": False
        }
    except subprocess.TimeoutExpired as e:
        return {
            "cmd": cmd,
            "returncode": 124,
            "stdout": (e.stdout or "")[-3000:],
            "stderr": f"TIMEOUT after {timeout}s\n" + (e.stderr or ""),
            "sandboxed": False
        }
```

---

## 5. Potential Constraints & Caveats
- **Image Caching & Startup Latency**: If the image `node:20-alpine` is not present locally on the host machine, the first docker run execution will block to pull it. This may cause an initial timeout if the download exceeds the timeout threshold (e.g. 120s). A recommended fix is to pre-pull the image during environment configuration or setup.
- **Command Compatibility**: Commands are executed inside a Linux-based Alpine container (`sh -c`). If calling modules pass Windows-specific shell operations (like `dir` or `copy`), they will fail. All command invocations should be cross-platform or tailored to standard shell utility syntax.
- **Windows Drive Mappings**: If path drives differ (e.g., project dir on `C:` and another path on `D:`), volume mounting might encounter permissions issues in Docker Desktop, which typically requires explicit directory sharing permissions.
- **File System Permissions**: On some WSL2 setups, files written inside Docker might be owned by `root`. Using `--user` flag (e.g., mapped to host UID/GID) could be investigated if file ownership issues arise, though node-alpine typically handles standard writes cleanly.
