"""
MEGACORP-AI OS — REST API (Python ThreadingHTTPServer, port 5679)

Uygulama seviyesi hatalar da standart JSON formatina cevrilir. Uretimde Express
gateway (server/index.js, port 5680) on katman olarak calisir; dogrudan bu API'ye
erisim de tamamen islevseldir (iki katmanli guvenlik).
"""
import json, os, sys, time, threading, traceback, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, os.path.dirname(__file__))
from db import (ensure, project_get, mem_get, mem_set, task_get,
                audit, event_emit, events_poll, event_mark_done,
                model_usage_today, project_create, project_list,
                project_detail, tasks_for_project, health as db_health,
                _get_sqlite, _execute)
from engine import run_project, execute_task
import vectordb

PORT = int(os.environ.get("MEGACORP_PORT", "5679"))


def _json(r, code, obj):
    # BaseHTTPRequestHandler headers_sent kontrolu
    if getattr(r, '_headers_sent', False):
        return
    r._headers_sent = True
    r.send_response(code)
    r.send_header("Content-Type", "application/json; charset=utf-8")
    r.send_header("Access-Control-Allow-Origin", "*")
    r.send_header("Access-Control-Allow-Headers", "Content-Type,X-Trace-Id")
    r.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
    r.end_headers()
    r.wfile.write(json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8"))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[api] " + (fmt % args) + "\n")

    def do_OPTIONS(self):
        self.send_response(204); self.end_headers()

    # ---------- GET ----------
    def do_GET(self):
        u = urlparse(self.path); p = u.path; q = parse_qs(u.query)
        trace_id = self.headers.get("X-Trace-Id", str(uuid.uuid4()))
        try:
            if p == "/api/health":
                return _json(self, 200, {"ok": True, "time": time.time(),
                                          "traceId": trace_id,
                                          "db": db_health()})
            if p == "/api/health/vectors":
                return _json(self, 200, {
                    "ok": True, "traceId": trace_id,
                    "stats": vectordb.stats(),
                    "persistence": vectordb.verify_persistence(),
                })
            if p == "/api/projects":
                return _json(self, 200, {"projects": project_list(50)})
            if p.startswith("/api/projects/"):
                pid = p.split("/api/projects/")[1].split("/")[0]
                proj = project_detail(pid)
                if not proj:
                    return _json(self, 404, _err("NOT_FOUND", "Project not found", False, trace_id))
                tasks = tasks_for_project(pid)
                rows = _execute(
                    "SELECT event_type,status,created_at FROM event_bus WHERE project_id=? ORDER BY id DESC LIMIT 50",
                    (pid,), fetch="all") or []
                return _json(self, 200, {"project": dict(proj), "tasks": [dict(t) for t in tasks], "events": rows})
            if p == "/api/events":
                evts = events_poll(limit=int(q.get("limit", [20])[0]))
                return _json(self, 200, {"events": evts})
            if p == "/api/models/usage":
                out = {}
                for i in range(1, 5):
                    acct = f"openrouter_acct{i}"
                    out[acct] = model_usage_today(acct)
                return _json(self, 200, {"usage": out, "limits": mem_get("model.daily_limits")})
            if p == "/api/memory":
                key = q.get("key", ["company.name"])[0]
                return _json(self, 200, {"key": key, "value": mem_get(key)})
            if p == "/api/memory/search":
                qry = q.get("q", [""])[0]
                n = int(q.get("top_k", [5])[0])
                return _json(self, 200, {"query": qry, "results": vectordb.recall(qry, top_k=n)})
            if p.startswith("/api/vectors"):
                return _json(self, 200, vectordb.stats())
            return _json(self, 404, _err("NOT_FOUND", f"Path {p} not found", False, trace_id))
        except Exception as e:
            traceback.print_exc()
            return _json(self, 500, _err("INTERNAL_ERROR", str(e), True, trace_id))

    # ---------- POST ----------
    def do_POST(self):
        u = urlparse(self.path); p = u.path
        length = int(self.headers.get("Content-Length", 0) or 0)
        raw = self.rfile.read(length) if length else b"{}"
        trace_id = self.headers.get("X-Trace-Id", str(uuid.uuid4()))
        try:
            data = json.loads(raw or b"{}")
        except Exception:
            return _json(self, 400, _err("INVALID_JSON", "Malformed JSON body", False, trace_id))
        try:
            if p == "/api/founder":
                msg = data.get("message") or data.get("text")
                if not msg:
                    return _json(self, 400, _err("BAD_REQUEST", "message required", False, trace_id))
                priority = data.get("priority", "P2")
                title = data.get("title")
                pid0 = "PRJ_" + uuid.uuid4().hex[:8]
                project_create(pid0, title or msg[:60], msg, priority)
                event_emit("project.created", {"pid": pid0}, pid=pid0)
                audit(pid0, None, "api", "queued", {"title": title})
                def run():
                    try:
                        run_project(msg, title, priority, existing_pid=pid0)
                        # Proje bitince vektor hafizasina sync et
                        try:
                            vectordb.sync_from_db()
                        except Exception: traceback.print_exc()
                    except Exception:
                        traceback.print_exc()
                threading.Thread(target=run, daemon=True).start()
                return _json(self, 202, {
                    "status": "queued", "project_id": pid0, "traceId": trace_id,
                    "message": "Proje arka planda calisiyor.",
                    "poll_url": f"/api/projects/{pid0}",
                })
            if p.startswith("/api/task/") and p.endswith("/run"):
                tid = p.split("/api/task/")[1].split("/")[0]
                t = task_get(tid)
                if not t:
                    return _json(self, 404, _err("NOT_FOUND", "task not found", False, trace_id))
                def run():
                    try:
                        execute_task(t["project_id"], dict(t))
                    except Exception: traceback.print_exc()
                threading.Thread(target=run, daemon=True).start()
                return _json(self, 202, {"status": "queued", "task_id": tid, "traceId": trace_id})
            if p == "/api/memory":
                key = data.get("key"); value = data.get("value")
                if not key:
                    return _json(self, 400, _err("BAD_REQUEST", "key required", False, trace_id))
                mem_set(key, value, ttl=data.get("ttl"))
                # Vektor hafizaya da yaz
                try:
                    txt = json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else str(value)
                    vectordb.remember("global", key, txt[:20000], {"source": "api"})
                except Exception: traceback.print_exc()
                return _json(self, 200, {"ok": True, "key": key})
            return _json(self, 404, _err("NOT_FOUND", f"Path {p} not found", False, trace_id))
        except Exception as e:
            traceback.print_exc()
            return _json(self, 500, _err("INTERNAL_ERROR", str(e), True, trace_id))


