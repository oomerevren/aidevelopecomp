# Handoff Report: Docker Sandboxing Design

## 1. Observation
- In `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\os\tools.py` (lines 40-47), the current execution helper `run_cmd` runs directly on the host using the following implementation:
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
- In `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\sub_orch_docker_sandboxing\SCOPE.md` (lines 17-26), the interface contract specifies that `run_cmd` should return a dict containing a `sandboxed` boolean:
  ```markdown
  - Output: `dict` with keys:
    ...
    - `sandboxed` (bool): `True` if executed inside Docker container, `False` if host fallback.
  ```
- Running `docker info` via the CLI timed out awaiting user confirmation. We assume Docker Desktop might or might not be running on the host system, necessitating a dynamic detection step in the code.

## 2. Logic Chain
- **Step 1**: To check if Docker is active dynamically, `docker ps` can be run with a short timeout. If it executes successfully (exit code 0), Docker is available (Observation 3).
- **Step 2**: To isolate execution, we must execute `docker run` inside `run_cmd` when Docker is available (Observation 1, 2).
- **Step 3**: To meet the memory limitation contract, we must add `-m 512m` to the container run options.
- **Step 4**: To mount the project directory, we use volume mapping `-v <host_path>:/workspace`. Since the workspace contains spaces on Windows (`Yeni klasör`), resolving the path with `.resolve().as_posix()` and executing via list-based `subprocess.run` arguments (`shell=False`) ensures that paths are quoted automatically by the OS, avoiding quoting errors.
- **Step 5**: To ensure the command is correctly interpreted by the Linux environment inside the container, we execute the string command via a container shell: `sh -c "<cmd>"`.
- **Step 6**: To avoid leaking orphaned containers when a python timeout is hit, we run the container with a unique name `--name megacorp_sandbox_{pid}_{timestamp}` and execute `docker kill <container_name>` if `subprocess.TimeoutExpired` is raised.
- **Step 7**: To fall back safely, if `check_docker()` returns `False` or if `docker run` exits with code `125` (Docker run setup failed), we fallback to the original `subprocess.run` on the host, setting `sandboxed` to `False` in the returned dict.

## 3. Caveats
- We assume the Docker engine on the Windows host is configured for Linux containers (default for Docker Desktop), which support standard sh shells and POSIX volume mappings. If Windows containers are active, `/bin/sh` or alpine images will not run.
- The default docker image name is `node:18`, which includes Node.js and Git. This can be customized by configuring the `MEGACORP_DOCKER_IMAGE` environment variable.

## 4. Conclusion
We recommend integrating the `check_docker()` helper and modifying the `run_cmd` function in `os/tools.py` to support dynamic Docker execution with a 512MB RAM cap, auto-killing containers on timeout, and fallback to host execution.

## 5. Verification Method
- Execute the test script:
  `python -c 'import sys; sys.path.insert(0,"os"); import tools; print(tools.run_cmd("PRJ_1ad0c045", "echo Hello from container"))'`
- Check if the output dictionary contains `'sandboxed': True` (when Docker is active) or `'sandboxed': False` (on fallback), along with the command output.
- Run a heavy memory process (e.g. `node -e "let arr = []; while(true) arr.push(1)"`) and verify it gets terminated by the container memory limits.
