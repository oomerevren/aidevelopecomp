import pytest
from unittest.mock import MagicMock, patch, call
import os

# Import modules to test
import os.engine as engine
import os.tools as tools
import os.llm as llm
import os.db as db

# TIER 3 - CROSS-FEATURE COMBINATIONS

def test_sandboxed_failure_triggers_self_heal_and_rollback(mocker):
    """
    Tier 3: Fails a build command inside the Docker sandbox, which triggers the self-healing loop.
    The self-healing loop attempts patch generation. If a patch fails, it rolls back;
    if it succeeds, it rebuilds in the sandbox.
    """
    # 1. Mock the run_cmd to fail first, then succeed after self-healing
    mock_run_cmd = mocker.patch("os.engine.run_cmd")
    mock_run_cmd.side_effect = [
        {"returncode": 1, "cmd": "npm test", "stdout": "Test failed", "stderr": "Error: compilation error"},
        {"returncode": 0, "cmd": "npm test", "stdout": "Success", "stderr": ""}
    ]
    
    # 2. Mock error_classifier and fix_generator
    mocker.patch("os.engine.error_classifier", return_value=({"error_class": "syntax", "location": "src/index.ts:5"}, {}))
    mocker.patch("os.engine.fix_generator", return_value=({"patches": [{"file": "src/index.ts", "old_snippet": "foo", "new_snippet": "bar"}], "explanation": "fix syntax"}, {}))
    
    # 3. Mock apply_patches to succeed
    mock_apply = mocker.patch("os.engine.apply_patches", return_value=[{"file": "src/index.ts", "status": "replaced"}])
    
    # 4. Mocks for the rest of task execution
    mocker.patch("os.engine.project_state_set")
    mocker.patch("os.engine.task_mark")
    mocker.patch("os.engine.event_emit")
    mocker.patch("os.engine.worker_agent", return_value=({"files": [{"path": "src/index.ts", "content": "foo"}], "commands_to_run": ["npm test"]}, {}))
    mocker.patch("os.engine.setup_node_project")
    mocker.patch("os.engine.critic_agent", return_value=({"approved": True, "total_score": 90}, {}))
    mocker.patch("os.engine.dept_upsert")
    mocker.patch("os.engine.git_commit")
    
    task = {"task_id": "T_CROSS_1", "task_type": "backend", "title": "Build UI"}
    
    res = engine.execute_task("PRJ_CROSS_1", task)
    
    # Verify the sequence:
    # 1. run_cmd fails
    # 2. error_classifier is called
    # 3. fix_generator is called
    # 4. apply_patches is called
    # 5. run_cmd is called again (retest)
    assert mock_run_cmd.call_count == 2
    assert mock_apply.called
    assert res["status"] == "done"

def test_budget_exhaustion_mid_project_triggers_downgrade_and_recalculation(mocker):
    """
    Tier 3: Run a multi-stage project where a task exhausts account budget,
    forcing subsequent tasks to dynamically downgrade model usage and log at cheaper rates.
    """
    # Initialize mock accounts
    mocker.patch("os.llm.ACCOUNTS", {"openrouter_acct1": "key1", "openrouter_acct2": "key2"})
    
    # Mock limits and routing in memory
    mocker.patch("os.llm.mem_get", side_effect=lambda key, default=None: {
        "model.routing": {
            "backend": {"model": "mistral-large", "accounts": ["openrouter_acct1"]},
            "devstral-small": {"model": "devstral-small", "accounts": ["openrouter_acct2"]}
        },
        "openrouter.models": {
            "mistral-large": "mistralai/mistral-large-2411",
            "devstral-small": "mistralai/devstral-small"
        },
        "model.daily_limits": {
            "openrouter_acct1": 10.0,
            "openrouter_acct2": 10.0
        }
    }.get(key, default))
    
    # Mock model_usage_today to return low usage first, and high usage (exhausted) later
    mock_usage = mocker.patch("os.llm.model_usage_today")
    mock_usage.side_effect = [
        {"cost": 2.0, "tokens": 10000},  # First task pick_account check -> low cost, account 1 is fine
        {"cost": 9.9, "tokens": 900000}  # Second task pick_account check -> exhausted, must downgrade!
    ]
    
    # Call pick_account for Task 1
    acct1, model1, code1 = llm.pick_account("backend")
    assert acct1 == "openrouter_acct1"
    assert code1 == "backend" or code1 == "mistral-large"
    
    # Call pick_account for Task 2 (simulating budget exhaustion)
    acct2, model2, code2 = llm.pick_account("backend")
    
    # The unmodified codebase does not downgrade model code and will raise RuntimeError
    # because openrouter_acct1 is exhausted.
    # An updated implementation will downgrade and choose a cheaper fallback (e.g. devstral-small on acct2).
    assert acct2 == "openrouter_acct2"
    assert code2 == "devstral-small"
    assert model2 == "mistralai/devstral-small"
