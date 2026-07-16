import pytest
from unittest.mock import MagicMock, patch
import os
import sys

# Import modules to test
import os.tools as tools
import os.llm as llm
import os.db as db
import os.engine as engine

# TIER 1 - FEATURE COVERAGE (R1, R2, R3)

# ==========================================
# R1: Docker Sandboxing Tests
# ==========================================

def test_sandbox_run_cmd_success(mocker):
    """
    R1: Verifies run_cmd wraps and executes a command inside a docker container
    with volume mapping and --network none.
    """
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
    
    # We call run_cmd. We expect the command in docker sandbox.
    # In unmodified codebase, this will fail because subprocess.run will be called with the raw cmd.
    res = tools.run_cmd("PRJ_1", "npm test")
    
    # Assertions for sandboxed behavior (which will fail on unmodified code)
    assert mock_run.called
    called_args = mock_run.call_args[0][0]
    
    # We expect the executed command to contain docker sandbox elements
    assert "docker run" in called_args
    assert "--network none" in called_args
    assert "-v" in called_args or "--volume" in called_args

def test_sandbox_run_cmd_timeout(mocker):
    """
    R1: Verifies that timeout inside the Docker container is caught and exit code 124 is returned.
    """
    import subprocess
    mock_run = mocker.patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="npm test", timeout=120))
    
    res = tools.run_cmd("PRJ_1", "npm test", timeout=120)
    
    # The unmodified code actually passes this because it catches TimeoutExpired and returns 124.
    assert res["returncode"] == 124
    assert "TIMEOUT" in res["stderr"]

def test_sandbox_run_cmd_env(mocker):
    """
    R1: Verifies correct environment variables are passed to the container.
    """
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
    
    # Try running with environment variables expected to be passed to Docker (e.g. -e KEY=VAL)
    with patch.dict(os.environ, {"SANDBOX_ENV_VAR": "my_value"}):
        tools.run_cmd("PRJ_1", "npm test")
    
    assert mock_run.called
    called_args = mock_run.call_args[0][0]
    # We expect docker to be passed env variables
    assert "-e SANDBOX_ENV_VAR=my_value" in called_args

def test_sandbox_cleanup(mocker):
    """
    R1: Verifies that any spawned containers are cleaned up (e.g. --rm flag).
    """
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
    
    tools.run_cmd("PRJ_1", "npm test")
    
    assert mock_run.called
    called_args = mock_run.call_args[0][0]
    # We expect container cleanup flag --rm or an explicit docker rm command
    assert "--rm" in called_args

def test_sandbox_resource_limits(mocker):
    """
    R1: Verifies cpu/memory restriction flags are passed.
    """
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
    
    tools.run_cmd("PRJ_1", "npm test")
    
    assert mock_run.called
    called_args = mock_run.call_args[0][0]
    # We expect cpu/memory constraints (e.g. --cpus=2 or -m 1g)
    assert "--cpus" in called_args
    assert "-m" in called_args or "--memory" in called_args


# ==========================================
# R2: Intelligent Patching Tests
# ==========================================

def test_patch_exact_match(tmp_path):
    """
    R2: Verifies patching when target match is exact.
    """
    # Create a dummy project file
    project_dir = tmp_path / "PRJ_PATCH_1"
    project_dir.mkdir()
    file_path = project_dir / "index.js"
    file_path.write_text("const a = 1;\nconst b = 2;\n", encoding="utf-8")
    
    with patch("os.tools.project_dir", return_value=str(project_dir)):
        patches = [{
            "file": "index.js",
            "old_snippet": "const b = 2;",
            "new_snippet": "const b = 3;"
        }]
        applied = tools.apply_patches("PRJ_PATCH_1", patches)
        
    assert len(applied) == 1
    assert applied[0]["status"] == "replaced"
    assert file_path.read_text(encoding="utf-8") == "const a = 1;\nconst b = 3;\n"

def test_patch_normalized_match(tmp_path):
    """
    R2: Verifies patching when lines match after collapsing spaces and removing \r.
    """
    project_dir = tmp_path / "PRJ_PATCH_2"
    project_dir.mkdir()
    file_path = project_dir / "index.js"
    # File has \r\n and extra spaces
    file_path.write_text("const a   =   1;\r\nconst b = 2;\r\n", encoding="utf-8")
    
    with patch("os.tools.project_dir", return_value=str(project_dir)):
        patches = [{
            "file": "index.js",
            # Snippet has \n and single space
            "old_snippet": "const a = 1;",
            "new_snippet": "const a = 10;"
        }]
        applied = tools.apply_patches("PRJ_PATCH_2", patches)
        
    # Unmodified codebase does exact matching. It will not match "const a   =   1;\r\n" with "const a = 1;"
    assert len(applied) == 1
    assert applied[0]["status"] == "replaced"
    assert "const a = 10;" in file_path.read_text(encoding="utf-8")

