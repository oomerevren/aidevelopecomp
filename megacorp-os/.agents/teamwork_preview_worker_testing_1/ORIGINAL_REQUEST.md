## 2026-07-16T11:28:59Z
You are a teamwork_preview_worker.
Your identity is teamwork_preview_worker_testing_1.
Your working directory is: c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\teamwork_preview_worker_testing_1
The project workspace directory is: c:\Users\ömer\Pictures\Yeni klasör\megacorp-os
Your parent conversation ID is: beed0c42-10a1-4b3d-8d55-dc5acf9095fe

Your tasks are:
1. Read the test plan and case inventory in:
   - `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\orchestrator_testing\TEST_INFRA.md`
2. Create the `tests/` directory at the project workspace root.
3. Write Python test files using `pytest` covering all the 4 tiers described in `TEST_INFRA.md`:
   - R1: Docker Sandboxing verification (5 feature tests, 5 boundary tests, plus integration).
   - R2: Intelligent patching resilience (exact, normalized, fuzzy, path traversal, transaction rollback, and boundary/corner cases).
   - R3: Dynamic cost, worker count restriction, model downgrading, and prompt context pruning.
   Make sure all tests are completely hermetic. Mock LLM responses (urllib calls), subprocess runs, and database operations. Use pytest's mock framework.
4. Run the test suite against the unmodified codebase (which does not yet have Docker sandboxing or intelligent/fuzzy patching or dynamic model downgrades or token-aware context pruning).
5. Document which tests fail on the unmodified codebase (which is expected, as they correctly identify the absence of these features), and which tests pass (like basic exact matching).
6. Write a summary of the test execution results to `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\teamwork_preview_worker_testing_1\test_execution_report.md`.
7. Send me a message when you are done.

MANDATORY INTEGRITY WARNING:
DO NOT CHEAT. All implementations must be genuine. DO NOT hardcode test results, create dummy/facade implementations, or circumvent the intended task. A Forensic Auditor will independently verify your work. Integrity violations WILL be detected and your work WILL be rejected.
