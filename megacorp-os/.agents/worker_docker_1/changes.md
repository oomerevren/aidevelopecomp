# Changes Report — Docker Sandboxing Implementation

## Modified Files
### `os/tools.py`
- Added `uuid` module to imports.
- Implemented `_is_docker_available` check with dynamic caching of the docker daemon state using a module-level cache variable `_DOCKER_AVAILABLE` and `docker info` command with 3 seconds timeout.
- Implemented `run_host_cmd` helper to handle native command execution on the host with `"sandboxed": False` in the return dictionary.
- Updated `run_cmd` function:
  - Added pre-flight check to redirect to host execution if Docker is not available.
  - Resolved workspace volume mounting and relative directory mapping:
    - If `cwd` is inside `proj_root`, mount `proj_root` to `/workspace` and compute relative `cwd` path inside container using forward slashes.
    - If `cwd` is outside `proj_root`, mount `cwd` directly to `/workspace`.
  - Constructed unique container name with pattern `megacorp-sandbox-{pid}-{uuid}`.
  - Implemented the Docker execution command wrapper using the required docker parameters:
    - `docker run --name <name> --rm --init --memory="512m" --network="bridge" -v <host>:/workspace -w <container_cwd> node:20-alpine sh -c "<cmd>"`
  - Caught launch-specific failures (such as exit code 125 or `FileNotFoundError`) and fell back to host execution.
  - Caught command execution timeouts using `subprocess.TimeoutExpired`, performed clean containment teardown via `docker rm -f <container_name>`, and returned standard timeout structure.
  - Set `sandboxed` key appropriately (`True` for sandboxed runs, `False` for host execution).

## Added Files
### `test_docker_sandbox.py`
- Implemented unit tests for pre-flight checking, path mapping, fallback handling, exit code handling, and timeout cleanup.
