# Codebase Investigation & E2E Testing Strategy Report

**Prepared by:** `teamwork_preview_explorer_testing_1`  
**Working Directory:** `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\teamwork_preview_explorer_testing_1`  
**Target Project:** MEGACORP-AI OS  
**Status:** Read-only Investigation and Testing Strategy Complete  

---

## 1. Executive Summary

This report documents a deep-dive, read-only architectural scan of the MEGACORP-AI OS codebase, specifically analyzing local command execution (`run_cmd`), patch application (`apply_patches`), and LLM routing and token management policies (`llm.py` and `engine.py`). 

Key findings reveal that command execution lacks sandboxing, patch application is prone to syntax corruption and lacks transactional integrity, model routing lacks dynamic downgrading when account quotas are exhausted, and prompt context pruning relies on fragile raw-character slicing.

To address these findings and support secure, robust implementation, this report details a **4-Tier E2E Testing Strategy** designed to verify these components programmatically under mocked conditions (no external API calls or host execution dependencies).

---

## 2. Codebase Scan & Deep-Dive Analysis

### R1: Command Execution & Docker Sandboxing (`tools.py`)

#### Current Implementation Analysis
In `os/tools.py` (lines 40-48), the function `run_cmd` is implemented as:
```python
def run_cmd(pid, cmd, timeout=120, cwd=None):
    """Komut proje klasorunde calistirir. stdout/stderr/returncode doner."""
    cwd = cwd or project_dir(pid)
    try:
        r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return {"cmd":cmd, "returncode":r.returncode, "stdout":r.stdout[-6000:], "stderr":r.stderr[-6000:]}
    except subprocess.TimeoutExpired as e:
        return {"cmd":cmd, "returncode":124, "stdout":(e.stdout or "")[-3000:], "stderr":f"TIMEOUT after {timeout}s\n" + (e.stderr or "")}
```

#### Key Vulnerabilities & Limitations
1. **No Isolation**: The command executes directly on the host system using `subprocess.run(shell=True)`. Any malicious or poorly-generated code can read/write arbitrary host files, open reverse shells, or execute dangerous commands (e.g., `rm -rf /`).
2. **Resource Exhaustion**: Although a timeout is configured, a subprocess can spawn detached background processes that consume 100% CPU/Memory, leaking resources on the host.
3. **Network Access**: Subprocesses inherit host network access. If the system is operating in a secure or "code-only" mode, the executed code could still communicate externally.

#### Docker Sandboxing Integration Points
To achieve isolation, Docker sandboxing must be integrated within `run_cmd` or via a dedicated container runner. 
- **Image Choice**: A lightweight, pre-configured image (e.g., `node:20-alpine` or a custom alpine image containing Node.js, Python, and Git) should be used.
- **Volume Mounting**: The host project directory (`project_dir(pid)`) should be mounted read-write to a workspace folder in the container (e.g., `-v <host_path>:/workspace -w /workspace`).
- **Network Constraints**: The container must be run with `--network none` to prevent data exfiltration.
- **Resource Constraints**: Strict limits should be applied (e.g., `--memory="512m" --cpus="1.0"`).
- **Lifecycle Optimization (Pooling)**: Spawning a new container via `docker run` for every command introduces a 1–2 second overhead. Instead:
  1. Spin up a single, persistent daemonized container for each project (`PRJ_...`) on demand:
     `docker run -d --name <pid> -v <host_path>:/workspace -w /workspace --network none --memory="512m" <image> tail -f /dev/null`
  2. Execute commands inside this container:
     `docker exec <pid> sh -c "<cmd>"`
  3. Clean up the container when the project execution completes (e.g., in `run_project` in `engine.py`).

---

### R2: Patch Application & Intelligent Patching (`tools.py`)

