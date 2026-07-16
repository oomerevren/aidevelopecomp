# Changes Report

This report summarizes the modifications made to address the Reviewers' critical feedback on Docker sandboxing and security boundary isolation.

## 1. Fix Windows Environment Variable Bug
**Target File**: `os/tools.py`
**Lines modified**: 147–150 (originally 143–144)
**Details**:
Inside `run_cmd`, when propagating host environment variables to the Docker command list using `-e`, we now check if the environment variable key starts with `=`. If it does, it is skipped.
```python
    for k, v in os.environ.items():
        if k.startswith('='):
            continue
        docker_cmd.extend(["-e", f"{k}={v}"])
```
**Rationale**:
Windows hosts utilize internal environment variables starting with `=` (such as `=C:`, `=D:`, and `=ExitCode`). Passing these to `docker run -e` causes Docker to exit with code 125, failing all sandboxed executions on Windows. Skipping them restores compatibility on Windows hosts.

## 2. Fix Directory Isolation Bypass
**Target File**: `os/tools.py`
**Lines modified**: 126–128 (added validation logic)
**Details**:
Added a check to verify that `host_mount` is contained within the parent directory of `proj_root` (the workspace root parent). If it lies outside of it, a `ValueError` is raised:
```python
    parent_dir = os.path.dirname(proj_root)
    if not host_mount.startswith(parent_dir + os.sep) and host_mount != parent_dir:
        raise ValueError("Directory to mount is outside the allowed project directory parent")
```
**Rationale**:
Prevents mounting directories outside the project parent, locking down the sandbox while still allowing legitimate paths (like `other_dir` nested under the same workspace parent) to pass.

## 3. Unit Tests Added
**Target File**: `test_docker_sandbox.py`
**Details**:
Added two tests:
- `test_path_mapping_completely_outside_project_parent`: Verifies that attempting to mount a path outside the project directory's parent throws a `ValueError`.
- `test_run_cmd_skips_windows_internal_env_vars`: Verifies that internal environment variables starting with `=` are filtered out and not propagated to the `docker` command line list.
