#!/usr/bin/env python3
"""MEGACORP-AI OS — CLI client.
Usage:
  python3 os/cli.py "Kurucu mesaji"
  python3 os/cli.py --list
  python3 os/cli.py --project <id>
  python3 os/cli.py --events
  python3 os/cli.py --models
  python3 os/cli.py --vectors
"""
import sys, os, json, time, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
API = os.environ.get("MEGACORP_API","http://127.0.0.1:5679")
import db as dbmod
dbmod.ensure()
import engine
from db import _get_sqlite, _execute

def req(method, path, body=None, timeout=120):
    url = API + path
    data = json.dumps(body).encode() if body else None
    r = urllib.request.Request(url, data=data, method=method, headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        return {"error": str(e)}

def wait_project(pid, timeout=300):
    start = time.time()
    while time.time()-start < timeout:
        d = req("GET", f"/api/projects/{pid}")
        if "error" in d: print("err",d); time.sleep(2); continue
        tasks = d.get("tasks",[])
        states = {t["status"] for t in tasks}
        done = sum(1 for t in tasks if t["status"]=="done")
        fail = sum(1 for t in tasks if t["status"]=="failed")
        skip = sum(1 for t in tasks if t["status"]=="skipped")
        pend = sum(1 for t in tasks if t["status"]=="pending")
        runn = sum(1 for t in tasks if t["status"]=="running")
        print(f"  pending={pend} running={runn} done={done} failed={fail} skipped={skip}  ", end="\r")
        if states.issubset({"done","failed","skipped"}) and tasks:
            print(); return d
        time.sleep(3)
    return d

if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] in ("-h","--help"):
        print(__doc__); sys.exit(0)
    if args[0] == "--list":
        d = req("GET","/api/projects"); print(json.dumps(d,indent=2,ensure_ascii=False)); sys.exit(0)
    if args[0] == "--events":
        d = req("GET","/api/events?limit=20"); print(json.dumps(d,indent=2,ensure_ascii=False)); sys.exit(0)
    if args[0] == "--models":
        d = req("GET","/api/models/usage"); print(json.dumps(d,indent=2,ensure_ascii=False)); sys.exit(0)
    if args[0] == "--vectors":
        import vectordb
        print(json.dumps(vectordb.stats(), indent=2, ensure_ascii=False))
        sys.exit(0)
    if args[0] == "--project":
        pid = args[1]; d = req("GET", f"/api/projects/{pid}"); print(json.dumps(d,indent=2,ensure_ascii=False)); sys.exit(0)
    msg = " ".join(args)
    print(f"🚀 Calistiriliyor: {msg[:80]}")
    pid = engine.run_project(msg)
    print(f"\n✅ Proje tamamlandi: {pid}")
    tasks = _execute("SELECT task_id,task_type,status FROM tasks WHERE project_id=? ORDER BY task_id", (pid,), fetch="all") or []
    print("\nTasklar:")
    for t in tasks: print(f"  {t['task_id']:4} {t['task_type']:14} {t['status']}")
    print(f"\nDosyalar: projects/{pid}/")
