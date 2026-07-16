# Codebase Investigation Report: Docker Sandboxing, Intelligent Patching & Cost Optimization

## Executive Summary
This report presents an in-depth investigation of the MEGACORP-AI OS repository to support implementation of Docker Sandboxing (R1), Intelligent Patching (R2), and Dynamic Cost & Token Optimization (R3). By improving execution security, fuzzy patch matching, and cost-aware budget/model routing, we can enhance the robustness, safety, and efficiency of the multi-agent AI operating system.

---

## 1. Existing System Architecture and Findings
MEGACORP-AI OS is a multi-agent system built on a structured pipeline:
1. **Planner (`os/agents.py`)**: Receives the user goal and maps it to a task graph.
2. **Router (`os/agents.py`)**: Determines the target department and parallel worker count.
3. **Workers (`os/agents.py` & `os/engine.py`)**: Execute tasks in parallel (1-4 workers).
4. **Consensus (`os/agents.py`)**: Compares solutions across 6 criteria to elect a winner.
5. **Tools (`os/tools.py`)**: Performs file operations, runs terminal commands (`run_cmd`), and applies patches (`apply_patches`).
6. **Critic (`os/agents.py`)**: Validates code quality and test execution.
7. **Self-Heal Loop (`os/engine.py`)**: Catches build/test errors, classifies them, generates patches via LLM, applies them, and re-tests (up to 4 attempts).

### Key Findings & Pain Points
- **Unsandboxed Host Execution**: Currently, `run_cmd` executes code directly on the host using `subprocess.run` with `shell=True`. If the AI generates destructive or malicious scripts, they run directly on the developer's computer.
- **Fragile Patching (String Replace)**: `apply_patches` uses standard Python `string.replace` for target snippets. If the generated `old_snippet` contains different line endings (`\r\n` vs `\n`), minor indentation mismatches, or missing semicolons, the patch failover appends the patch code directly to the end of the file. This frequently introduces syntax errors and breaks the codebase.
- **Expensive Static Routing & Workloads**: Low-priority projects or simple tasks consume the same model pipeline (Mistral Large/Devstral) and parallel worker count (up to 4 agents) as high-priority, complex tasks. This leads to high prompt/completion token volumes and budget depletion.

---

## 2. R1: Docker Sandboxing Design

### Objective
Isolate execution of generated tests, builds, and code within a secure container sandbox if Docker is available. Fallback to host execution if Docker is missing.

### Recommended Direction
1. **Docker Detection**: Programmatically check if the Docker CLI is present and the daemon is active using `shutil.which("docker")` and a fast health check `docker ps`. Cache the result.
2. **Sandboxed Command Wrapping**:
   - Translate the host workspace path `project_dir(pid)` to a container volume mount.
   - Run the command using a sandboxed image (e.g. `node:20-alpine`) with `--network none` to prevent exfiltration, resource limits (`--memory=512m`), and automatic cleanup (`--rm`).
   - Run the command via `sh/bash -c` inside the container.
3. **Liveness & Timeout Enforcement**:
   - Provide a unique container name (e.g. `mg_sandbox_<uuid>`).
   - If Python's `subprocess.run` timeout expires, trap the `TimeoutExpired` exception, execute `docker kill <container_name>` to free resources, and return a timeout response.

### Proposed Code (Diff / Patch)
```python
# In os/tools.py

import uuid

_DOCKER_AVAILABLE = None

def is_docker_available():
    global _DOCKER_AVAILABLE
    if _DOCKER_AVAILABLE is not None:
        return _DOCKER_AVAILABLE
    import shutil
    if not shutil.which("docker"):
        _DOCKER_AVAILABLE = False
        return False
    try:
        r = subprocess.run(["docker", "ps"], capture_output=True, timeout=3)
        _DOCKER_AVAILABLE = (r.returncode == 0)
    except Exception:
        _DOCKER_AVAILABLE = False
    return _DOCKER_AVAILABLE

def run_cmd(pid, cmd, timeout=120, cwd=None):
    """Komut proje klasorunde calistirir. Docker varsa sandbox icinde kosturur."""
    cwd_path = cwd or project_dir(pid)
    abs_cwd = os.path.abspath(cwd_path)
    
    if is_docker_available():
        image = os.environ.get("MEGACORP_SANDBOX_IMAGE", "node:20-alpine")
        container_name = f"mg_sandbox_{uuid.uuid4().hex[:8]}"
        
        # Windows host paths must be formatted correctly for Docker mounts.
        # Docker Desktop on Windows handles drive prefixes natively (e.g., C:\path).
        docker_cmd = [
            "docker", "run", "--rm",
            "--name", container_name,
            "--network", "none",
            "-v", f"{abs_cwd}:/workspace",
            "-w", "/workspace",
            image,
            "sh", "-c", cmd
        ]
        try:
            r = subprocess.run(docker_cmd, capture_output=True, text=True, timeout=timeout)
            return {
                "cmd": cmd,
                "returncode": r.returncode,
                "stdout": r.stdout[-6000:],
                "stderr": r.stderr[-6000:],
                "sandboxed": True
            }
        except subprocess.TimeoutExpired as e:
            # Kill the hung container container immediately
            subprocess.run(["docker", "kill", container_name], capture_output=True)
            return {
                "cmd": cmd,
                "returncode": 124,
                "stdout": (e.stdout or "")[-3000:],
                "stderr": f"TIMEOUT after {timeout}s in sandbox\n" + (e.stderr or ""),
                "sandboxed": True
            }
    else:
        # Fallback to local host execution
        try:
            r = subprocess.run(cmd, shell=True, cwd=abs_cwd, capture_output=True, text=True, timeout=timeout)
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
```

