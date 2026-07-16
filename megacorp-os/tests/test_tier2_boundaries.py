import pytest
from unittest.mock import MagicMock, patch
import os
import sqlite3

# Import modules to test
import os.tools as tools
import os.llm as llm
import os.db as db

# TIER 2 - BOUNDARY & CORNER CASES

# ==========================================
# R1: Docker Sandboxing Boundaries
# ==========================================

def test_sandbox_empty_command():
    """
    R1: Verifies running an empty or null command returns an error or raises ValueError.
    """
    # The unmodified code executes subprocess.run with empty command, which raises an OSError or fails.
    # The test asserts that run_cmd rejects empty commands.
    with pytest.raises(ValueError):
        tools.run_cmd("PRJ_1", "")

def test_sandbox_large_output(mocker):
    """
    R1: Verifies command producing massive stdout is truncated correctly without blowing up memory.
    """
    # Simulate a subprocess producing massive stdout
    large_stdout = "A" * 10_000_000 # 10MB
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = MagicMock(returncode=0, stdout=large_stdout, stderr="")
    
    res = tools.run_cmd("PRJ_1", "npm test")
    
    # Assert that stdout is truncated (e.g. to last 6000 bytes)
    assert len(res["stdout"]) <= 6000
    assert res["stdout"] == large_stdout[-6000:]

def test_sandbox_nonexistent_project_dir(mocker):
    """
    R1: Verifies sandbox fails cleanly if the project directory does not exist and cannot be created.
    """
    # Mock project_dir to return a path that does not exist and mock os.path.exists to return False
    mocker.patch("os.tools.project_dir", return_value="/nonexistent_dir_123")
    
    # We expect that running a command on a nonexistent directory raises an error or returns a failed status
    # In unmodified code, subprocess.run will raise FileNotFoundError if cwd doesn't exist
    with pytest.raises(Exception):
        tools.run_cmd("PRJ_1", "npm test")

def test_sandbox_special_characters(mocker):
    """
    R1: Verifies command strings containing quotes, shell piping, and special symbols are escaped safely.
    """
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = MagicMock(returncode=0, stdout="escaped", stderr="")
    
    # Pass command with special characters
    tools.run_cmd("PRJ_1", "npm test; rm -rf /")
    
    assert mock_run.called
    called_args = mock_run.call_args[0][0]
    
    # In sandboxed mode, the user command should be safely escaped within the docker execution wrapper,
    # rather than executed directly as a shell injection on host.
    # For example, it should not allow raw semicolon execution on the host.
    assert "; rm -rf" not in called_args or "docker" in called_args

def test_sandbox_parallel_container_naming():
    """
    R1: Verifies concurrent tasks have unique container names to avoid naming conflicts.
    """
    # If container names are generated, they must be unique.
    # In unmodified codebase, there are no container names.
    # Let's assume there is a function to get container name, or inspect container execution logic.
    if hasattr(tools, "get_container_name"):
        name1 = tools.get_container_name("PRJ_1", "T1")
        name2 = tools.get_container_name("PRJ_1", "T2")
        assert name1 != name2
    else:
        pytest.fail("get_container_name function not found in tools module")


# ==========================================
# R2: Intelligent Patching Boundaries
# ==========================================

def test_patch_transaction_atomic_rollback(tmp_path):
    """
    R2: Verifies multi-file patch rollback when a single sub-patch fails.
    """
    project_dir = tmp_path / "PRJ_PATCH_ROLLBACK"
    project_dir.mkdir()
    
    f1 = project_dir / "file1.js"
    f1.write_text("initial content 1", encoding="utf-8")
    f2 = project_dir / "file2.js"
    f2.write_text("initial content 2", encoding="utf-8")
    
    with patch("os.tools.project_dir", return_value=str(project_dir)):
        patches = [
            {
                "file": "file1.js",
                "old_snippet": "initial content 1",
                "new_snippet": "modified content 1"
            },
            {
                "file": "file2.js",
                # This old snippet is missing, causing the patch to fail
                "old_snippet": "nonexistent content",
                "new_snippet": "modified content 2"
            }
        ]
        
        # If any patch fails, we expect:
        # 1. apply_patches raises an error or returns indicating failure
        # 2. BOTH files remain unmodified (file1.js is rolled back)
        res = tools.apply_patches("PRJ_PATCH_ROLLBACK", patches)
        
        # In unmodified codebase, it will apply the first patch successfully and fail/append the second.
        # It does not roll back file1.js. So this test will fail on unmodified code.
        assert f1.read_text(encoding="utf-8") == "initial content 1"
        assert f2.read_text(encoding="utf-8") == "initial content 2"

