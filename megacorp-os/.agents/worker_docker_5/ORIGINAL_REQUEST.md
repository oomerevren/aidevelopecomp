## 2026-07-16T11:52:53Z
You are the Worker. Your working directory is: c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\worker_docker_5
Your task is to update `os/tools.py` in `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os` to address the critical feedback from the Reviewers:

Specifically:
1. Fix the Windows Environment Variable Bug:
   - In `os/tools.py`, inside the `run_cmd` environment variables propagation loop, skip any environment variable name that starts with `=` (e.g. `=C:`, `=D:`, `=ExitCode` which are Windows internal variables):
     ```python
     for k, v in os.environ.items():
         if k.startswith('='):
             continue
         docker_cmd.extend(["-e", f"{k}={v}"])
     ```
   - This prevents `docker run` from failing with exit code 125 on Windows hosts.
2. Fix the Directory Isolation Bypass:
   - Verify that the resolved `host_mount` is contained within the parent of the project root (i.e. `PROJECT_ROOT`).
   - If `host_mount` is outside `os.path.dirname(proj_root)`, raise a `ValueError`:
     ```python
     parent_dir = os.path.dirname(proj_root)
     if not host_mount.startswith(parent_dir + os.sep) and host_mount != parent_dir:
         raise ValueError("Directory to mount is outside the allowed project directory parent")
     ```
   - This secures the sandbox mount while ensuring that `test_path_mapping_outside_project_root` (which maps `other_dir` under the same workspace parent) passes.
3. Keep the unified `DockerCommandList` and `shell=False` execution logic to ensure there are no divergent paths and the E2E/unit test assertions pass cleanly.
4. Run the tests to verify:
   `pytest tests/test_tier1_features.py` and `pytest test_docker_sandbox.py`

Write your changes report to `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\worker_docker_5\changes.md` and handoff report to `handoff.md`.

MANDATORY INTEGRITY WARNING:
> DO NOT CHEAT. All implementations must be genuine. DO NOT
> hardcode test results, create dummy/facade implementations, or
> circumvent the intended task. A Forensic Auditor will independently
> verify your work. Integrity violations WILL be detected and your
> work WILL be rejected.
