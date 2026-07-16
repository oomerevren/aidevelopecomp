# Docker Sandboxing Analysis Report

## Executive Summary
This report presents the design and proposal for sandboxing command execution in the MEGACORP-AI OS via Docker. The utility `run_cmd` in `os/tools.py` will run commands in a secure container with limited resources, with a robust fallback to host execution if Docker is unavailable or fails.

---

## 1. Docker Availability Verification
To check if Docker is installed and the daemon is active:
- Execute `docker ps` via `subprocess.run` with a short timeout (e.g., 3 seconds).
- A success return code (`0`) confirms Docker availability.
- Cache the result globally (`_docker_available`) to prevent repeated subprocess overhead on every command invocation, while allowing lazy initialization.
- Catch all exceptions (such as `FileNotFoundError` when `docker` is not in PATH, or `TimeoutExpired` when the daemon is hung) and default to `False`.

### Proposed Check Implementation:
```python
_docker_available = None

def check_docker():
    global _docker_available
    if _docker_available is not None:
        return _docker_available
    try:
        r = subprocess.run(
            ["docker", "ps"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=3
        )
        _docker_available = (r.returncode == 0)
    except Exception:
        _docker_available = False
    return _docker_available
```

---

## 2. Docker Container Execution Strategy
To safely execute commands inside a Docker container while meeting all constraints, the command structure must be carefully formed:

1. **Memory Limits**: Restrict resource usage by passing `-m 512m` (or `--memory=512m`) to the `docker run` command.
2. **Project Directory Mounting**: Mount the specific project directory (`cwd`) to `/workspace` inside the container using the volume flag `-v`. To prevent path formatting and space-escaping issues on Windows (e.g. `Yeni klasör` containing spaces), path resolution should use `Path(cwd).resolve().as_posix()`.
3. **Working Directory**: Set the container working directory to `/workspace` using `-w /workspace`.
4. **Internet Access**: Keep internet access enabled. By default, Docker enables the `bridge` network which provides outbound access, but we can explicitly set `--network bridge` to ensure it is not disabled.
5. **Image Selection**: The project supports TS/Node.js developments. The image should be lightweight yet feature-complete (having `node`, `npm`, `npx`, `git`). The standard `node:18` or `node:18-alpine` are suitable defaults. The image can be customizable via the `MEGACORP_DOCKER_IMAGE` environment variable.
6. **Shell Invocation**: Run the target command using `sh -c "<cmd>"` within the container.
7. **Avoiding Quoting Issues**: Use a list of arguments (`shell=False`) in the host Python process. Python's `subprocess.run` will natively handle Windows argument wrapping, preventing the host shell from misinterpreting pipe/redirect operators (e.g. `2>&1 | tail -100`), while the container's shell will execute them perfectly.

### Container Timeout Handling
When Python's `subprocess.run` experiences a timeout, it only terminates the host `docker` CLI client process, leaving the container running in the background on the Docker daemon. To prevent orphan container resource leaks:
1. Assign a unique name to the container for each run, e.g. `megacorp_sandbox_{pid}_{timestamp}`.
2. Catch `subprocess.TimeoutExpired`.
3. Explicitly execute `docker kill <container_name>` to clean up.

---

## 3. Fallback to Host Execution
A dual-layer fallback mechanism is planned:
1. **Startup/Availability Fallback**: If `check_docker()` returns `False`, bypass Docker entirely and execute directly on the host system.
2. **Runtime Execution Fallback**: If Docker is available but the command fails during startup (e.g. docker daemon goes down, or the configured image cannot be pulled), detect this via exit code `125` (Docker run failure) or error patterns in `stderr` (e.g. `"docker:"` errors). In these cases, log the warning and fallback to host execution.

---

## 4. Proposed Implementation Patch for `os/tools.py`

Below is the precise proposal for modifying `os/tools.py`:

```python
<<<<
def run_cmd(pid, cmd, timeout=120, cwd=None):
    """Komut proje klasorunde calistirir. stdout/stderr/returncode doner."""
    cwd = cwd or project_dir(pid)
    try:
        r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return {"cmd":cmd, "returncode":r.returncode, "stdout":r.stdout[-6000:], "stderr":r.stderr[-6000:]}
    except subprocess.TimeoutExpired as e:
        return {"cmd":cmd, "returncode":124, "stdout":(e.stdout or "")[-3000:], "stderr":f"TIMEOUT after {timeout}s\n" + (e.stderr or "")}
====
_docker_available = None

def check_docker():
    global _docker_available
    if _docker_available is not None:
        return _docker_available
    try:
        r = subprocess.run(
            ["docker", "ps"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=3
        )
        _docker_available = (r.returncode == 0)
    except Exception:
        _docker_available = False
    return _docker_available

def run_cmd(pid, cmd, timeout=120, cwd=None):
    """Komut proje klasorunde calistirir. stdout/stderr/returncode/sandboxed doner."""
    cwd = cwd or project_dir(pid)
    
    # Try Docker execution if available
    if check_docker():
        container_name = f"megacorp_sandbox_{pid}_{int(time.time())}"
        image = os.environ.get("MEGACORP_DOCKER_IMAGE", "node:18")
        
        # Ensure path format is compatible with Docker volumes
        cwd_posix = Path(cwd).resolve().as_posix()
        
        docker_cmd = [
            "docker", "run", "--rm",
            "--name", container_name,
            "-m", "512m",
            "-v", f"{cwd_posix}:/workspace",
            "-w", "/workspace",
            "--network", "bridge",
            image,
            "sh", "-c", cmd
        ]
        
        try:
            r = subprocess.run(
                docker_cmd,
                shell=False,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            # 125 exit code represents Docker CLI or Daemon execution failures
            if r.returncode == 125 or "docker:" in (r.stderr or ""):
                print(f"[run_cmd] Docker setup failed (code {r.returncode}). Falling back to host execution. Error: {r.stderr}")
            else:
                return {
                    "cmd": cmd,
                    "returncode": r.returncode,
                    "stdout": (r.stdout or "")[-6000:],
                    "stderr": (r.stderr or "")[-6000:],
                    "sandboxed": True
                }
        except subprocess.TimeoutExpired as e:
            # Clean up the container run on daemon if Python client timed out
            subprocess.run(["docker", "kill", container_name], shell=False, capture_output=True, timeout=5)
            return {
                "cmd": cmd,
                "returncode": 124,
                "stdout": (e.stdout or "")[-3000:],
                "stderr": f"TIMEOUT after {timeout}s inside Docker\n" + (e.stderr or ""),
                "sandboxed": True
            }
        except Exception as e:
            print(f"[run_cmd] Docker execution error: {e}. Falling back to host.")

    # Fallback to Host Execution
    try:
        r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return {
            "cmd": cmd,
            "returncode": r.returncode,
            "stdout": (r.stdout or "")[-6000:],
            "stderr": (r.stderr or "")[-6000:],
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
>>>>
```