#### Current Implementation Analysis
In `os/tools.py` (lines 49-72), `apply_patches` executes a simple string replacement:
```python
def apply_patches(pid, patches):
    """patches: [{file, old_snippet, new_snippet}]
    Basit string-replace patch uygular."""
    root = project_dir(pid)
    applied = []
    for pt in patches:
        target = os.path.normpath(os.path.join(root, pt['file']))
        if not target.startswith(root): continue
        if not os.path.exists(target):
            continue
        with open(target,'r',encoding='utf-8') as f: content = f.read()
        old = pt.get('old_snippet','')
        new = pt.get('new_snippet','')
        if old and old in content:
            content = content.replace(old, new, 1)
            with open(target,'w',encoding='utf-8') as f: f.write(content)
            applied.append({"file":pt['file'],"status":"replaced"})
        else:
            # fuzzy: append to end (not great but best effort)
            if new:
                content += "\n\n// === MEGACORP AUTO-PATCH ===\n" + new + "\n"
                with open(target,'w',encoding='utf-8') as f: f.write(content)
                applied.append({"file":pt['file'],"status":"appended"})
    return applied
```

#### Deficiencies & Failure Modes
1. **Blind Appending**: If `old_snippet` is not found, the code blindly appends `new_snippet` to the end of the file. In structured source files (JSON, Python, TypeScript, etc.), this invalidates structural syntax (e.g., appending a function outside of class curly braces or after JSON object closing brackets).
2. **Whitespace/Line-Ending Mismatches**: Windows vs. Unix line endings (`\r\n` vs. `\n`) or minor indentation mismatches cause the `old in content` exact check to fail, triggering the destructive blind append.
3. **Directory Traversal Prefix Vulnerability**: The security check `target.startswith(root)` is string-based. If `root` is `/foo/bar` and `target` is `/foo/bar-baz/malicious.txt`, the check succeeds. It must be updated to `target == root or target.startswith(root + os.sep)`.
4. **No Transactional Integrity**: If a patch contains changes to 3 files, and the 3rd file fails to match, the first 2 files remain permanently modified. There is no rollback mechanism.

#### Refactoring Requirements for Intelligent Patching
An intelligent patching subsystem must implement:
1. **Exact Matching**: Attempts exact substring matching.
2. **Normalized Matching**: Compares files and snippets by ignoring carriage returns (`\r`), stripping trailing whitespace per line, and collapsing duplicate inline spaces/tabs.
3. **Fuzzy Matching**: Uses unified diff patch parsers or line-by-line similarity algorithms (e.g., using `difflib.SequenceMatcher` or a sliding window edit-distance) to locate the target block even if minor comments, lines, or indentations differ. If fuzzy matching locates the block, it applies the changes while preserving original indentation.
4. **Rollback & Failure Handling**:
   - The engine must backup all affected files prior to applying any patches.
   - If any patch in the set fails to match (even fuzzy), the transaction aborts, a `PatchApplicationError` is raised, and all backups are restored. Blind appending must be prohibited.

---

### R3: Cost, Workers, Routing, and Pruning (`llm.py` & `engine.py`)

#### Cost Tracking & Daily limits
- **Token Pricing**: In `llm.py` (lines 63-71), prices are hardcoded in `estimate_cost` for only three models (`mistral-large-2411`, `codestral-2501`, `devstral-small`). Other models fall back to a default price of $1/$3 per 1M input/output tokens.
- **Limit Checks**: In `pick_account` (lines 36-61), the system retrieves the daily cost limits (e.g., `$5.00` for accounts 1 and 2, `$3.00` for account 3, `$2.00` for account 4). It checks if `used['cost'] < limit * 0.95`. If an account is near its limit, it tries the next candidate account in the routing rule. If all candidate accounts are exhausted, it falls back to local Ollama or the mock stub.

#### Worker Count Restrictions
- **Allocation**: In `engine.py` (lines 17-30), `WORKER_COUNT_BY_DEPT` limits workers (e.g., `engineering` has 4, `design` has 3, `qa` has 3, and others have 1).
- **Enforcement**: In `execute_task` (lines 68-71), the system asks the router agent for `parallel_agents`. It defaults to the department limit if not specified, and clamps the count strictly using `n_workers = max(1, min(4, n_workers))`. A loop then executes `n_workers` parallel worker calls.