---

## 3. R2: Intelligent Patching Design

### Objective
Make `apply_patches` resilient to spacing, line endings (CRLF vs LF), minor indentation deviations, and slight character mismatches.

### Recommended Direction
Perform multi-tiered patching:
1. **Exact String Match**: Fast path.
2. **Normalized Line Ending Match**: Convert CRLF/LF to LF, check for substring, perform replacement, and convert back to original formatting.
3. **Sliding-Window Fuzzy Matching**:
   - Split file content and `old_snippet` into lines.
   - Clean/strip whitespace from lines.
   - Slide a window of size `n` (close to snippet line count) across file lines.
   - Calculate line-level similarity using `difflib.SequenceMatcher`.
   - If similarity ratio > 0.7, consider it a match. Replace the slice of lines with the `new_snippet` lines.
   - Auto-indent the first line of the `new_snippet` using the matched file line's original indentation.
4. **Append Fallback**: Append to end only if there's no match. Ensure no duplicate appending.

### Proposed Code (Diff / Patch)
```python
# In os/tools.py

def match_fuzzy_lines(content_lines, old_lines):
    """
    Finds the start and end line indices in content_lines that best match old_lines.
    Returns (start_idx, end_idx, score) or None.
    """
    import difflib
    # Clean leading/trailing spaces and skip empty lines in snippet
    norm_content = [line.strip() for line in content_lines]
    norm_old = [line.strip() for line in old_lines if line.strip()]
    if not norm_old:
        return None
    
    n_old = len(norm_old)
    n_content = len(norm_content)
    if n_content < n_old:
        return None
        
    best_idx = -1
    best_score = 0.0
    best_w_size = n_old
    
    # Check windows ranging from n_old - 2 to n_old + 2
    for w_size in range(max(1, n_old - 2), min(n_content, n_old + 3)):
        for i in range(n_content - w_size + 1):
            window = norm_content[i:i+w_size]
            window_clean = [w for w in window if w]
            if not window_clean:
                continue
            matcher = difflib.SequenceMatcher(None, norm_old, window_clean)
            score = matcher.ratio()
            if score > best_score:
                best_score = score
                best_idx = i
                best_w_size = w_size
                
    if best_score > 0.7:
        return best_idx, best_idx + best_w_size, best_score
    return None

def apply_patches(pid, patches):
    """patches: [{file, old_snippet, new_snippet}]
    Applies patches using exact matching, newline normalization, and sliding-window fuzzy matching."""
    root = project_dir(pid)
    applied = []
    for pt in patches:
        target = os.path.normpath(os.path.join(root, pt['file']))
        if not target.startswith(root): continue
        if not os.path.exists(target):
            continue
        
        with open(target, 'r', encoding='utf-8') as f:
            content = f.read()
            
        old = pt.get('old_snippet', '')
        new = pt.get('new_snippet', '')
        
        # 1. Exact Match
        if old and old in content:
            content = content.replace(old, new, 1)
            with open(target, 'w', encoding='utf-8') as f:
                f.write(content)
            applied.append({"file": pt['file'], "status": "replaced_exact"})
            continue
            
        # 2. Normalized Line Endings Match
        old_norm = old.replace('\r\n', '\n').replace('\r', '\n')
        content_norm = content.replace('\r\n', '\n').replace('\r', '\n')
        if old and old_norm in content_norm:
            parts = content_norm.split(old_norm, 1)
            new_norm = new.replace('\r\n', '\n').replace('\r', '\n')
            patched_norm = parts[0] + new_norm + parts[1]
            if '\r\n' in content:
                patched_norm = patched_norm.replace('\n', '\r\n')
            with open(target, 'w', encoding='utf-8') as f:
                f.write(patched_norm)
            applied.append({"file": pt['file'], "status": "replaced_normalized"})
            continue
            
        # 3. Fuzzy Line Match
        if old:
            content_lines = content.splitlines(keepends=True)
            old_lines = old.splitlines()
            fuzzy_match = match_fuzzy_lines(content_lines, old_lines)
            if fuzzy_match:
                start_idx, end_idx, score = fuzzy_match
                new_lines = new.splitlines(keepends=True)
                
                # Keep ending newline if it existed
                if new_lines and not new_lines[-1].endswith('\n'):
                    if end_idx <= len(content_lines) and content_lines[end_idx-1].endswith('\n'):
                        new_lines[-1] = new_lines[-1] + '\n'
                
                # Apply indentation alignment to new lines
                if content_lines[start_idx] and new_lines:
                    orig_indent = len(content_lines[start_idx]) - len(content_lines[start_idx].lstrip())
                    new_indent = len(new_lines[0]) - len(new_lines[0].lstrip())
                    if orig_indent > 0 and new_indent == 0:
                        indent_str = content_lines[start_idx][:orig_indent]
                        new_lines = [indent_str + line for line in new_lines]
                        
                content_lines[start_idx:end_idx] = new_lines
                with open(target, 'w', encoding='utf-8') as f:
                    f.write("".join(content_lines))
                applied.append({"file": pt['file'], "status": f"replaced_fuzzy (score {score:.2f})"})
                continue
                
        # 4. Fallback Appending
        if new:
            if new not in content:
                content += "\n\n// === MEGACORP AUTO-PATCH ===\n" + new + "\n"
                with open(target, 'w', encoding='utf-8') as f:
                    f.write(content)
                applied.append({"file": pt['file'], "status": "appended"})
            else:
                applied.append({"file": pt['file'], "status": "already_applied"})
                
    return applied
```

