import pytest
from unittest.mock import MagicMock, patch
import os
import json

# Set the environment variable before importing db/engine to ensure clean test DB
import tempfile
db_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
db_path = db_file.name
db_file.close()
os.environ["MEGACORP_DB"] = db_path

# Import modules to test
import os.engine as engine
import os.tools as tools
import os.llm as llm
import os.db as db

# TIER 4 - REAL-WORLD WORKLOAD SCENARIOS

def test_e2e_full_project_workflow(mocker):
    """
    Tier 4: Spawns a full mock project execution (Planner -> Router -> Parallel Workers -> Consensus -> Sandboxed Verification -> Self-Healing -> Critic -> Database status commit).
    Verify everything completes end-to-end and audit logs are fully written.
    """
    # 1. Mock llm.chat to return tailored responses for each stage of the project lifecycle.
    def mock_chat_fn(messages, task_type="general_dev", **kwargs):
        if task_type == "planner":
            return {
                "goal": "Build dynamic service",
                "tasks": [
                    {"id": "T_E2E_1", "type": "architecture", "title": "Design layout", "depends_on": []},
                    {"id": "T_E2E_2", "type": "backend", "title": "Implement API", "depends_on": ["T_E2E_1"]}
                ]
            }, {"model": "mistral-large", "cost": 0.001}
        elif task_type == "critic":
            return {
                "approved": True,
                "total_score": 85,
                "scores": {"correctness": 8, "performance": 8, "security": 9, "maintainability": 8, "scalability": 8, "simplicity": 9},
                "blocking_issues": [],
                "minor_suggestions": [],
                "fix_instructions": ""
            }, {"model": "mistral-large", "cost": 0.001}
        elif task_type == "consensus":
            return {
                "winner": "Agent_A",
                "winner_index": 0,
                "total_score": 88,
                "scores": [],
                "reason": "Best modular layout"
            }, {"model": "mistral-large", "cost": 0.001}
        elif task_type == "classification":
            return {
                "error_class": "syntax",
                "location": "src/index.ts:1",
                "root_cause": "typo",
                "suggested_fix": "fix typo"
            }, {"model": "codestral", "cost": 0.0005}
        else: # general_dev / worker
            # For workers, we return files and commands.
            # In router system, backend uses 4 parallel agents (or 1 as overridden).
            return {
                "files": [
                    {"path": "src/index.ts", "language": "typescript", "content": "export const x = 42;"}
                ],
                "notes": "Done",
                "commands_to_run": ["echo success"]
            }, {"model": "devstral", "cost": 0.0002}

    mocker.patch("os.llm.chat", side_effect=mock_chat_fn)
    
    # Mock router_agent directly to control parallelism
    def mock_router_agent(task_type, title, **kwargs):
        return {
            "department": "engineering",
            "parallel_agents": 2
        }, {"model": "mistral-large"}
    mocker.patch("os.engine.router_agent", side_effect=mock_router_agent)

    # 2. Mock tools to not write real project files or run real subprocesses,
    # but still simulate correct return codes.
    mock_run_cmd = mocker.patch("os.tools.run_cmd")
    mock_run_cmd.return_value = {
        "cmd": "echo success",
        "returncode": 0,
        "stdout": "success output",
        "stderr": ""
    }
    
    mock_write_files = mocker.patch("os.tools.write_files")
    mock_write_files.side_effect = lambda pid, files: [os.path.join("/tmp/projects", pid, f["path"]) for f in files]
    
    mock_setup_node = mocker.patch("os.tools.setup_node_project")
    mock_setup_node.return_value = {"installed": True}
    
    mock_git_commit = mocker.patch("os.tools.git_commit")
    mock_git_commit.return_value = {"returncode": 0, "stdout": "", "stderr": ""}

    # Ensure DB exists
    db.ensure()

    # 3. Execute the full project workflow
    pid = engine.run_project("Build a dynamic SaaS backend", title="SaaS Backend")
    
    # 4. Verify results
    assert pid is not None
    assert pid.startswith("PRJ_")
    
    # Verify project state in DB is MONITORING (final state after completion)
    p_data = db.project_detail(pid)
    assert p_data["current_state"] == "MONITORING"
    
    # Verify tasks are marked as done/failed
    tasks = db.tasks_for_project(pid)
    assert len(tasks) == 2
    for t in tasks:
        assert t["status"] == "done"
        
    # Verify audit logs are written
    conn = db._get_sqlite()
    logs = list(conn.execute("SELECT * FROM audit_log WHERE project_id=?", (pid,)))
    assert len(logs) > 0
    
    # Cleanup DB file
    try:
        os.unlink(db_path)
    except:
        pass