def test_patch_empty_snippet(tmp_path):
    """
    R2: Verifies behavior when old or new snippet is empty.
    """
    project_dir = tmp_path / "PRJ_PATCH_EMPTY"
    project_dir.mkdir()
    f1 = project_dir / "file1.js"
    f1.write_text("const x = 1;\n", encoding="utf-8")
    
    with patch("os.tools.project_dir", return_value=str(project_dir)):
        patches = [
            {
                "file": "file1.js",
                "old_snippet": "",
                "new_snippet": "const y = 2;"
            }
        ]
        # In unmodified codebase, empty old_snippet is not matched, so it appends const y = 2.
        # An intelligent patcher should handle empty snippets gracefully, or reject them as invalid.
        # We assert that we raise ValueError or reject empty old_snippet.
        with pytest.raises(ValueError):
            tools.apply_patches("PRJ_PATCH_EMPTY", patches)

def test_patch_unicode_handling(tmp_path):
    """
    R2: Verifies patching files with UTF-8 characters.
    """
    project_dir = tmp_path / "PRJ_PATCH_UNICODE"
    project_dir.mkdir()
    f1 = project_dir / "file1.js"
    # UTF-8 text (Turkish characters)
    f1.write_text("const mesaj = 'merhaba dünya';\n", encoding="utf-8")
    
    with patch("os.tools.project_dir", return_value=str(project_dir)):
        patches = [
            {
                "file": "file1.js",
                "old_snippet": "merhaba dünya",
                "new_snippet": "selam dünya"
            }
        ]
        applied = tools.apply_patches("PRJ_PATCH_UNICODE", patches)
        
    assert len(applied) == 1
    assert applied[0]["status"] == "replaced"
    assert "selam dünya" in f1.read_text(encoding="utf-8")

def test_patch_empty_file(tmp_path):
    """
    R2: Verifies patching an empty file behaves correctly.
    """
    project_dir = tmp_path / "PRJ_PATCH_EMPTY_FILE"
    project_dir.mkdir()
    f1 = project_dir / "file1.js"
    f1.write_text("", encoding="utf-8")
    
    with patch("os.tools.project_dir", return_value=str(project_dir)):
        patches = [
            {
                "file": "file1.js",
                "old_snippet": "",
                "new_snippet": "content"
            }
        ]
        # Patching an empty file should fail or raise ValueError if we expect old_snippet to match.
        with pytest.raises(ValueError):
            tools.apply_patches("PRJ_PATCH_EMPTY_FILE", patches)

def test_patch_binary_file_skipping(tmp_path):
    """
    R2: Verifies that binary files are not patched.
    """
    project_dir = tmp_path / "PRJ_PATCH_BINARY"
    project_dir.mkdir()
    f1 = project_dir / "image.png"
    # Write binary bytes
    f1.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    
    with patch("os.tools.project_dir", return_value=str(project_dir)):
        patches = [
            {
                "file": "image.png",
                "old_snippet": "PNG",
                "new_snippet": "BMP"
            }
        ]
        # In unmodified codebase, this opens with open(..., 'r', encoding='utf-8') which will raise UnicodeDecodeError.
        # An intelligent patcher should detect binary file and raise ValueError or skip it.
        with pytest.raises(ValueError):
            tools.apply_patches("PRJ_PATCH_BINARY", patches)


# ==========================================
# R3: Cost, Workers, Downgrade & Pruning Boundaries
# ==========================================

