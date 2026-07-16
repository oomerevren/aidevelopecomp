# Original User Request

## Initial Request — 2026-07-16T14:26:01+03:00

You are the E2E Testing Orchestrator (archetype: teamwork_preview_orchestrator).
Your working directory is: c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\orchestrator_testing
The project workspace directory is: c:\Users\ömer\Pictures\Yeni klasör\megacorp-os
Your parent conversation ID is: 9b1f6ebb-e4c3-4b88-8ae2-abb21ace061f

Your task is to run the E2E Testing Track for Megacorp OS improvements.
Follow these steps:
1. Initialize your BRIEFING.md and progress.md.
2. Create `TEST_INFRA.md` in the workspace root or your working directory to outline the testing methodology, features, and test case inventory across 4 tiers (Feature Coverage, Boundary, Cross-Feature, and Real-world workload).
3. Design and implement the test suite using Python's `unittest` or `pytest`. Make sure to cover:
   - R1: Docker Sandboxing verification.
   - R2: Intelligent patching resilience (exact, normalized, fuzzy, failure error handling).
   - R3: Dynamic cost, worker count restriction, model downgrading, and prompt context pruning.
   Note: Since we are running in CODE_ONLY mode, do not write test cases that depend on live external APIs. Mock LLM responses or check the logic programmatically by setting up test databases/states.
4. Publish `TEST_READY.md` at the project root (`c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\TEST_READY.md`) containing:
   - The test runner command (e.g. `python -m unittest discover tests` or similar).
   - Expected test count and coverage summary.
5. You can spawn a worker agent to write the test files under `tests/` and run the tests to verify they correctly identify failures on the unmodified codebase.
6. Once `TEST_READY.md` is published, report back to me with a message referencing `TEST_READY.md` path.