def test_patch_fuzzy_match(tmp_path):
    """
    R2: Verifies patching with slight line variations or comments (indents preserved).
    """
    project_dir = tmp_path / "PRJ_PATCH_3"
    project_dir.mkdir()
    file_path = project_dir / "index.js"
    file_path.write_text("function test() {\n    // Some comment\n    return 42;\n}\n", encoding="utf-8")
    
    with patch("os.tools.project_dir", return_value=str(project_dir)):
        patches = [{
            "file": "index.js",
            # Slight line variation: comment is slightly different
            "old_snippet": "function test() {\n    // Other comment\n    return 42;\n}",
            "new_snippet": "function test() {\n    return 43;\n}"
        }]
        applied = tools.apply_patches("PRJ_PATCH_3", patches)
        
    # Unmodified code will fail exact match, and fall back to blind append.
    # A true fuzzy patch should match and replace in place.
    assert len(applied) == 1
    assert applied[0]["status"] == "replaced"
    content = file_path.read_text(encoding="utf-8")
    assert "return 43;" in content
    assert "return 42;" not in content
    assert "// === MEGACORP AUTO-PATCH ===" not in content

def test_patch_path_traversal_prevention(tmp_path):
    """
    R2: Verifies absolute/relative path traversal checks block unsafe patches.
    """
    project_dir = tmp_path / "PRJ_PATCH_4"
    project_dir.mkdir()
    
    with patch("os.tools.project_dir", return_value=str(project_dir)):
        patches = [{
            # Traversal file path
            "file": "../outside.js",
            "old_snippet": "foo",
            "new_snippet": "bar"
        }]
        # The test expects it to raise ValueError or RuntimeError or be blocked,
        # but in unmodified codebase it just continues (ignores it without throwing).
        # We verify that it raises an exception (or returns failed status if that's the API contract).
        with pytest.raises(Exception):
            tools.apply_patches("PRJ_PATCH_4", patches)

def test_patch_no_blind_append(tmp_path):
    """
    R2: Verifies that a patch does not append blindly to the file when matching fails.
    """
    project_dir = tmp_path / "PRJ_PATCH_5"
    project_dir.mkdir()
    file_path = project_dir / "index.js"
    file_path.write_text("const x = 5;\n", encoding="utf-8")
    
    with patch("os.tools.project_dir", return_value=str(project_dir)):
        patches = [{
            "file": "index.js",
            "old_snippet": "const y = 6;",  # Doesn't exist in file
            "new_snippet": "const y = 7;"
        }]
        applied = tools.apply_patches("PRJ_PATCH_5", patches)
        
    # In unmodified codebase, this appends to the file.
    # The test checks that we did not append and status is not 'replaced' or 'appended' (e.g. failed).
    assert not any(x["status"] == "appended" for x in applied)
    assert "// === MEGACORP AUTO-PATCH ===" not in file_path.read_text(encoding="utf-8")


# ==========================================
# R3: Dynamic Cost, Workers, Downgrade & Pruning Tests
# ==========================================

def test_cost_logging(mocker):
    """
    R3: Verifies LLM prompt/completion token pricing computes and logs correct USD value to DB.
    """
    mock_db_log = mocker.patch("os.db.model_log")
    
    # We log model usage and estimate cost
    cost = llm.estimate_cost("mistralai/mistral-large-2411", 1000, 2000)
    # Price for mistralai/mistral-large-2411 is $2.0/1M input and $6.0/1M output
    # (1000/1000000)*2 + (2000/1000000)*6 = 0.002 + 0.012 = 0.014
    assert abs(cost - 0.014) < 1e-6
    
    llm.model_log("openrouter_acct1", "mistralai/mistral-large-2411", 1000, 2000, cost)
    assert mock_db_log.called
    mock_db_log.assert_called_with("openrouter_acct1", "mistralai/mistral-large-2411", 1000, 2000, cost)

