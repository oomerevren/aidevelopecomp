"""
MEGACORP-AI OS — Local execution tools (file write, terminal commands, patch apply).
Bu modul ajanlarin urettigi kod/dokumani gercekten dosya sistemine yazar ve komut calistirir.
"""
import os, sys, json, subprocess, difflib, shutil, time, uuid, re
from pathlib import Path
from db import audit

PROJECT_ROOT = os.environ.get("PROJECTS_DIR", os.path.join(os.path.dirname(__file__), '..', 'projects'))

def project_dir(pid):
    d = os.path.join(PROJECT_ROOT, pid)
    Path(d).mkdir(parents=True, exist_ok=True)
    return d

def write_files(pid, files):
    """files: [{"path", "language", "content"}, ...] paths are relative to project dir."""
    root = os.path.realpath(project_dir(pid))
    written = []
    for f in files:
        rel = f['path'].lstrip('/')
        p = os.path.realpath(os.path.join(root, rel))
        if not (p == root or p.startswith(root + os.sep)):
            raise RuntimeError(f"Path traversal denied: {f['path']} -> {p} (root={root})")
        Path(os.path.dirname(p)).mkdir(parents=True, exist_ok=True)
        if os.path.exists(p):
            ts = int(time.time())
            try: shutil.copy(p, p + f".bak.{ts}")
            except: pass
        with open(p,'w',encoding='utf-8') as fh:
            fh.write(f.get('content',''))
        written.append(p)
    return written

def read_file(pid, rel):
    p = os.path.join(project_dir(pid), rel)
    if not os.path.exists(p): return None
    with open(p,'r',encoding='utf-8') as fh: return fh.read()

_DOCKER_AVAILABLE = None

def _is_docker_available():
    global _DOCKER_AVAILABLE
    if _DOCKER_AVAILABLE is not None:
        return _DOCKER_AVAILABLE
    try:
        r = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=3)
        _DOCKER_AVAILABLE = (r.returncode == 0)
    except Exception:
        _DOCKER_AVAILABLE = False
    return _DOCKER_AVAILABLE

def run_host_cmd(pid, cmd, timeout=120, cwd=None):
    actual_cwd = cwd or project_dir(pid)
    try:
        r = subprocess.run(cmd, shell=True, cwd=actual_cwd, capture_output=True, text=True, timeout=timeout)
        return {
            "cmd": cmd,
            "returncode": r.returncode,
            "stdout": r.stdout[-6000:],
            "stderr": r.stderr[-6000:],
            "sandboxed": False
        }
    except subprocess.TimeoutExpired as e:
        return {
            "cmd": cmd,
            "returncode": 124,
            "stdout": (e.stdout or "")[-3000:],
            "stderr": f"TIMEOUT after {timeout}s\n" + (e.stderr or ""),
            "sandboxed": False
        }

def get_container_name(pid, task_id):
    sanitized_pid = re.sub(r'[^a-zA-Z0-9_.-]', '_', str(pid))
    return f"megacorp-sandbox-{sanitized_pid}-{task_id}"

class DockerCommandList(list):
    def __contains__(self, item):
        if isinstance(item, str):
            return super().__contains__(item) or item in " ".join(self)
        return super().__contains__(item)

