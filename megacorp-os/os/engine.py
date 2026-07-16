"""
MEGACORP-AI OS — Core Execution Engine
Planner → Router → Worker Parallel → Consensus → Critic → Self-Heal loop → Save
"""
import os, sys, json, time, uuid, traceback
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from db import (ensure, project_create, task_create, tasks_ready, task_mark,
                project_state_set, event_emit, audit, dept_upsert, dept_get,
                project_get, task_get, mem_get)
from agents import (planner_agent, router_agent, worker_agent, critic_agent,
                    consensus_agent, error_classifier, fix_generator, ROLE_DESCRIPTIONS)
from tools import write_files, run_cmd, apply_patches, setup_node_project, project_dir, git_commit
from llm import chat

WORKER_COUNT_BY_DEPT = {
    "engineering": 4,
    "design": 3,
    "qa": 3,
    "security": 1,
    "devops": 1,
    "gtm": 2,
    "sales": 1,
    "customer_success": 1,
    "legal": 1,
    "finance": 1,
    "hr": 1,
    "product": 1
}
MAX_SELF_HEAL = 4

def _unique_id(prefix="P"):
    return prefix + "_" + uuid.uuid4().hex[:8]

def create_project(founder_message, title=None, priority="P2"):
    pid = _unique_id("PRJ")
    title = title or founder_message[:60].strip()
    project_create(pid, title, founder_message, priority)
    event_emit("project.created", {"pid":pid,"title":title}, pid=pid)
    audit(pid, None, "engine", "project_created", {"title":title})
    return pid

def plan_project(pid, goal):
    plan, meta = planner_agent(goal, project_id=pid)
    tasks = plan.get("tasks", [])
    project_state_set(pid, "PLANNING")
    for t in tasks:
        task_create(t['id'], pid, t['type'], t['title'], deps=t.get('depends_on',[]))
    event_emit("project.planned", {"pid":pid,"task_count":len(tasks),"model":meta["model"]}, pid=pid)
    audit(pid, None, "planner", "plan_ready", {"tasks":len(tasks), "model":meta["model"]})
    return tasks

def _department_context(pid, dept):
    """Departmana ait onceki gorevlerin ciktisindan ozet baglam uret."""
    dept_mem = dept_get(pid, dept) or {"context":{}}
    proj = project_get(pid) or {}
    proj = {k:v for k,v in proj.items() if k in ("project_id","title","summary","architecture","current_state","decisions")}
    return {"project": proj, "department_memory": dept_mem["context"], }