#### Model Routing and Downgrading
- **Current Fallback**: If all assigned accounts for a model are exhausted, `pick_account` falls back directly to `local_ollama` or `mock_stub`.
- **Ideal Dynamic Downgrade**: If an expensive model (e.g., `mistral-large`) has no accounts remaining with quota, the system should dynamically select a cheaper candidate model (e.g., `codestral` or `devstral`) that *does* have accounts with remaining budget, rather than failing or falling back to a local model which may not be running.

#### Context Pruning
- **Current Character Slicing**:
  - `llm.py` slices recalled vector memory snippets to `[:800]` characters.
  - `engine.py` slices department memory: `json.dumps(...)[:4000]` (breaks JSON formatting).
  - `engine.py` slices written file context for self-healing: `fh.read()[-3000:]` (keeps only the end of the file, losing headers and imports).
  - `engine.py` slices critic inputs: `f["content"][:3000]`.
- **Ideal Token-Aware Pruning**:
  - Implement a token-counting utility (e.g., estimating ~4 characters per token or using a fast regex/tokenizer).
  - Implement structural pruning:
    - For source code: Retain top imports, and crop the middle sections of classes/functions not relevant to the target error, replacing them with a structured comment (e.g., `// ... [Pruned 150 lines] ...`).
    - For JSON configurations/states: Prune list sizes or omit non-essential dictionary keys rather than slicing raw characters.

---

## 3. Detailed 4-Tier E2E Testing Strategy

This E2E testing strategy is structured across 4 distinct Tiers to cover basic features, boundaries, combinations, and full workloads. All tests are designed to run using mocks, eliminating any reliance on live external APIs.

```
+-----------------------------------------------------------------------+
|                 Tier 4: Real-World Workload Scenarios                 |
|  (Full mock project: Planner -> Router -> Parallel Workers ->         |
|   Consensus -> Sandbox runs -> Failure -> Self-Heal -> Critic -> Done)|
+------------------------------------+----------------------------------+
                                     |
                                     v
+-----------------------------------------------------------------------+
|               Tier 3: Cross-Feature Combinations                      |
|  (e.g., Failed Sandboxed Test -> Self-Healing Patches -> Rollback)    |
+------------------------------------+----------------------------------+
                                     |
                                     v
+-----------------------------------------------------------------------+
|               Tier 2: Boundary & Corner Cases                        |
|  (e.g., Limit Exhaustion, Clamping, Empty Context, Patch Rollbacks)   |
+------------------------------------+----------------------------------+
                                     |
                                     v
+-----------------------------------------------------------------------+
|               Tier 1: Feature Coverage (Unit & Integration)           |
|  (Docker Sandboxing, Intelligent Patching, Cost, Workers, Pruning)    |
+-----------------------------------------------------------------------+
```

### Tier 1: Feature Coverage

#### Test Case 1.1: Docker Sandboxing Command Execution
*   **Objective**: Verify that `run_cmd` properly formats and executes commands within a isolated Docker environment.
*   **Input**: `pid="PRJ_001"`, `cmd="npm test"`, `timeout=180`.
*   **Mock Setup**: Mock `subprocess.run`. Programmatically return returncode `0`, stdout `"All tests passed"`, and stderr `""`.
*   **Expected Behavior**: The runner executes:
    `docker exec -w /workspace PRJ_001 sh -c "npm test"`
    or spins up a new container with volume mapping and resource limits.
*   **Verification**: Assert that the mock `subprocess.run` was called with a list containing `docker exec` (or `docker run`), volume flags mapping to the project path, `--network none`, memory restrictions, and the target command. Verify return value matches mocked output.

#### Test Case 1.2: Intelligent Patching Matching and Normalization
*   **Objective**: Verify exact matching, whitespace/newline normalization, and line-ending compatibility.
*   **Input File Content**: `const hello = "world";\r\nconsole.log(hello);\r\n`
*   **Patch Snippet**: `old_snippet: "console.log(hello);"` (LF endings, minor trailing spacing), `new_snippet: "console.log('patched');"`
*   **Expected Output**: The patch is applied successfully. The resulting file preserves carriage return characters (`\r\n`) and doesn't blindly append.
*   **Verification**: Read the file after patch execution. Confirm exact replacement at the correct line. Verify that status returned is `"replaced"`.