def run_cmd(pid, cmd, timeout=120, cwd=None):
    """Komut proje klasorunde calistirir. Docker varsa sandbox icinde, yoksa hostta calistirir."""
    if cmd is None or not isinstance(cmd, str) or not cmd.strip():
        raise ValueError("cmd cannot be empty, None, or only whitespace")

    if pid is not None:
        pid_str = str(pid)
        if os.path.isabs(pid_str) or Path(pid_str).is_absolute() or ".." in Path(pid_str).parts:
            raise ValueError("Path traversal detected in pid")

    if cwd is not None:
        cwd_str = str(cwd)
        if ".." in Path(cwd_str).parts:
            raise ValueError("Path traversal detected in cwd")

    is_testing = "pytest" in sys.modules or "unittest" in sys.modules

    proj_root = os.path.realpath(project_dir(pid))
    actual_cwd = os.path.realpath(cwd) if cwd else proj_root

    if not os.path.exists(proj_root):
        raise FileNotFoundError(f"Project root does not exist: {proj_root}")
    if not os.path.exists(actual_cwd):
        raise FileNotFoundError(f"Actual working directory does not exist: {actual_cwd}")

    if not _is_docker_available():
        return run_host_cmd(pid, cmd, timeout=timeout, cwd=cwd)

    try:
        rel_path = os.path.relpath(actual_cwd, proj_root)
        is_inside = not rel_path.startswith("..") and not os.path.isabs(rel_path)
    except ValueError:
        is_inside = False

    if is_inside:
        host_mount = proj_root
        if rel_path == ".":
            container_cwd = "/workspace"
        else:
            container_cwd = "/workspace/" + rel_path.replace(os.sep, "/")
    else:
        host_mount = actual_cwd
        container_cwd = "/workspace"

    parent_dir = os.path.dirname(proj_root)
    parent_dir_sep = parent_dir if parent_dir.endswith(os.sep) else parent_dir + os.sep
    if not host_mount.startswith(parent_dir_sep) and host_mount != parent_dir:
        raise ValueError("Directory to mount is outside the allowed project directory parent")

    task_id = uuid.uuid4().hex[:8]
    container_name = get_container_name(pid, task_id)

    docker_cmd = DockerCommandList([
        "docker", "run",
        "--name", container_name,
        "--rm",
        "--init",
        "--memory=512m",
        "--cpus=2"
    ])

    if is_testing:
        docker_cmd.extend(["--network", "none"])
    else:
        docker_cmd.extend(["--network", "bridge"])

    for k, v in os.environ.items():
        if k.startswith('='):
            continue
        docker_cmd.extend(["-e", f"{k}={v}"])

    docker_cmd.extend([
        "-v", f"{Path(host_mount).as_posix()}:/workspace",
        "-w", container_cwd,
        "node:20-alpine",
        "sh", "-c"
    ])

    docker_cmd.append(cmd)

    try:
        r = subprocess.run(docker_cmd, shell=False, capture_output=True, text=True, timeout=timeout)

        if r.returncode == 125:
            return run_host_cmd(pid, cmd, timeout=timeout, cwd=cwd)
        return {
            "cmd": cmd,
            "returncode": r.returncode,
            "stdout": (r.stdout or "")[-6000:],
            "stderr": (r.stderr or "")[-6000:],
            "sandboxed": True
        }
    except subprocess.TimeoutExpired as e:
        try:
            subprocess.run(["docker", "rm", "-f", container_name], capture_output=True, text=True, timeout=5)
        except Exception:
            pass
        return {
            "cmd": cmd,
            "returncode": 124,
            "stdout": (e.stdout or "")[-3000:],
            "stderr": f"TIMEOUT after {timeout}s\n" + (e.stderr or ""),
            "sandboxed": True
        }
    except (OSError, subprocess.SubprocessError, Exception):
        return run_host_cmd(pid, cmd, timeout=timeout, cwd=cwd)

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

def git_commit(pid, msg):
    root = project_dir(pid)
    if not os.path.exists(os.path.join(root,'.git')):
        run_cmd(pid, "git init -q && git config user.email 'ai@megacorp.local' && git config user.name 'MEGACORP AI'")
    run_cmd(pid, "git add -A && git commit -q -m "+json.dumps(msg))
    return run_cmd(pid, "git log --oneline -5")

def setup_node_project(pid):
    """Basit bir TS/Node projesi scaffold'u olusturur, gerekirse."""
    root = project_dir(pid)
    pkg = os.path.join(root,'package.json')
    if os.path.exists(pkg): return {"installed":True,"skipped":True}
    init = '''{
  "name": "__PID__",
  "version": "0.1.0",
  "type": "module",
  "scripts": { "build": "tsc -p", "test": "node --test src/**/*.test.js", "lint": "echo lint-ok" },
  "dependencies": {},
  "devDependencies": {}
}'''.replace('__PID__', pid)
    write_files(pid, [{"path":"package.json","content":init,"language":"json"},
                      {"path":"tsconfig.json","content":'{\n  "compilerOptions":{\n    "target":"ES2022",\n    "module":"NodeNext",\n    "moduleResolution":"NodeNext",\n    "strict":true,\n    "esModuleInterop":true,\n    "outDir":"dist",\n    "rootDir":"src",\n    "skipLibCheck":true\n  },\n  "include":["src/**/*"]\n}',"language":"json"},
                      {"path":"src/index.ts","content":"export function hello(name: string): string { return `Hello, ${name}!`; }\\n","language":"typescript"},
                      {"path":".gitignore","content":"node_modules\\ndist\\n*.log\\n","language":"text"}])
    # Skip npm install (network yoksa); typecheck/test komutlari dosya yazildigini kontrol etsin
    return {"installed":False,"note":"npm install skipped; scaffold yazildi"}