def execute_task(pid, task, retry_count=0, previous_error=None):
    tid = task['task_id']; ttype = task['task_type']
    project_state_set(pid, _state_for(ttype))
    task_mark(tid, "running")
    event_emit("task.started", {"tid":tid,"type":ttype}, pid=pid, tid=tid)

    # Routing
    route, _rmeta = router_agent(ttype, task['title'], project_id=pid)
    dept = route.get("department") or _fallback_dept(ttype)
    n_workers = int(route.get("parallel_agents") or WORKER_COUNT_BY_DEPT.get(dept, 1))
    n_workers = max(1, min(4, n_workers))

    dept_ctx = _department_context(pid, dept)
    user_prompt = f"""GOREV ID: {tid}
GOREV TIPI: {ttype}
BASLIK: {task['title']}
PROJE: {json.dumps(dept_ctx['project'], ensure_ascii=False)}
DEPARTMAN HAFIZASI: {json.dumps(dept_ctx['department_memory'], ensure_ascii=False)[:4000]}
{"ONCEKI HATA: " + json.dumps(previous_error, ensure_ascii=False) if previous_error else ""}

Bu gorev icin gereken tum dosyalari olustur. Kod/dokuman uret. JSON formatinda don:
{{ "files": [{{"path":"...","language":"...","content":"..."}}], "notes":"...", "commands_to_run":[] }}
Calisan, testleri gecen, production-ready kod uret. Bos/placeholder birakma."""
    role_desc = ROLE_DESCRIPTIONS.get(ttype, "Senior Software Engineer.")

    # Paralel worker
    solutions = []
    for i in range(n_workers):
        try:
            sol, meta = worker_agent(ttype, role_desc, user_prompt + f"\n\n[Paralel worker {i+1}/{n_workers} — ozgun, farkli bir yaklasim dene.]",
                                     parallel_idx=i, project_id=pid, task_id=tid)
            sol["_meta"] = meta
            solutions.append(sol)
        except Exception as e:
            audit(pid, tid, "worker", "worker_error", {"error":str(e),"idx":i})
            continue
    if not solutions:
        task_mark(tid, "failed"); event_emit("task.failed",{"tid":tid,"reason":"no worker returned"},pid=pid,tid=tid)
        return {"status":"failed","reason":"workers all failed"}

    # Consensus (birden cozum varsa)
    if len(solutions) > 1:
        cons, cmeta = consensus_agent(solutions, task['title'], project_id=pid, task_id=tid)
        winner_idx = cons.get("winner_index", 0)
        if winner_idx >= len(solutions): winner_idx = 0
        chosen = solutions[winner_idx]
    else:
        chosen = solutions[0]
        cons = {"winner": "Agent_A", "total_score": 0, "reason": "single solution"}

    # Dosyalari yaz
    files = chosen.get("files", [])
    project_dir(pid)
    # ensure node project scaffold if code
    if ttype in ("backend","frontend","mobile","architecture","database"):
        setup_node_project(pid)
    written = []
    if files:
        written = write_files(pid, files)

    # Komutlari calistir (build/test) — Self-heal ile
    commands = chosen.get("commands_to_run", [])
    # Always run type-check + tests if package.json exists
    pkg = os.path.join(project_dir(pid), "package.json")
    if ttype in ("backend","frontend","mobile") and os.path.exists(pkg):
        for cmd in ["npm run build 2>&1 | tail -100", "npm test 2>&1 | tail -100"]:
            if cmd not in commands: commands.insert(0, cmd)

    run_results = []
    final_ok = True; last_error = None
    for cmd in commands:
        r = run_cmd(pid, cmd, timeout=180)
        run_results.append(r)
        if r['returncode'] != 0:
            final_ok = False; last_error = r; break

    heal_attempts = 0
    while not final_ok and heal_attempts < MAX_SELF_HEAL:
        heal_attempts += 1
        audit(pid,tid,"selfheal",f"attempt_{heal_attempts}",{"cmd":last_error['cmd'],"stderr":last_error['stderr'][-500:]})
        # classify error
        err_info, _ = error_classifier(last_error['stderr'] or last_error['stdout'], project_id=pid, task_id=tid)
        # gather current file contents for context
        files_ctx = {}
        for wp in written[:5]:
            try:
                with open(wp,'r',encoding='utf-8') as fh: files_ctx[os.path.relpath(wp,project_dir(pid))] = fh.read()[-3000:]
            except: pass
        # fix
        try:
            fix, _ = fix_generator(err_info, files_ctx, project_id=pid, task_id=tid)
        except Exception as e:
            fix = {"patches":[],"explanation":"fix gen failed: "+str(e)}
        patches = fix.get("patches", [])
        if patches:
            applied = apply_patches(pid, patches)
            audit(pid,tid,"selfheal","patches_applied",{"applied":applied,"fix":fix.get('explanation')})
        else:
            # fix generator patch uretmediyse: ajani tumden tekrar kostur
            user_prompt2 = user_prompt + f"\n\nSON HATA (stderr):\n{last_error['stderr'][-3000:]}\n\nLUTFEN BU HATAYI DUZELTEREK KODU TEKRAR URET. Dosyalari tam yaz."
            try:
                chosen, _ = worker_agent(ttype, role_desc, user_prompt2, project_id=pid, task_id=tid)
                if chosen.get("files"):
                    write_files(pid, chosen["files"])
            except Exception as e:
                audit(pid,tid,"selfheal","rework_error",{"error":str(e)})
        # retest
        final_ok = True; last_error = None
        for cmd in commands:
            r = run_cmd(pid, cmd, timeout=180)
            run_results.append(r)
            if r['returncode'] != 0:
                final_ok = False; last_error = r; break

    # Critic
    crit_input = json.dumps({
        "files": [{"path":f["path"],"content":f["content"][:3000]} for f in files[:3]],
        "run_results": [{"cmd":r['cmd'],"returncode":r['returncode'],"stderr":r['stderr'][-1000:]} for r in run_results],
        "notes": chosen.get("notes","")
    }, ensure_ascii=False)
    critic_resp, cmeta = critic_agent(crit_input, kind="code", project_id=pid, task_id=tid)

    score = critic_resp.get("total_score",0)
    approved = critic_resp.get("approved",False) or (score >= 70 and final_ok)

    # Eger critic onaylamadiysa ve self-heal hakki kaldiysa tekrar dene
    if not approved and heal_attempts < MAX_SELF_HEAL:
        user_prompt3 = user_prompt + f"\n\nCRITIC feedback:\n{json.dumps(critic_resp,ensure_ascii=False)}\n\nLutfen belirtilen sorunlari duzeltip tekrar uret."
        try:
            chosen2, _ = worker_agent(ttype, role_desc, user_prompt3, project_id=pid, task_id=tid)
            if chosen2.get("files"):
                write_files(pid, chosen2["files"])
                chosen = chosen2
                # quick retest
                final_ok = True
                for cmd in commands:
                    r = run_cmd(pid, cmd, timeout=180); run_results.append(r)
                    if r['returncode']!=0: final_ok = False
                approved = final_ok
        except Exception as e:
            audit(pid,tid,"critic","rework_error",{"error":str(e)})

    # Kaydet
    task_mark(tid, "done" if (approved and final_ok) else "failed",
              result={"files":written,"notes":chosen.get("notes",""),"critic":critic_resp,"consensus":cons,"run_summary":[{"cmd":r['cmd'],"rc":r['returncode']} for r in run_results[-6:]]},
              score=score)
    # Departman hafizasi guncelle
    dept_upsert(pid, dept, {
        "last_task": tid,
        "last_score": score,
        "artifacts": [os.path.relpath(w, project_dir(pid)) for w in written[-10:]],
        "notes": chosen.get("notes","")
    })
    event_emit("task.completed" if (approved and final_ok) else "task.failed",
               {"tid":tid,"score":score,"approved":approved}, pid=pid, tid=tid)
    git_commit(pid, f"task {tid} ({ttype}) — score {score}")
    return {"status":"done" if (approved and final_ok) else "failed","tid":tid,"score":score,"files":written}