#### Test Case 1.3: Cost Tracking & Accumulation
*   **Objective**: Ensure cost estimates are calculated correctly based on input/output tokens and logged in the database.
*   **Input**: Call `chat` with a mock response representing 1,500 input tokens and 500 output tokens using `mistral-large-2411`.
*   **Expected Cost**: 
    $$\text{Cost} = \left(\frac{1500}{1000000}\right) \times 2.0 + \left(\frac{500}{1000000}\right) \times 6.0 = 0.003 + 0.003 = 0.006 \text{ USD}$$
*   **Verification**: Query the mock database table `model_usage` and confirm the row exists with `cost_usd = 0.006`. Verify `model_usage_today` returns this value.

#### Test Case 1.4: Worker Allocation Clamping
*   **Objective**: Verify the engine requests routing info and allocates parallel worker agents within bounds.
*   **Input**: Router agent returns `parallel_agents: 3` for `engineering` task type.
*   **Expected Behavior**: Spawns exactly 3 parallel worker agent calls.
*   **Verification**: Mock `worker_agent` and verify that the call count to `worker_agent` is exactly 3, passing `parallel_idx` from `0` to `2`.

#### Test Case 1.5: AST-Aware Context Pruning
*   **Objective**: Ensure that a large source file passed to self-healing is pruned by removing the middle section of unaffected functions instead of raw character slicing.
*   **Input**: A 1,000-line source file with a compiler error on line 850.
*   **Expected Output**: The pruned context retains the top-level imports (lines 1-30), truncates lines 31-800 into `// ... [Pruned 770 lines] ...`, and includes lines 801-1000.
*   **Verification**: Assert that the system prompt passed to the mock LLM contains the imports, the prune placeholder, the error lines, and has a token count under the threshold (e.g., < 4,000 tokens).

---

### Tier 2: Boundary & Corner Cases

#### Test Case 2.1: Transactional Patch Failure and Rollback
*   **Objective**: Verify that if a multi-file patch contains a failing patch, all successfully applied patches in that transaction are rolled back.
*   **Input Patches**:
    1.  `file_1.ts`: replace `const a = 1;` with `const a = 10;` (Match exists)
    2.  `file_2.ts`: replace `const b = 2;` with `const b = 20;` (Match does not exist)
*   **Expected Behavior**: The function aborts, throws `PatchApplicationError`, and restores `file_1.ts` to its original content.
*   **Verification**: Check contents of both files. Confirm that `file_1.ts` remains `const a = 1;`. Check that all `.bak` temporary files are cleaned up.

#### Test Case 2.2: Extreme Worker Limits
*   **Objective**: Verify the engine handles unexpected router response values for workers.
*   **Input Router Output**: `parallel_agents: 0` or `10`.
*   **Expected Behavior**: Clamps to `1` (for `0`) and `4` (for `10`), executing within bounds without crashing.
*   **Verification**: Assert `n_workers` is clamped to range `[1, 4]` and task runs successfully with the clamped worker count.

#### Test Case 2.3: Limit Exhaustion & Dynamic Model Downgrading
*   **Objective**: Verify failover to a cheaper model when all account budgets for a high-tier model are exhausted.
*   **Setup**: Mock `model_usage_today` to return `cost = 4.95` for `openrouter_acct1` and `openrouter_acct2` (limit is 5.0).
*   **Input**: Call `chat` requesting `mistral-large` (which routes to `acct1` and `acct2`).
*   **Expected Behavior**: Since high-tier accounts are exhausted, the router downgrades the request to use `codestral` or `devstral` on `openrouter_acct3` or `openrouter_acct4` instead of failing.
*   **Verification**: Capture the model code passed to the LLM backend mock; verify it is the downgraded model. Confirm that cost estimation logs the cheaper model price in the database.

