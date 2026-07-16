# Docker Sandboxing Design Synthesis

## Consensus
1. **Docker Pre-flight Check**: Check Docker daemon availability dynamically using `docker info` (or `docker ps`) with a short timeout (3–5 seconds). Cache the result in a module-level variable to minimize overhead.
2. **Container Construction**:
   - Command wrapper: `docker run --rm --init --memory="512m" --network="bridge" -v <host_path>:/workspace -w <container_cwd> <image> sh -c "<cmd>"`
   - Base Image: `node:20-alpine` (lightweight, supports Node/TS scaffolding).
   - Project Mounting: Mount host project directory or `cwd` to `/workspace` in the container. Calculate relative paths for `cwd` within the workspace when applicable.
   - Container Naming: Assign a unique container name (`megacorp-sandbox-{pid}-{suffix}`) to avoid namespace collisions and facilitate selective cleanup.
3. **Timeout Lifecycle**: Wrap execution in `subprocess.TimeoutExpired` block. On timeout, run `docker rm -f <container_name>` (or `docker stop`) to prevent orphaned container leaks.
4. **Host Fallback Strategy**:
   - Fallback when Docker is unavailable (`_is_docker_available` returns False).
   - Fallback if container launch fails (exit code `125` returned by `docker run` or `FileNotFoundError` when executing the command).
   - Normal command failures (non-zero exit codes from the command itself, e.g. code 1) must NOT trigger host fallback, but be returned normally as a sandboxed run.
5. **Contract Return Values**:
   - Must return a dict: `{"cmd": cmd, "returncode": returncode, "stdout": stdout, "stderr": stderr, "sandboxed": True|False}`.

## Resolved Conflicts
1. **Container Cleanup on Timeout**:
   - *Conflict*: Explorer 1 recommends `docker stop -t 0 <name>`, Explorer 3 recommends `docker rm -f <name>`.
   - *Resolution*: Since `--rm` is used, `docker rm -f` or `docker kill` is more direct and guarantees cleanup immediately, whereas `docker stop` might have latency or fail if daemon is wedged. Let's use `docker rm -f <name>`.
2. **Path Mapping**:
   - *Conflict*: Explorer 1 maps the exact `cwd` to `/workspace` directly. Explorer 3 maps the parent project directory (`proj_dir`) to `/workspace` and computes the relative path inside the container.
   - *Resolution*: Map the project root directory (`project_dir(pid)`) to `/workspace` and compute the relative path inside the container as the working directory (`-w /workspace/relative_path`). If the requested `cwd` is outside `project_dir(pid)`, map `cwd` directly to `/workspace`. This maintains consistent project directory access (e.g. if a command needs to access sibling directories or project-level configurations).

## Dissenting Views
- None.

## Gaps
- None.
