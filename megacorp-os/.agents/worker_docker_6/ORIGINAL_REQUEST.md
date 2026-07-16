## 2026-07-16T11:58:37Z
You are the Worker. Your working directory is: c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\worker_docker_6
Your task is to implement the three fixes suggested by Reviewer 9 in the workspace: `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os`.

Specifically:
1. Path separator doubling on root directories (Finding 1):
   - In `os/tools.py` inside `run_cmd`, replace the host mount parent directory check with:
     ```python
     parent_dir = os.path.dirname(proj_root)
     parent_dir_sep = parent_dir if parent_dir.endswith(os.sep) else parent_dir + os.sep
     if not host_mount.startswith(parent_dir_sep) and host_mount != parent_dir:
         raise ValueError("Directory to mount is outside the allowed project directory parent")
     ```
2. Container name sanitization for project IDs with slashes/special characters (Finding 2):
   - Import `re` at the top of `os/tools.py`.
   - Update `get_container_name` to sanitize `pid` using `re.sub(r'[^a-zA-Z0-9_.-]', '_', str(pid))` before constructing the container name:
     ```python
     def get_container_name(pid, task_id):
         sanitized_pid = re.sub(r'[^a-zA-Z0-9_.-]', '_', str(pid))
         return f"megacorp-sandbox-{sanitized_pid}-{task_id}"
     ```
3. Test suite isolation/flakiness (Finding 3):
   - Update `tests/conftest.py` to add an autouse fixture that resets the docker cache before each test run:
     ```python
     import pytest
     @pytest.fixture(autouse=True)
     def reset_docker_cache():
         try:
             import tools
             tools._DOCKER_AVAILABLE = None
         except Exception:
             pass
     ```
4. Verify by running the tests.

Write your changes report to `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\worker_docker_6\changes.md` and handoff report to `handoff.md`.

MANDATORY INTEGRITY WARNING:
> DO NOT CHEAT. All implementations must be genuine. DO NOT
> hardcode test results, create dummy/facade implementations, or
> circumvent the intended task. A Forensic Auditor will independently
> verify your work. Integrity violations WILL be detected and your
> work WILL be rejected.