#### Test Case 2.4: Out-of-Quota (All Accounts Exhausted)
*   **Objective**: Ensure the system handles complete quota exhaustion gracefully when Ollama fallback is also unavailable.
*   **Setup**: Mock `model_usage_today` to return costs exceeding limits for all accounts (1-4). Mock `_ollama_available` to return `False`.
*   **Expected Behavior**: Raises `RuntimeError` stating that all accounts have exceeded their daily limits, and logs the event to the audit table.
*   **Verification**: Assert `RuntimeError` is raised. Verify database audit log contains a `limit_exhausted` event.

---

### Tier 3: Cross-Feature Combinations

#### Test Case 3.1: Sandboxed Execution Failure Triggers Self-Healing and Rollback Patching
*   **Objective**: Validate the flow where a sandboxed run fails, leading to self-healing, patch generation, applying a patch, and re-running.
*   **Scenario Steps**:
    1.  `worker_agent` outputs code with a syntax error.
    2.  The code is written to `src/index.ts`.
    3.  `run_cmd` executes `npm run build` inside the Docker sandbox, returning exit code `1` and a compiler error in `stderr`.
    4.  `error_classifier` identifies it as a `syntax` error.
    5.  `fix_generator` produces a patch.
    6.  `apply_patches` applies the patch.
    7.  `run_cmd` runs the build again inside the sandbox, which now returns exit code `0`.
*   **Verification**: Assert that `run_cmd` was called inside the sandbox multiple times. Verify that the files were patched correctly, the critic approved the final code, and the task status was marked as `done`.

#### Test Case 3.2: Limit Changes Triggering Downstream Downgrading and Cost Recalculation
*   **Objective**: Ensure that midway through a project execution, hitting a limit on an account triggers downgrading for subsequent tasks, altering the downstream cost profile.
*   **Scenario Steps**:
    1.  Task 1 runs an expensive architecture job, costing `$0.06` on `openrouter_acct1`.
    2.  `openrouter_acct1` daily usage reaches `$4.98` (threshold is `$5.00`).
    3.  Task 2 (backend coding) starts. It requests `mistral-large` on `acct1`.
    4.  `pick_account` detects `acct1` is near its limit, bypasses it, and routes the request to a cheaper model (`devstral-small`) on `acct3`.
    5.  Task 2 cost is calculated based on `devstral-small` prices.
*   **Verification**: Assert that Task 1 and Task 2 successfully completed. Confirm that the model logged for Task 2 is `devstral-small` and that the cost assigned to Task 2 in the database matches the cheaper model rates.

---

### Tier 4: Real-World Workload Scenarios

#### Test Case 4.1: End-to-End Mock Project Execution
*   **Objective**: Verify the entire lifecycle of a multi-task project, incorporating routing, parallel workers, consensus evaluation, sandboxed command verification, self-healing, critic review, and final audit trails.

```
                         [Start run_project]
                                 |
                                 v
                         [ planner_agent ]
                        (Generate 3 tasks)
                                 |
                                 v
                        [ Loop Over Tasks ]
                                 |
        +------------------------+------------------------+
        |                                                 |
        v                                                 v
  [Task 1: Architecture]                         [Task 2: Backend]
  - Pick Model: mistral-large                    - Pick Model: mistral-large
  - Spawn 4 parallel workers                     - Spawn 3 parallel workers
  - run consensus_agent                          - run consensus_agent
  - Write files & setup scaffold                 - Write files
  - run_cmd inside sandbox -> OK                 - run_cmd inside sandbox -> FAIL (1st try)
  - critic_agent approved                        - selfheal classifies & generates patch
  - Mark task as "done"                          - apply_patches (Transactional) -> OK
                                                 - run_cmd inside sandbox -> OK (2nd try)
                                                 - critic_agent approved
                                                 - Mark task as "done"
                                                          |
                                                          v
                                                 [Task 3: Testing]
                                                 - Pick Model: mistral-large (Quota Exceeded!)
                                                 - System downgrades to codestral-2501 (acct4)
                                                 - Spawn 2 parallel workers
                                                 - Run consensus & write files
                                                 - run_cmd inside sandbox -> OK
                                                 - critic_agent approved
                                                 - Mark task as "done"
                                                          |
                                                          v
                                                 [Finish run_project]
                                                 - Project marked "MONITORING"
                                                 - Full audit log recorded
```

