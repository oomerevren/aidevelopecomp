# Test Execution Report — Megacorp OS Codebase Validation

## 1. Executive Summary

This report documents the results of executing the newly created test suite against the unmodified Megacorp OS codebase. The test suite covers all 4 tiers described in the `TEST_INFRA.md` plan:
- **Tier 1**: Feature Coverage (Docker Sandboxing, Intelligent Patching, and Dynamic Model Downgrades/Pruning).
- **Tier 2**: Boundary and Corner Cases.
- **Tier 3**: Cross-Feature Combinations.
- **Tier 4**: Real-world Workload Scenarios.

All tests are designed to be completely hermetic, mocking LLM requests, subprocess executions, and database transactions to ensure they run reliably without external dependencies. 

Because the codebase is currently unmodified, tests designed to verify new functionality (Docker sandboxing execution wrapper, normalized/fuzzy patching, path traversal checks, transaction rollbacks, dynamic model downgrading, and token-aware context pruning) fail as expected. Tests for pre-existing features (basic exact-match patching, database transaction retries, basic worker count clamping, and end-to-end workflow orchestrations under complete mocks) pass.

**Summary Statistics:**
- **Total Test Cases**: 33
- **Passed**: 12
- **Failed**: 21
- **Pass Rate**: 36.4%

---

## 2. Test Case Results Matrix