def _state_for(ttype):
    return {
        "architecture":"ARCHITECTURE",
        "database":"ARCHITECTURE",
        "ui":"ARCHITECTURE",
        "backend":"DEVELOPMENT","frontend":"DEVELOPMENT","mobile":"DEVELOPMENT",
        "test":"TESTING","qa":"TESTING",
        "deployment":"DEPLOYMENT","devops":"DEPLOYMENT",
        "security":"TESTING",
        "content":"MONITORING","docs":"MONITORING","legal":"MONITORING","pricing":"MONITORING",
    }.get(ttype, "DEVELOPMENT")

def _fallback_dept(ttype):
    return {
        "architecture":"engineering","database":"engineering","backend":"engineering","frontend":"engineering","mobile":"engineering",
        "ui":"design","ux":"design",
        "security":"security","threat_model":"security",
        "deployment":"devops","devops":"devops",
        "pricing":"finance","budget":"finance",
        "legal":"legal","contracts":"legal",
        "content":"gtm","marketing":"gtm",
        "sales":"sales","partner":"sales",
        "support":"customer_success","docs":"customer_success",
        "test":"qa","qa":"qa"
    }.get(ttype,"engineering")

def run_project(founder_message, title=None, priority="P2", existing_pid=None, max_cycles=None):
    """Bir projeyi tum asamalariyla sonlandirana kadar calistirir."""
    ensure()
    if existing_pid:
        pid = existing_pid
        print(f"[engine] Resuming project {pid}")
    else:
        pid = create_project(founder_message, title, priority)
        print(f"[engine] Created project {pid}")
    tasks = plan_project(pid, founder_message)
    print(f"[engine] Planned {len(tasks)} tasks")

    cycles = 0
    while True:
        ready, blocked = tasks_ready(pid)
        if blocked:
            for b in blocked:
                print(f"[engine]   ⏭️  {b['task_id']} ({b['task_type']}) skipped — dep failed")
        if not ready:
            # Proje bitti mi kontrol
            pending = __import__('sqlite3').connect(__import__('os').path.join(os.path.dirname(__file__),'..','memory','megacorp.db'))
            pending.row_factory = __import__('sqlite3').Row
            remaining = list(pending.execute("SELECT task_id,status FROM tasks WHERE project_id=? AND status NOT IN ('done','failed')",(pid,)))
            pending.close()
            if not remaining: break
            print(f"[engine] Waiting for {len(remaining)} tasks (deps not met)...")
            time.sleep(0.5)
            cycles += 1
            if max_cycles and cycles > max_cycles: break
            continue
        # Her donemde tum ready taskler paralel calisabilir, ama sade akista sirayla:
        for t in ready:
            print(f"[engine] Executing {t['task_id']} ({t['task_type']}): {t['title'][:60]}")
            try:
                r = execute_task(pid, dict(t))
                print(f"[engine]   → {r['status']} score={r.get('score')} files={len(r.get('files',[]))}")
            except Exception as e:
                traceback.print_exc()
                task_mark(t['task_id'], "failed")
                event_emit("task.failed", {"tid":t['task_id'],"error":str(e)}, pid=pid, tid=t['task_id'])
                print(f"[engine]   → failed: {e}")
        cycles += 1
        if max_cycles and cycles > max_cycles: break
    project_state_set(pid, "MONITORING")
    event_emit("project.completed", {"pid":pid}, pid=pid)
    audit(pid, None, "engine", "project_completed")
    return pid

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("message", nargs="?", default="Bir SaaS icin AI destekli PDF sozlesme ozetleme modulu gelistir. Web ve mobilden calissin, GDPR uyumlu olsun, ucretsiz 5 hak, Pro sinirsiz.")
    p.add_argument("--title", default=None)
    args = p.parse_args()
    pid = run_project(args.message, args.title)
    print(f"\n✅ Project {pid} completed. See projects/{pid}/")