def test_worker_count_enforcement(mocker):
    """
    R3: Verifies parallel worker execution respects department limits (max 4).
    """
    # The default for backend is 4, but we can verify router capping.
    # Let's mock router_agent to return parallel_agents=10
    mocker.patch("os.engine.router_agent", return_value=({"department": "engineering", "parallel_agents": 10}, {}))
    mocker.patch("os.engine.project_state_set")
    mocker.patch("os.engine.task_mark")
    mocker.patch("os.engine.event_emit")
    mocker.patch("os.engine.worker_agent", return_value=({"files": []}, {}))
    mocker.patch("os.engine.setup_node_project")
    mocker.patch("os.engine.run_cmd", return_value={"returncode": 0, "cmd": "", "stdout": "", "stderr": ""})
    mocker.patch("os.engine.critic_agent", return_value=({"approved": True, "total_score": 90}, {}))
    mocker.patch("os.engine.dept_upsert")
    mocker.patch("os.engine.git_commit")
    
    # We execute a backend task
    task = {"task_id": "T1", "task_type": "backend", "title": "Build API"}
    engine.execute_task("PRJ_WORKER_1", task)
    
    # The unmodified code clamps parallel workers between 1 and 4.
    # Let's check how many times worker_agent was called. It should be exactly 4 (capped from 10).
    assert engine.worker_agent.call_count == 4

def test_model_routing_success(mocker):
    """
    R3: Verifies correct routing based on department types.
    """
    # Let's verify that engine maps types to departments correctly
    # backend -> engineering, ui -> design, etc.
    mock_router = mocker.patch("os.engine.router_agent", return_value=({"department": "engineering", "parallel_agents": 1}, {}))
    mocker.patch("os.engine.project_state_set")
    mocker.patch("os.engine.task_mark")
    mocker.patch("os.engine.event_emit")
    mocker.patch("os.engine.worker_agent", return_value=({"files": []}, {}))
    mocker.patch("os.engine.setup_node_project")
    mocker.patch("os.engine.run_cmd", return_value={"returncode": 0, "cmd": "", "stdout": "", "stderr": ""})
    mocker.patch("os.engine.critic_agent", return_value=({"approved": True, "total_score": 90}, {}))
    mocker.patch("os.engine.dept_upsert")
    mocker.patch("os.engine.git_commit")
    
    task = {"task_id": "T2", "task_type": "backend", "title": "Build database"}
    engine.execute_task("PRJ_ROUTE_1", task)
    
    # The router agent was called with task type and title
    mock_router.assert_called_with("backend", "Build database", project_id="PRJ_ROUTE_1")

def test_model_downgrade_mechanism(mocker):
    """
    R3: Verifies high-tier model requests downgrade to cheaper alternatives when quotas are exhausted.
    """
    # Set up memory mocks to simulate limit exhaustion
    mocker.patch("os.llm.mem_get", side_effect=lambda key, default=None: {
        "model.routing": {"backend": {"model": "mistral-large", "accounts": ["openrouter_acct1"]}},
        "openrouter.models": {"mistral-large": "mistralai/mistral-large-2411", "devstral-small": "mistralai/devstral-small"},
        "model.daily_limits": {"openrouter_acct1": 10.0}
    }.get(key, default))
    
    # openrouter_acct1 is exhausted (e.g. usage > 9.5 USD)
    mocker.patch("os.llm.model_usage_today", return_value={"cost": 9.9, "tokens": 100000})
    mocker.patch("os.llm.ACCOUNTS", {"openrouter_acct1": "key1"})
    
    # When we try to select a model/account, it should downgrade mistral-large to a cheaper fallback model (e.g. devstral-small)
    # because the primary account is exhausted.
    # In unmodified codebase, this will raise a RuntimeError because all candidate accounts for mistral-large are exhausted.
    acct, model_id, model_code = llm.pick_account("backend")
    
    # Assert downgrade occurred
    assert model_code == "devstral-small"
    assert model_id == "mistralai/devstral-small"

def test_context_pruning_limits(mocker):
    """
    R3: Verifies context pruning keeps imports and error context under limit, replacing the middle block with a warning.
    """
    # Create a very long mock error output
    long_stderr = "import sys\nimport os\n" + "junk_line\n" * 2000 + "Error: division by zero"
    
    # We call some pruning function (which is expected to be implemented).
    # Since it's not in the unmodified codebase, we expect this test to fail.
    # Let's mock a method or assume there is a prune_context function in llm or engine.
    if hasattr(llm, "prune_context"):
        pruned = llm.prune_context(long_stderr, max_tokens=100)
        assert "import sys" in pruned
        assert "Error: division by zero" in pruned
        assert "[WARNING: CONTEXT TRUNCATED]" in pruned
        assert len(pruned) < 1000
    else:
        pytest.fail("prune_context function not found in llm module")
