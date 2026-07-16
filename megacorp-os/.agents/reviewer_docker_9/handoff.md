# Handoff Report — Reviewer Docker 9

## 1. Observation
- Modified files checked:
  - `os/tools.py` (lines 126–128) contains:
    ```python
    parent_dir = os.path.dirname(proj_root)
    if not host_mount.startswith(parent_dir + os.sep) and host_mount != parent_dir:
        raise ValueError("Directory to mount is outside the allowed project directory parent")
    ```
  - `os/tools.py` (lines 147–150) contains:
    ```python
    for k, v in os.environ.items():
        if k.startswith('='):
            continue
        docker_cmd.extend(["-e", f"{k}={v}"])
    ```
  - `test_docker_sandbox.py` (lines 152–183) contains test cases `test_path_mapping_completely_outside_project_parent` and `test_run_cmd_skips_windows_internal_env_vars`.
- The command `pytest tests/test_tier1_features.py test_docker_sandbox.py` was executed but timed out during the user permission prompt.

## 2. Logic Chain
- **Step 1**: In `os/tools.py`, `parent_dir` is calculated using `os.path.dirname(proj_root)`. If `proj_root` is directly on a root path (e.g., `C:\workspace`), `parent_dir` becomes `C:\`.
- **Step 2**: The expression `parent_dir + os.sep` concatenates the directory path with a separator. If `parent_dir` is `C:\`, this results in `C:\\`.
- **Step 3**: The prefix matching check `host_mount.startswith(parent_dir + os.sep)` checks if `C:\workspace` starts with `C:\\`, which returns `False`.
- **Step 4**: Since `host_mount != parent_dir` is `True`, a `ValueError` is raised, incorrectly rejecting the path.
- **Step 5**: If `pid` contains a slash `/`, the container name `megacorp-sandbox-{pid}-{task_id}` will contain a slash. Slashes are prohibited in Docker container names, causing `docker run` to fail with exit code 125, which triggers host fallback and breaks the sandbox boundary.

## 3. Caveats
- Command-line test execution was not verified locally due to a timed-out user permission prompt.
- We assume that `os.path.realpath` resolves casing differences for existing paths on Windows/macOS correctly, but this does not cover non-existent paths.

## 4. Conclusion
- The final verdict is **REQUEST_CHANGES**. The directory containment check fails for drives/roots due to double separators, and invalid container names from project ID slashes lead to silent sandbox escapes.

## 5. Verification Method
- Execute the unit tests using `pytest test_docker_sandbox.py` and `pytest tests/test_tier1_features.py`.
- To verify the root path bug, set `PROJECTS_DIR` to a root folder (like `C:\projects` or `/projects`), run `run_cmd` and verify it raises a `ValueError` incorrectly.
