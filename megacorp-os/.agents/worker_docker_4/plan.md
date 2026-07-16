# Plan to Fix Unit Tests in `test_docker_sandbox.py`

## Goal
Make `test_docker_sandbox.py` tests pass by patching `os.path.exists` to return `True` for fictional paths tested in `test_path_mapping_inside_project_root` and `test_path_mapping_outside_project_root`.

## Step-by-Step Plan

1. **Verify Current Test Failure**
   - Confirm that the unit tests indeed fail because of `FileNotFoundError` caused by `os.path.exists` validation in `tools.run_cmd`.
   - Since the permission prompt for running commands timed out, we will edit the file first, and then run/verify.

2. **Modify `test_docker_sandbox.py`**
   - In `test_path_mapping_inside_project_root`, add `patch('os.path.exists', return_value=True)` in the `with` block.
   - In `test_path_mapping_outside_project_root`, add `patch('os.path.exists', return_value=True)` in the `with` block.

3. **Run Unit Tests to Verify**
   - Try running `python -m unittest test_docker_sandbox.py` again.
   - Ensure all tests pass.

4. **Verify No Code Style / Lint Violations**
   - Ensure that the modified test file passes basic Python style and has no lint issues.

5. **Generate Reports**
   - Write a detailed report of the changes to `changes.md`.
   - Write a handoff report to `handoff.md`.