def test_db_concurrency_busy_retry(mocker):
    """
    R3: Verifies database transaction retry on SQLITE_BUSY.
    """
    # Create a mock database operation that raises sqlite3.OperationalError("locked")
    # twice and then returns success on 3rd try.
    mock_op = MagicMock()
    mock_op.side_effect = [
        sqlite3.OperationalError("database is locked"),
        sqlite3.OperationalError("database is locked"),
        "success"
    ]
    
    # Call the retry helper in os.db
    res = db._retry(mock_op)
    
    assert res == "success"
    assert mock_op.call_count == 3

def test_model_routing_all_accounts_exhausted(mocker):
    """
    R3: Verifies error propagation when all accounts are exhausted and no fallback is left.
    """
    mocker.patch("os.llm.mem_get", side_effect=lambda key, default=None: {
        "model.routing": {"backend": {"model": "mistral-large", "accounts": ["openrouter_acct1"]}},
        "openrouter.models": {"mistral-large": "mistralai/mistral-large-2411"},
        "model.daily_limits": {"openrouter_acct1": 10.0}
    }.get(key, default))
    
    # openrouter_acct1 is exhausted
    mocker.patch("os.llm.model_usage_today", return_value={"cost": 10.5, "tokens": 100000})
    mocker.patch("os.llm.ACCOUNTS", {"openrouter_acct1": "key1"})
    
    # No Ollama or mock stub available
    # pick_account should raise RuntimeError
    with pytest.raises(RuntimeError) as exc_info:
        llm.pick_account("backend")
    
    assert "Tum OpenRouter hesaplarinin gunluk limiti dolu!" in str(exc_info.value)

def test_worker_count_router_clamp_out_of_bounds(mocker):
    """
    R3: Verifies clamped behavior (to 1 or 4) when router returns extreme limits (e.g. 0 or 100).
    """
    import os.engine as engine
    
    # Case A: Router returns parallel_agents = 0 -> clamped to 1
    mocker.patch("os.engine.router_agent", return_value=({"department": "engineering", "parallel_agents": 0}, {}))
    mocker.patch("os.engine.project_state_set")
    mocker.patch("os.engine.task_mark")
    mocker.patch("os.engine.event_emit")
    mocker.patch("os.engine.worker_agent", return_value=({"files": []}, {}))
    mocker.patch("os.engine.setup_node_project")
    mocker.patch("os.engine.run_cmd", return_value={"returncode": 0, "cmd": "", "stdout": "", "stderr": ""})
    mocker.patch("os.engine.critic_agent", return_value=({"approved": True, "total_score": 90}, {}))
    mocker.patch("os.engine.dept_upsert")
    mocker.patch("os.engine.git_commit")
    
    task = {"task_id": "T3", "task_type": "backend", "title": "Build DB"}
    engine.execute_task("PRJ_CLAMP_1", task)
    assert engine.worker_agent.call_count == 1
    
    # Case B: Router returns parallel_agents = 100 -> clamped to 4
    engine.worker_agent.reset_mock()
    mocker.patch("os.engine.router_agent", return_value=({"department": "engineering", "parallel_agents": 100}, {}))
    engine.execute_task("PRJ_CLAMP_2", task)
    assert engine.worker_agent.call_count == 4

def test_context_pruning_malformed_json():
    """
    R3: Verifies pruning JSON structure does not produce syntactically invalid JSON.
    """
    # If context pruning handles a JSON object, it must maintain valid JSON syntax.
    # In unmodified codebase, there is no JSON-aware pruning.
    # Let's assume there is a prune_json function in llm or engine.
    if hasattr(llm, "prune_json"):
        malformed_json_str = '{"large_key": "' + "x" * 5000 + '", "valid_key": 42}'
        pruned = llm.prune_json(malformed_json_str, max_tokens=100)
        
        # Assert pruned string is still valid JSON
        import json
        parsed = json.loads(pruned)
        assert parsed["valid_key"] == 42
    else:
        pytest.fail("prune_json function not found in llm module")

def test_token_pricing_unrecognized_model():
    """
    R3: Verifies fallback to default rates when pricing doesn't recognize a model ID.
    """
    cost = llm.estimate_cost("unknown-model-xyz", 1000, 2000)
    # Default prices are input: 1.0/1M, output: 3.0/1M
    # (1000/1M)*1.0 + (2000/1M)*3.0 = 0.001 + 0.006 = 0.007
    assert abs(cost - 0.007) < 1e-6
