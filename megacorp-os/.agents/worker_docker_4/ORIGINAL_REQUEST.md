## 2026-07-16T11:47:16Z

You are the Worker. Your working directory is: c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\worker_docker_4
Your task is to update `test_docker_sandbox.py` in `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os` so that the unit tests pass.
Specifically:
- In `test_docker_sandbox.py`, the tests `test_path_mapping_inside_project_root` and `test_path_mapping_outside_project_root` mock `project_dir` to fictional paths. But because `os/tools.py` now strictly checks `os.path.exists`, these tests raise `FileNotFoundError`.
- Update these two tests in `test_docker_sandbox.py` to patch `os.path.exists` to return `True` (e.g. using `patch('os.path.exists', return_value=True)`).
- Run the tests to verify that `test_docker_sandbox.py` passes completely.
- Write your changes report to `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\worker_docker_4\changes.md` and handoff report to `handoff.md`.

MANDATORY INTEGRITY WARNING:
> DO NOT CHEAT. All implementations must be genuine. DO NOT
> hardcode test results, create dummy/facade implementations, or
> circumvent the intended task. A Forensic Auditor will independently
> verify your work. Integrity violations WILL be detected and your
> work WILL be rejected.
