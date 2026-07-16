# E2E Test Infra: Megacorp OS Improvements

## Test Philosophy
- **Opaque-box and requirement-driven**: Test cases evaluate system behavior against requirements (R1, R2, R3) rather than verifying internal code structures directly.
- **Robustness and completeness**: Cover a wide range of boundary conditions, error handling, combinatorial paths, and full system workloads.
- **Hermeticity**: Run in a CODE_ONLY mock environment. Subprocesses, databases, and network calls are intercepted and simulated.

## Feature Inventory
| # | Feature | Requirement | Tier 1 (Feature) | Tier 2 (Boundary) | Tier 3 (Cross) | Tier 4 (Workload) |
|---|---------|-------------|:----------------:|:-----------------:|:--------------:|:-----------------:|
| 1 | Docker Sandboxing | R1: Command Sandbox | 5 | 5 | ✓ | ✓ |
| 2 | Intelligent Patching | R2: Patch Resilience | 5 | 5 | ✓ | ✓ |
| 3 | Dynamic Cost, Workers, Downgrade & Pruning | R3: Cost & Model routing | 5 | 5 | ✓ | ✓ |

## Test Architecture
- **Test Runner**: `pytest`
- **Test Locations**: All test files are located under `tests/` at the project workspace root.
- **Execution Command**: `pytest tests/` or `python -m pytest tests/`

---

## Test Case Inventory

### Tier 1 - Feature Coverage (≥5 per feature)
1. **Docker Sandboxing (R1)**:
   - `test_sandbox_run_cmd_success`: Verifies `run_cmd` wraps and executes a command inside a docker container with volume mapping and `--network none`.
   - `test_sandbox_run_cmd_timeout`: Verifies that timeout inside the Docker container is caught and exit code 124 is returned.
   - `test_sandbox_run_cmd_env`: Verifies correct environment variables are passed to the container.
   - `test_sandbox_cleanup`: Verifies that any spawned containers are cleaned up.
   - `test_sandbox_resource_limits`: Verifies cpu/memory restriction flags are passed.
2. **Intelligent Patching (R2)**:
   - `test_patch_exact_match`: Verifies patching when target match is exact.
   - `test_patch_normalized_match`: Verifies patching when lines match after collapsing spaces and removing `\r` (Windows vs. Unix).
   - `test_patch_fuzzy_match`: Verifies patching with slight line variations or comments (indents preserved).
   - `test_patch_path_traversal_prevention`: Verifies absolute/relative path traversal checks block unsafe patches.
   - `test_patch_no_blind_append`: Verifies that a patch does not append blindly to the file when matching fails.
3. **Dynamic Cost, Workers, Downgrade & Pruning (R3)**:
   - `test_cost_logging`: Verifies LLM prompt/completion token pricing computes and logs correct USD value to DB.
   - `test_worker_count_enforcement`: Verifies parallel worker execution respects department limits (max 4).
   - `test_model_routing_success`: Verifies correct routing based on department types.
   - `test_model_downgrade_mechanism`: Verifies high-tier model requests downgrade to cheaper alternatives when quotas are exhausted.
   - `test_context_pruning_limits`: Verifies context pruning keeps imports and error context under limit, replacing the middle block with a warning.

### Tier 2 - Boundary & Corner Cases (≥5 per feature)
1. **Docker Sandboxing (R1)**:
   - `test_sandbox_empty_command`: Verifies running an empty or null command returns an error.
   - `test_sandbox_large_output`: Verifies command producing massive stdout is truncated correctly without blowing up memory.
   - `test_sandbox_nonexistent_project_dir`: Verifies sandbox fails cleanly if the project directory does not exist.
   - `test_sandbox_special_characters`: Verifies command strings containing quotes, shell piping, and special symbols are escaped safely.
   - `test_sandbox_parallel_container_naming`: Verifies concurrent tasks have unique container names.
2. **Intelligent Patching (R2)**:
   - `test_patch_transaction_atomic_rollback`: Verifies multi-file patch rollback when a single sub-patch fails.
   - `test_patch_empty_snippet`: Verifies behavior when old or new snippet is empty.
   - `test_patch_unicode_handling`: Verifies patching files with UTF-8 characters.
   - `test_patch_empty_file`: Verifies patching an empty file behaves correctly.
   - `test_patch_binary_file_skipping`: Verifies that binary files are not patched.
3. **Dynamic Cost, Workers, Downgrade & Pruning (R3)**:
   - `test_db_concurrency_busy_retry`: Verifies database transaction retry on `SQLITE_BUSY`.
   - `test_model_routing_all_accounts_exhausted`: Verifies error propagation when all accounts are exhausted and no fallback is left.
   - `test_worker_count_router_clamp_out_of_bounds`: Verifies clamped behavior (to 1 or 4) when router returns extreme limits (e.g. 0 or 100).
   - `test_context_pruning_malformed_json`: Verifies pruning JSON structure does not produce syntactically invalid JSON.
   - `test_token_pricing_unrecognized_model`: Verifies fallback to default rates when pricing doesn't recognize a model ID.

### Tier 3 - Cross-Feature Combinations
- `test_sandboxed_failure_triggers_self_heal_and_rollback`: Fails a build command inside the Docker sandbox, which triggers the self-healing loop. The self-healing loop attempts patch generation. If a patch fails, it rolls back; if it succeeds, it rebuilds in the sandbox.
- `test_budget_exhaustion_mid_project_triggers_downgrade_and_recalculation`: Run a multi-stage project where a task exhausts account budget, forcing subsequent tasks to dynamically downgrade model usage and log at cheaper rates.

### Tier 4 - Real-World Workload Scenarios
- `test_e2e_full_project_workflow`: Spawns a full mock project execution (Planner -> Router -> Parallel Workers -> Consensus -> Sandboxed Verification -> Self-Healing -> Critic -> Database status commit). Verify everything completes end-to-end and audit logs are fully written.