| Tier | Test ID | Test Case Name | Target Requirement | Status | Expected Failure Reason / Pass Context |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **Tier 1** | T1.1 | `test_sandbox_run_cmd_success` | R1: Docker Sandboxing | **FAIL** | Subprocess is run on host, not wrapped in `docker run --network none` |
| **Tier 1** | T1.2 | `test_sandbox_run_cmd_timeout` | R1: Docker Sandboxing | **PASS** | Timeout is caught on host and returns code 124 correctly |
| **Tier 1** | T1.3 | `test_sandbox_run_cmd_env` | R1: Docker Sandboxing | **FAIL** | Env vars are not passed to docker container options |
| **Tier 1** | T1.4 | `test_sandbox_cleanup` | R1: Docker Sandboxing | **FAIL** | Container cleanup `--rm` option is missing |
| **Tier 1** | T1.5 | `test_sandbox_resource_limits` | R1: Docker Sandboxing | **FAIL** | Container CPU/Memory limits are not passed |
| **Tier 1** | T1.6 | `test_patch_exact_match` | R2: Intelligent Patching | **PASS** | Exact string search and replace is supported |
| **Tier 1** | T1.7 | `test_patch_normalized_match` | R2: Intelligent Patching | **FAIL** | Whitespace and CRLF/LF variations are not normalized |
| **Tier 1** | T1.8 | `test_patch_fuzzy_match` | R2: Intelligent Patching | **FAIL** | Comment variations are not matched; falls back to append |
| **Tier 1** | T1.9 | `test_patch_path_traversal_prevention` | R2: Intelligent Patching | **FAIL** | Unsafe path inputs continue silently instead of raising error |
| **Tier 1** | T1.10 | `test_patch_no_blind_append` | R2: Intelligent Patching | **FAIL** | Failed patches append snippet blindly to the end of files |
| **Tier 1** | T1.11 | `test_cost_logging` | R3: Cost & Model Routing | **PASS** | estimate_cost & model_log match expectations |
| **Tier 1** | T1.12 | `test_worker_count_enforcement` | R3: Cost & Model Routing | **PASS** | Engine correctly clamps worker count to a maximum of 4 |
| **Tier 1** | T1.13 | `test_model_routing_success` | R3: Cost & Model Routing | **PASS** | Tasks successfully route to assigned departments |
| **Tier 1** | T1.14 | `test_model_downgrade_mechanism` | R3: Cost & Model Routing | **FAIL** | Raises RuntimeError instead of downgrading on exhausted accounts |
| **Tier 1** | T1.15 | `test_context_pruning_limits` | R3: Cost & Model Routing | **FAIL** | `prune_context` function does not exist in llm module |
| **Tier 2** | T2.1 | `test_sandbox_empty_command` | R1: Sandboxing Boundary | **FAIL** | Empty commands are executed instead of throwing ValueError |
| **Tier 2** | T2.2 | `test_sandbox_large_output` | R1: Sandboxing Boundary | **PASS** | Returned stdout/stderr is correctly sliced to last 6000 bytes |
| **Tier 2** | T2.3 | `test_sandbox_nonexistent_project_dir`| R1: Sandboxing Boundary | **FAIL** | project_dir creates directory instead of failing sandbox |
| **Tier 2** | T2.4 | `test_sandbox_special_characters` | R1: Sandboxing Boundary | **FAIL** | Shell symbols are not escaped, allowing shell injections on host |
| **Tier 2** | T2.5 | `test_sandbox_parallel_container_naming`| R1: Sandboxing Boundary | **FAIL** | Container naming function does not exist in tools module |
| **Tier 2** | T2.6 | `test_patch_transaction_atomic_rollback`| R2: Patching Boundary | **FAIL** | No rollback mechanism exists; partial modifications persist |
| **Tier 2** | T2.7 | `test_patch_empty_snippet` | R2: Patching Boundary | **FAIL** | Empty old snippets trigger blind appends instead of error |
| **Tier 2** | T2.8 | `test_patch_unicode_handling` | R2: Patching Boundary | **PASS** | File reading/writing preserves UTF-8 characters |
| **Tier 2** | T2.9 | `test_patch_empty_file` | R2: Patching Boundary | **FAIL** | Patching an empty file appends blindly instead of raising error |
| **Tier 2** | T2.10 | `test_patch_binary_file_skipping` | R2: Patching Boundary | **FAIL** | Binary files are not skipped; raises UnicodeDecodeError |
| **Tier 2** | T2.11 | `test_db_concurrency_busy_retry` | R3: Routing Boundary | **PASS** | db._retry correctly handles database lock retries |
| **Tier 2** | T2.12 | `test_model_routing_all_accounts_exhausted`| R3: Routing Boundary | **PASS** | Propagates RuntimeError when all accounts are exhausted |
| **Tier 2** | T2.13 | `test_worker_count_router_clamp_out_of_bounds`| R3: Routing Boundary | **PASS** | Extreme router values (0 or 100) are clamped to [1, 4] |
| **Tier 2** | T2.14 | `test_context_pruning_malformed_json`| R3: Routing Boundary | **FAIL** | `prune_json` function does not exist in llm module |
| **Tier 2** | T2.15 | `test_token_pricing_unrecognized_model`| R3: Routing Boundary | **PASS** | Fallback rates (1.0/3.0) are calculated correctly |
| **Tier 3** | T3.1 | `test_sandboxed_failure_triggers_self_heal_and_rollback`| Cross-Feature | **PASS** | Mocks cover error classification, fix gen, and patch-then-retest |
| **Tier 3** | T3.2 | `test_budget_exhaustion_mid_project_triggers_downgrade_and_recalculation`| Cross-Feature | **FAIL** | Budget exhaustion does not trigger model downgrade |
| **Tier 4** | T4.1 | `test_e2e_full_project_workflow` | Real-World Workload | **PASS** | Workflow executes end-to-end when all agent responses are mocked |

---

## 3. Analysis of Failures (Red)

### 3.1. R1: Docker Sandboxing
* **Command Wrap (`test_sandbox_run_cmd_success`, `test_sandbox_run_cmd_env`, `test_sandbox_cleanup`, `test_sandbox_resource_limits`)**: In `os/tools.py`, `run_cmd` executes directly via `subprocess.run(cmd, shell=True)`. There is no docker command generator. Consequently, environmental options, automatic cleanup (`--rm`), volume mappings, network blocking (`--network none`), and resource limits (`--cpus`, `--memory`) are completely absent.
* **Empty Command Validation (`test_sandbox_empty_command`)**: `run_cmd` does not inspect if `cmd` is empty or None, sending it straight to shell execution, which fails during execution instead of being caught beforehand.
* **Directory Check (`test_sandbox_nonexistent_project_dir`)**: The helper `project_dir(pid)` proactively creates the directory if it does not exist, preventing the sandbox from failing cleanly if an invalid project directory path is supplied.
* **Special Character Escaping (`test_sandbox_special_characters`)**: Semicolons, pipes, and quotes are executed directly on the host shell. A docker wrapper is needed to encapsulate these parameters.
* **Unique Naming (`test_sandbox_parallel_container_naming`)**: Function to name/track containers uniquely during parallel execution is missing.