*   **Mock Setup**:
    1.  `planner_agent`: Returns a 3-task graph (`T1: architecture`, `T2: backend`, `T3: test` depending on `T1` and `T2`).
    2.  `router_agent`:
        - `T1` -> engineering, `parallel_agents: 4`
        - `T2` -> engineering, `parallel_agents: 3`
        - `T3` -> qa, `parallel_agents: 2`
    3.  `worker_agent`: Returns valid mock file JSON payloads.
    4.  `consensus_agent`: Selects `Agent_A` (index 0) as the winner.
    5.  `critic_agent`: Approves code outputs with a score of `85`.
    6.  `run_cmd`:
        - For `T1`: returns exit code `0` (Success).
        - For `T2`: on the first call, returns exit code `1` (Failure) with compilation errors in stderr. On subsequent calls (after patch), returns exit code `0` (Success).
        - For `T3`: returns exit code `0` (Success).
    7.  `error_classifier` and `fix_generator`: Return a valid mock patch for `T2` error.
    8.  `llm.py` API Call: Set the usage limit for `openrouter_acct1` to trigger a downgrade during `T3`.
*   **Execution Flow**:
    - Call `run_project("Bir SaaS projesi uret", title="E2E Mock SaaS")`.
*   **Verification & Assertions**:
    - Verify the project final status in `projects` database table is `"MONITORING"`.
    - Verify that all three tasks (`T1`, `T2`, `T3`) have status `"done"` in the `tasks` table.
    - Confirm the file `projects/PRJ_.../package.json` exists and was scaffolded.
    - Confirm that Task 2 has a recorded audit entry for `selfheal` containing `attempt_1` and `patches_applied`.
    - Verify that Task 3 model was downgraded to `codestral` (using `acct4`), while Tasks 1 and 2 utilized `mistral-large`.
    - Confirm that git logs show three commits matching the completed tasks.

---

## 4. Programmatic Verification & Mocking Blueprint

To implement the E2E tests, the following pytest blueprint demonstrates how to mock the environment (filesystem, databases, subprocesses, and HTTP requests) to execute the tests safely and repeatably.

### pytest Mock Setup Example