---

## 4. R3: Dynamic Cost & Token Optimization Design

### Objective
Reduce token consumption and resource spend dynamically based on **project priority**, **remaining daily budget**, and **context size**.

### Optimization Vectors

#### 1. Dynamic Parallel Agent Reduction (Budget/Priority Aware)
- If the project priority is low (`P3`) or the daily remaining budget is under 20%, force the execution to bypass parallel workers (`n_workers = 1`) and consensus routing.
- If the priority is `P2` (default), cap the worker count at a maximum of 2.
- Only allow the maximum 3-4 workers for `P1` priority projects when budget is healthy.

#### 2. Dynamic Model Downgrading (Budget/Priority Aware)
- Modify `pick_account` in `os/llm.py` to evaluate the total remaining daily budget.
- If the budget utilized across accounts is >85% or the project priority is `P3`, automatically downgrade requests utilizing the expensive `mistral-large` model to the much cheaper `devstral` or `codestral` model.

#### 3. Intelligent Prompt Context Pruning (Token Optimization)
- When the conversational prompt grows excessively large (e.g. >12k tokens), automatically prune older turn messages, keeping only the system prompt and the last 2 turns. This prevents context-window saturation and lowers input token charges.
- Dynamically scale back RAG retrieval count (e.g. from 4 to 2 matches) if the input message size is large.

#### 4. Self-Heal Model Escalation
- In `os/engine.py`, if a build fails, start with the cheap `general_dev` model for patch generation (`fix_generator`).
- If it fails repeatedly (retry attempt >= 2), escalate the task type dynamically to `stubborn_bug` (which triggers `mistral-large`), solving the bug with high accuracy instead of wasting 4 repetitive iterations of the cheaper model.

---

## 5. Verification Plan

### R1 Verification
- Enable Docker on the target environment.
- Run a simple command like `npm run test` or `echo hello`.
- Inspect the logs or `audit_log` to verify that `sandboxed` is `True` and the command executed within a volume-mounted container.
- Disable Docker and verify the system seamlessly falls back to host execution without errors.

### R2 Verification
- Create a test file with CRLF line endings.
- Attempt to patch it using a snippet containing LF line endings or missing trailing semicolons.
- Confirm the matching status resolves to `replaced_normalized` or `replaced_fuzzy` instead of falling back to appending at the end of the file.

### R3 Verification
- Create a `P3` project and verify the engine invokes exactly 1 worker.
- Set a low limit for the daily accounts in `model.daily_limits` (e.g., 0.05 USD) to simulate budget depletion, and verify that routing downgrades `mistral-large` calls.