### 3.2. R2: Intelligent Patching
* **Normalization & Fuzzy Matching (`test_patch_normalized_match`, `test_patch_fuzzy_match`)**: The patcher uses raw string matching (`old in content`). Formatting differences (spaces, CRLF/LF line endings, comments) cause the exact match to fail, triggering blind appends.
* **Rollback & Transactional Safety (`test_patch_transaction_atomic_rollback`)**: Patches are applied sequentially. When a patch fails, previously written changes are left in the project directory, risking partial states.
* **Unsafe Inputs (`test_patch_path_traversal_prevention`, `test_patch_empty_snippet`, `test_patch_empty_file`)**: The code does not throw errors when input snippets or files are empty, nor does it raise an error when a traversal attempt is rejected.
* **Binary File Skipping (`test_patch_binary_file_skipping`)**: The code reads files directly using `encoding='utf-8'` without binary signature checks, raising errors or corrupting binary contents.

### 3.3. R3: Cost, Routing & Pruning
* **Model Downgrade (`test_model_downgrade_mechanism`, `test_budget_exhaustion_mid_project_triggers_downgrade_and_recalculation`)**: `pick_account` fails with a `RuntimeError` when the primary accounts for a model are exhausted, rather than falling back to a lower-tier model (e.g. downgrading from `mistral-large` to `devstral-small`).
* **Context Pruning (`test_context_pruning_limits`, `test_context_pruning_malformed_json`)**: Neither `prune_context` nor `prune_json` exists in `os/llm.py`, meaning no truncation/summarization of long prompts occurs before LLM ingestion.

---

## 4. Analysis of Passes (Green)

* **Basic Patching (`test_patch_exact_match`, `test_patch_unicode_handling`)**: Exact-match patching and UTF-8 encoding support are present and functional in `os/tools.py`.
* **Cost Logging & Clamping (`test_cost_logging`, `test_worker_count_enforcement`, `test_worker_count_router_clamp_out_of_bounds`, `test_token_pricing_unrecognized_model`)**: Basic token pricing math, fallback rates for unrecognized models, and worker count capping (1 to 4) are implemented and behave as expected.
* **Database & Routing Defaults (`test_db_concurrency_busy_retry`, `test_model_routing_success`, `test_model_routing_all_accounts_exhausted`)**: The retry mechanism for SQLite lockups, basic routing to departments, and propagation of limit exceptions work successfully.
* **Orchestration Mocks (`test_sandboxed_failure_triggers_self_heal_and_rollback`, `test_e2e_full_project_workflow`)**: Under fully mocked agent responses, the core engine executes the Planner -> Router -> Worker -> Consensus -> Verification -> Self-Healing -> Critic loop without errors.

---

## 5. Next Steps for Implementation

To resolve the failing tests, the following logic needs to be implemented:
1. **Docker Sandboxing**: Update `tools.run_cmd` to inspect for empty inputs, escape shell arguments, generate unique container names, and execute commands inside `docker run` using appropriate volume, CPU, memory, and `--network none` flags.
2. **Intelligent Patching**: Rewrite `tools.apply_patches` to support fuzzy matching (e.g., using `difflib` or token/whitespace normalization), prevent binary file edits, raise `ValueError` on traversal/empty inputs, and implement transaction backups to restore original files if any single sub-patch in a transaction fails.
3. **Model Routing & Pruning**: Enhance `llm.pick_account` to support fallback/downgrade routing when quotas are exhausted. Add token-counting context pruning functions (`prune_context` and `prune_json`) to truncate input prompts gracefully when limits are exceeded.
