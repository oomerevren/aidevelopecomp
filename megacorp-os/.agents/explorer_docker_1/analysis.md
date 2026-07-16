# Docker Sandboxing Analysis & Proposed Design for `run_cmd`

This report provides the analysis and design for introducing Docker Sandboxing in `os/tools.py` under `run_cmd`.

---

## 1. Environment and Codebase Context
- **Target File**: `os/tools.py`
- **Target Function**: `run_cmd(pid, cmd, timeout=120, cwd=None)`
- **Current Behavior**: Executes command directly on the host using `subprocess.run(cmd, shell=True, cwd=cwd, ...)`.
- **Target OS**: Windows (Powershell is default shell), but the system is designed to run in a cross-platform manner.

---

## 2. Docker Availability Check
To determine if Docker is available and active on the host, a pre-flight execution check is required. Simply checking if `docker` exists in the system `PATH` is not sufficient, as the Docker daemon might not be running.

### Proposed Detection Function
```python
def is_docker_available():
    """Checks if the Docker daemon is running and accessible."""
    try:
        # 'docker info' checks if the daemon is reachable and responding
        r = subprocess.run(
            ["docker", "info"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5
        )
        return r.returncode == 0
    except (FileNotFoundError, subprocess.SubprocessError, subprocess.TimeoutExpired):
        return False
```
- **Time Limit**: 5 seconds to prevent locking if the CLI hangs.
- **Safety**: Redirects all output to `DEVNULL` to keep logs clean.
- **Robustness**: Catches `FileNotFoundError` (Docker not installed or not in PATH), `TimeoutExpired` (Daemon hung), and other subprocess errors.

---

## 3. Sandboxed Execution Design

### Command Structure
When Docker is available, the command is executed using the Docker CLI. The command must be run inside a shell within the container since the input command is a raw string command (e.g. `npm run build && npm test`).

```bash
docker run --rm \
  --name <unique_container_name> \
  -m 512m \
  -v "<absolute_host_path>:/workspace" \
  -w /workspace \
  <image_name> \
  sh -c "<cmd>"
```

### Key Parameters:
1. **Resource Limits**: `-m 512m` strictly caps memory usage at 512 Megabytes.
2. **Mounting**: `-v "{host_cwd}:/workspace"` maps the host's resolved project directory to `/workspace` inside the container.
3. **Working Directory**: `-w /workspace` sets the working directory inside the container to the mounted folder.
4. **Lifecycle**: `--rm` ensures the container is deleted immediately after execution completes to avoid cluttering the Docker namespace and host disk.
5. **Internet Access**: No additional flags are needed as Docker's default bridge network (`--network=bridge`) has outbound Internet access enabled.

### Handling Windows Path Spaces & Special Characters:
Using python's `subprocess.run` with a list of arguments (i.e. `shell=False`) ensures that arguments like `-v` are properly escaped, preventing space-containing paths like `Yeni klasör` from breaking the mount command.

---

## 4. Timeout & Lifecycle Management
Docker commands executed via `subprocess.run` can hang. If the host timeout expires:
1. `subprocess.run` raises `subprocess.TimeoutExpired`.
2. The host client is terminated, but the container continues running on the Docker daemon (orphaned container).

To resolve this, we assign a unique `--name` tag using the project ID (`pid`) and timestamp, e.g., `sandbox_{pid}_{int(time.time())}`. If a timeout occurs, we catch the exception and run a cleanup command:

```python
except subprocess.TimeoutExpired as e:
    # Immediately kill the container
    subprocess.run(["docker", "stop", "-t", "0", container_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Return formatted timeout response matching contract
```

---

## 5. Host Fallback Logic
We must fall back to host execution in three distinct scenarios:
1. **Pre-check failure**: `is_docker_available()` returns `False`.
2. **Launch failure**: `subprocess.run(docker_cmd)` raises `FileNotFoundError` or `SubprocessError`.
3. **Daemon/Docker Error**: Docker returns exit code `125` (Docker daemon failed to start the container, e.g., due to local volume mounting lock, daemon crashing, or image downloading failure).

*Note: If the command inside the container runs but returns a non-zero exit code (e.g. `npm test` fails with code 1), this is NOT a Docker failure. The exit code should be returned to the agent without falling back to the host.*

---

## 6. Proposed Implementation Code (Patch Draft)

```python
# Insert at top of os/tools.py or configure via environment variable
DOCKER_IMAGE = os.environ.get("SANDBOX_DOCKER_IMAGE", "node:20-slim")

def is_docker_available():
    """Checks if the Docker daemon is running and accessible."""
    try:
        r = subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        return r.returncode == 0
    except (FileNotFoundError, subprocess.SubprocessError, subprocess.TimeoutExpired):
        return False

def run_cmd(pid, cmd, timeout=120, cwd=None):
    """Komut proje klasorunde calistirir. Docker varsa sandbox icinde, yoksa host uzerinde calistirir."""
    cwd = cwd or project_dir(pid)
    host_cwd = os.path.abspath(cwd)
    
    # 1. Try Docker sandboxing if available
    if is_docker_available():
        container_name = f"sandbox_{pid}_{int(time.time())}"
        docker_cmd = [
            "docker", "run", "--rm",
            "--name", container_name,
            "-m", "512m",
            "-v", f"{host_cwd}:/workspace",
            "-w", "/workspace",
            DOCKER_IMAGE,
            "sh", "-c", cmd
        ]
        
        try:
            r = subprocess.run(docker_cmd, capture_output=True, text=True, timeout=timeout)
            
            # Docker exit code 125 indicates Docker failed to start the container.
            # In this case, fall through to host fallback execution.
            if r.returncode == 125:
                # Docker daemon / launch issue; proceed to fallback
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
            # Clean up orphaned container
            subprocess.run(["docker", "stop", "-t", "0", container_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {
                "cmd": cmd,
                "returncode": 124,
                "stdout": (e.stdout or "")[-3000:],
                "stderr": f"TIMEOUT after {timeout}s (Docker Sandbox)\n" + (e.stderr or ""),
                "sandboxed": True
            }
        except (FileNotFoundError, subprocess.SubprocessError):
            # System/CLI execution failure; fall through to host fallback
            pass

    # 2. Host Fallback Execution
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
            "stderr": f"TIMEOUT after {timeout}s (Host Fallback)\n" + (e.stderr or ""),
            "sandboxed": False
        }
```

---

## 7. Open Questions & Future Considerations
- **Image Size**: The default `node:20-slim` is ~200MB. If network bandwidth is restricted, downloading the image may cause initial execution delay or trigger the 125 fallback. Pre-pulling the image during setup or using `alpine` is recommended if image size is a concern.
- **Windows Path Formatting**: Docker Desktop on Windows handles paths like `C:\Users\...` automatically. However, volume mounting on Windows Docker Desktop sometimes prompts for file sharing permissions unless WSL2 integration is fully configured. The fallback mechanism handles this gracefully (if volume mount fails, Docker exit code 125 is triggered and host fallback takes over).