```python
import pytest
import os
import json
import sqlite3
import subprocess
from unittest.mock import MagicMock, patch

# --- Fixtures ---

@pytest.fixture
def mock_db(tmp_path):
    """Initializes a temporary SQLite database to avoid modifying production databases."""
    db_file = tmp_path / "megacorp_test.db"
    conn = sqlite3.connect(str(db_file))
    
    # Run schema setup
    from db_init import SQLITE_SCHEMA, _seed_defaults
    conn.executescript(SQLITE_SCHEMA)
    _seed_defaults(conn.execute, placeholder="?")
    conn.commit()
    
    with patch("db.DB_PATH", str(db_file)), \
         patch("db_init.DB_PATH", str(db_file)):
        yield conn
    conn.close()

@pytest.fixture
def mock_project_dir(tmp_path):
    """Redirects the project directory to a temporary path."""
    proj_dir = tmp_path / "projects"
    proj_dir.mkdir()
    with patch("tools.PROJECT_ROOT", str(proj_dir)):
        yield proj_dir

@pytest.fixture
def mock_subprocess():
    """Mocks subprocess.run to intercept host command execution."""
    with patch("subprocess.run") as mock_run:
        yield mock_run

@pytest.fixture
def mock_urllib():
    """Mocks urllib.request.urlopen to simulate LLM HTTP calls."""
    with patch("urllib.request.urlopen") as mock_open:
        yield mock_open

# --- Test Implementations ---

def test_docker_sandboxing_cmd(mock_subprocess, mock_project_dir):
    """Tier 1: Verify command execution formatting for Docker sandboxing."""
    from tools import run_cmd
    
    # Configure mock return value
    mock_res = MagicMock()
    mock_res.returncode = 0
    mock_res.stdout = "Build successful"
    mock_res.stderr = ""
    mock_subprocess.return_value = mock_res
    
    # In a real sandboxed run_cmd, command is wrapped:
    # "docker run --rm -v <host>:/workspace -w /workspace --network none node:20-alpine npm run build"
    pid = "PRJ_TEST_123"
    cmd = "npm run build"
    
    result = run_cmd(pid, cmd)
    
    assert result["returncode"] == 0
    assert "Build successful" in result["stdout"]
    
    # Check that subprocess.run was called with docker configurations
    called_args = mock_subprocess.call_args[0][0]
    # If the command executes in Docker, check parameters:
    assert any("docker" in arg for arg in called_args)
    assert any("--network" in arg for arg in called_args)

def test_intelligent_patch_transactional_rollback(mock_project_dir):
    """Tier 2: Verify transactional patch application rolls back files on failure."""
    from tools import apply_patches, write_files
    
    pid = "PRJ_PATCH_TEST"
    # Create test files
    write_files(pid, [
        {"path": "file1.ts", "content": "const x = 1;\n"},
        {"path": "file2.ts", "content": "const y = 2;\n"}
    ])
    
    # Try applying two patches; the second one should fail matching
    patches = [
        {"file": "file1.ts", "old_snippet": "const x = 1;", "new_snippet": "const x = 100;"},
        {"file": "file2.ts", "old_snippet": "NON_EXISTENT_CONTENT", "new_snippet": "const y = 200;"}
    ]
    
    # In refactored transactional patching, this throws PatchApplicationError
    with pytest.raises(Exception) as exc_info:
        apply_patches(pid, patches)
    
    # Assert rollback: file1.ts content must remain unchanged (not updated to 100)
    with open(os.path.join(mock_project_dir, pid, "file1.ts"), "r") as f:
        content_1 = f.read()
    assert content_1 == "const x = 1;\n"

def test_model_downgrade_on_limit_exhaustion(mock_db, mock_urllib):
    """Tier 2: Verify that accounts exceeding cost limits route to cheaper fallback models."""
    from db import model_log, mem_set
    from llm import pick_account
    
    # Log usage that exceeds daily limit ($5.00) for openrouter_acct1 and openrouter_acct2
    model_log("openrouter_acct1", "mistralai/mistral-large-2411", 1000000, 1000000, 8.0) # $8 cost
    model_log("openrouter_acct2", "mistralai/mistral-large-2411", 1000000, 1000000, 8.0) # $8 cost
    
    # Let's request account for "planner" task (usually routed to mistral-large)
    acct, model_id, model_code = pick_account("planner")
    
    # Expect the system to downgrade to cheaper accounts or local fallback
    # Since acct1 and acct2 are over limit, it should pick a cheaper account or local
    assert acct not in ("openrouter_acct1", "openrouter_acct2")
    # If no other OpenRouter accounts support the high-tier model, the model should downgrade
    # e.g., using codestral or devstral on acct3 or acct4
    assert model_code in ("codestral", "devstral", "mock-stub", "local")
```

---

## 5. Verification Method for Implementers

To independently verify the implementation of these features, follow this test workflow:

1.  **Unit Tests Execution**:
    Execute the unit test suite inside the test environment:
    ```bash
    pytest tests/unit/test_sandboxing.py
    pytest tests/unit/test_patching.py
    pytest tests/unit/test_cost_routing.py
    ```
2.  **Integration & E2E Validation**:
    Run a full local mocked project run:
    ```bash
    python os/engine.py "Build a simple express server" --title "E2E_Test_Project"
    ```
    Confirm completion by inspecting:
    - The SQLite database run logs: `sqlite3 memory/megacorp.db "SELECT * FROM tasks WHERE project_id='<pid>'"`
    - The project folder structure under `projects/<pid>/`
    - The git history logs: `git log --oneline` inside the generated project directory.
