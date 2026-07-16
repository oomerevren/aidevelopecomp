import sys
import os
import unittest
from unittest.mock import patch, MagicMock

# Insert os/ directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'os')))

import tools

class TestDockerSandbox(unittest.TestCase):

    def setUp(self):
        # Reset the global cached state before each test
        tools._DOCKER_AVAILABLE = None

    def test_preflight_check_caching(self):
        """Verify that _is_docker_available runs docker info and caches the result."""
        with patch('subprocess.run') as mock_run:
            # 1. Success case
            mock_run.return_value = MagicMock(returncode=0)
            self.assertTrue(tools._is_docker_available())
            self.assertEqual(mock_run.call_count, 1)

            # 2. Subsequent check uses cache, so call count remains 1
            self.assertTrue(tools._is_docker_available())
            self.assertEqual(mock_run.call_count, 1)

    def test_preflight_check_failure(self):
        """Verify that if docker info fails, we cache False."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = MagicMock(returncode=1)
            self.assertFalse(tools._is_docker_available())
            self.assertEqual(mock_run.call_count, 1)

            self.assertFalse(tools._is_docker_available())
            self.assertEqual(mock_run.call_count, 1)

    def test_run_cmd_fallback_when_no_docker(self):
        """Verify that run_cmd falls back to host execution if Docker is unavailable."""
        with patch('tools._is_docker_available', return_value=False), \
             patch('tools.run_host_cmd') as mock_run_host:
            
            mock_run_host.return_value = {"cmd": "echo 1", "returncode": 0, "stdout": "1\n", "stderr": "", "sandboxed": False}
            res = tools.run_cmd("test_pid", "echo 1")
            
            mock_run_host.assert_called_once_with("test_pid", "echo 1", timeout=120, cwd=None)
            self.assertFalse(res["sandboxed"])

    @patch('tools._is_docker_available', return_value=True)
    def test_path_mapping_inside_project_root(self, mock_docker):
        """Verify that if cwd is inside project root, volume mount is project root and container cwd is relative."""
        with patch('tools.project_dir', return_value=r"C:\workspace\proj_123" if os.name == 'nt' else "/workspace/proj_123"), \
             patch('os.path.exists', return_value=True), \
             patch('subprocess.run') as mock_run:
            
            mock_run.return_value = MagicMock(returncode=0, stdout="hello", stderr="")
            
            res = tools.run_cmd("proj_123", "echo hello", cwd=r"C:\workspace\proj_123\sub\dir" if os.name == 'nt' else "/workspace/proj_123/sub/dir")
            
            self.assertTrue(res["sandboxed"])
            self.assertEqual(res["returncode"], 0)
            
            # Check the run arguments
            args, kwargs = mock_run.call_args
            docker_cmd = args[0]
            
            # Verify docker execution format
            self.assertEqual(docker_cmd[0], "docker")
            self.assertEqual(docker_cmd[1], "run")
            
            # Find the index of volume and working directory flags
            v_idx = docker_cmd.index("-v")
            w_idx = docker_cmd.index("-w")
            
            self.assertTrue(docker_cmd[v_idx + 1].endswith(":/workspace"))
            self.assertIn("/workspace/sub/dir", docker_cmd[w_idx + 1])

    @patch('tools._is_docker_available', return_value=True)
    def test_path_mapping_outside_project_root(self, mock_docker):
        """Verify that if cwd is outside project root, volume mount is cwd directly."""
        with patch('tools.project_dir', return_value=r"C:\workspace\proj_123" if os.name == 'nt' else "/workspace/proj_123"), \
             patch('os.path.exists', return_value=True), \
             patch('subprocess.run') as mock_run:
            
            mock_run.return_value = MagicMock(returncode=0, stdout="hello", stderr="")
            
            res = tools.run_cmd("proj_123", "echo hello", cwd=r"C:\workspace\other_dir" if os.name == 'nt' else "/workspace/other_dir")
            
            self.assertTrue(res["sandboxed"])
            
            args, kwargs = mock_run.call_args
            docker_cmd = args[0]
            
            v_idx = docker_cmd.index("-v")
            w_idx = docker_cmd.index("-w")
            
            self.assertTrue(docker_cmd[v_idx + 1].endswith("other_dir:/workspace") or docker_cmd[v_idx + 1].endswith("other_dir:/workspace"))
            self.assertEqual(docker_cmd[w_idx + 1], "/workspace")

    @patch('tools._is_docker_available', return_value=True)
    def test_fallback_on_exit_125(self, mock_docker):
        """Verify that docker run returning 125 triggers host fallback."""
        with patch('subprocess.run') as mock_run, \
             patch('tools.run_host_cmd') as mock_run_host:
            
            # First run (docker run) returns 125
            mock_run.return_value = MagicMock(returncode=125, stdout="", stderr="docker daemon error")
            mock_run_host.return_value = {"cmd": "echo 1", "returncode": 0, "stdout": "1\n", "stderr": "", "sandboxed": False}
            
            res = tools.run_cmd("proj_123", "echo 1")
            
            self.assertFalse(res["sandboxed"])
            mock_run_host.assert_called_once()

    @patch('tools._is_docker_available', return_value=True)
    def test_no_fallback_on_normal_failure(self, mock_docker):
        """Verify that docker run returning non-zero (not 125) does NOT trigger host fallback."""
        with patch('subprocess.run') as mock_run, \
             patch('tools.run_host_cmd') as mock_run_host:
            
            mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="syntax error")
            
            res = tools.run_cmd("proj_123", "echo 1")
            
            self.assertTrue(res["sandboxed"])
            self.assertEqual(res["returncode"], 1)
            mock_run_host.assert_not_called()

    @patch('tools._is_docker_available', return_value=True)
    def test_timeout_cleanup(self, mock_docker):
        """Verify that container timeout cleans up the container name."""
        import subprocess
        with patch('subprocess.run') as mock_run:
            # Side effect raising TimeoutExpired
            mock_run.side_effect = subprocess.TimeoutExpired(cmd=["docker"], timeout=10)
            
            res = tools.run_cmd("proj_123", "sleep 20", timeout=10)
            
            self.assertTrue(res["sandboxed"])
            self.assertEqual(res["returncode"], 124)
            self.assertIn("TIMEOUT", res["stderr"])
            
            # Second call to subprocess.run should be the cleanup (docker rm -f)
            self.assertEqual(mock_run.call_count, 2)
            args, kwargs = mock_run.call_args
            self.assertEqual(args[0][0], "docker")
            self.assertEqual(args[0][1], "rm")
            self.assertEqual(args[0][2], "-f")

    @patch('tools._is_docker_available', return_value=True)
    def test_path_mapping_completely_outside_project_parent(self, mock_docker):
        """Verify that directory isolation bypass raises ValueError if cwd is outside the project root's parent."""
        with patch('tools.project_dir', return_value=r"C:\workspace\proj_123" if os.name == 'nt' else "/workspace/proj_123"), \
             patch('os.path.exists', return_value=True), \
             patch('subprocess.run') as mock_run:
            
            with self.assertRaises(ValueError) as context:
                tools.run_cmd("proj_123", "echo hello", cwd=r"C:\outside_parent\some_dir" if os.name == 'nt' else "/outside_parent/some_dir")
            
            self.assertIn("Directory to mount is outside the allowed project directory parent", str(context.exception))

    @patch('tools._is_docker_available', return_value=True)
    def test_run_cmd_skips_windows_internal_env_vars(self, mock_docker):
        """Verify that environment variables starting with '=' are skipped."""
        with patch('tools.project_dir', return_value=r"C:\workspace\proj_123" if os.name == 'nt' else "/workspace/proj_123"), \
             patch('os.path.exists', return_value=True), \
             patch('os.environ', {'=C:': 'C:\\', 'NORMAL_VAR': 'value'}), \
             patch('subprocess.run') as mock_run:
            
            mock_run.return_value = MagicMock(returncode=0, stdout="hello", stderr="")
            tools.run_cmd("proj_123", "echo hello")
            
            args, kwargs = mock_run.call_args
            docker_cmd = args[0]
            
            # NORMAL_VAR should be present
            self.assertIn("-e", docker_cmd)
            self.assertIn("NORMAL_VAR=value", docker_cmd)
            # =C: should be skipped
            self.assertNotIn("=C:=C:\\", docker_cmd)
            self.assertNotIn("-e =C:=C:\\", " ".join(docker_cmd))

if __name__ == '__main__':
    unittest.main()
