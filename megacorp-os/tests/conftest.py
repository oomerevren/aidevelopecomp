import os
import sys
import pytest

# Add project root and os/ folder to sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, "os"))

@pytest.fixture(autouse=True)
def reset_docker_cache():
    try:
        import tools
        tools._DOCKER_AVAILABLE = None
    except Exception:
        pass