def _err(code, message, retryable, trace_id, details=None, status=None):
    """Standart JSON hata formati (Express gateway ile ayni yapida)."""
    # Koddan status turet
    if status is None:
        code_to_status = {
            "NOT_FOUND": 404, "BAD_REQUEST": 400, "INVALID_JSON": 400,
            "RATE_LIMITED": 429, "PY_ENGINE_DOWN": 503, "PY_ENGINE_TIMEOUT": 504,
            "UPSTREAM_NETWORK_ERROR": 502, "PAYLOAD_TOO_LARGE": 413,
            "DUPLICATE_INFLIGHT": 409, "INTERNAL_ERROR": 500,
        }
        status = code_to_status.get(code, 500)
    body = {"error": {"code": code, "message": message,
                       "retryable": bool(retryable), "status": status,
                       "traceId": trace_id, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}}
    if details: body["error"]["details"] = details
    return body


if __name__ == "__main__":
    ensure()
    # Vektor DB'yi baslat ve sagligini kontrol et
    try:
        s = vectordb.stats()
        v = vectordb.verify_persistence()
        print(f"[api] VectorDB: {s.get('count',0)} docs, persistence={'OK' if v['ok'] else 'FAIL'}")
        # İlk acilista DB'deki memory'leri vektorlere sync et
        vectordb.sync_from_db()
    except Exception as e:
        print(f"[api] VectorDB init warning: {e}")
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"[api] MEGACORP-AI OS Python API on http://127.0.0.1:{PORT}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[api] Shutting down")
