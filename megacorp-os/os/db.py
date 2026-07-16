"""
MEGACORP-AI OS — Veritabani erisim katmani.

Desteklenen backendler (MEGACORP_DB_BACKEND env ile secilir):
  - sqlite   (varsayilan): WAL modu, optimize PRAGMA'lar, tek baglanti + RLock
  - postgres : psycopg (psycopg2-binary) — MEGACORP_PG_URL veya
               MEGACORP_PG_{HOST,PORT,USER,PASSWORD,DB}
  - redis    : MEGACORP_REDIS_URL — event_bus / model_usage / memory icin hizli
               key-value cache; iliskisel tablolar icin sqlite/postgres ile beraber
               MEGACORP_USE_REDIS=1 ile cache/rate-limit/lock katmani olarak kullanilir.

SQLite kilitlenme (SQLITE_BUSY) onlemleri:
  * WAL journal_mode          → okuyucular yazicilari, yazicilar okuyuculari bloklamaz
  * synchronous=NORMAL        → WAL'da guvenli, hizli
  * busy_timeout=30000        → 30s bekleme, sonra SQLITE_BUSY
  * cache_size=-20000         → 20MB page cache
  * wal_autocheckpoint=1000   → checkpoint yogunlugu azaltir
  * temp_store=MEMORY         → gecici tablolar RAM'de
  * mmap_size=268435456       → 256MB memory-mapped I/O
  * Tek paylasimli baglanti + threading.RLock ile uygulama seviyesi seriellestirme
  * Yazma islemlerinde transactional retry (max 3 deneme, usssel backoff)
  * begin immediate ile SQLITE_BUSY_SNAPSHOT onleme
"""
from __future__ import annotations

import json, os, time, threading, traceback, random, sqlite3
from typing import Any, Optional, Iterable
from pathlib import Path

from db_init import init_db, DB_PATH, ensure_schema

# ---------------------------------------------------------------------------
# Backend secimi
# ---------------------------------------------------------------------------
BACKEND = os.environ.get("MEGACORP_DB_BACKEND", "sqlite").lower()
USE_REDIS = os.environ.get("MEGACORP_USE_REDIS", "0") == "1"

# Redis client (lazy)
_redis_client = None
def _get_redis():
    global _redis_client
    if _redis_client is not None:
        return _redis_client
    if not USE_REDIS:
        return None
    try:
        import redis as _redis
        url = os.environ.get("MEGACORP_REDIS_URL", "redis://127.0.0.1:6379/0")
        _redis_client = _redis.Redis.from_url(url, socket_timeout=2, decode_responses=False)
        _redis_client.ping()
        print(f"[db] Redis cache/counter enabled: {url}")
        return _redis_client
    except Exception as e:
        print(f"[db] Redis not available, falling back: {e}")
        _redis_client = False
        return None

# Postgres client pool (lazy)
_pg_pool = None
_pg_lock = threading.RLock()
def _get_pg():
    global _pg_pool
    if _pg_pool is not None:
        return _pg_pool
    with _pg_lock:
        if _pg_pool is not None:
            return _pg_pool
        try:
            import psycopg_pool, psycopg.rows
            url = os.environ.get("MEGACORP_PG_URL")
            if not url:
                h = os.environ.get("MEGACORP_PG_HOST", "127.0.0.1")
                p = os.environ.get("MEGACORP_PG_PORT", "5432")
                u = os.environ.get("MEGACORP_PG_USER", "megacorp")
                pw = os.environ.get("MEGACORP_PG_PASSWORD", "megacorp")
                db = os.environ.get("MEGACORP_PG_DB", "megacorp")
                url = f"postgresql://{u}:{pw}@{h}:{p}/{db}"
            _pg_pool = psycopg_pool.ConnectionPool(
                conninfo=url,
                min_size=2,
                max_size=16,
                kwargs={"row_factory": psycopg.rows.dict_row},
                open=True,
            )
            # Baglanti dogrula
            with _pg_pool.connection() as c:
                c.execute("SELECT 1").fetchone()
            print(f"[db] Postgres backend enabled ({url.split('@')[-1]})")
            return _pg_pool
        except Exception as e:
            print(f"[db] Postgres not available, falling back to sqlite: {e}")
            _pg_pool = False
            return None

# ---------------------------------------------------------------------------
# SQLite singleton baglanti
# ---------------------------------------------------------------------------
_sqlite_conn = None
_lock = threading.RLock()  # tum backend'ler icin uygulama seviyesi lock (yedek guvenlik)

def _sqlite_connect():
    Path(os.path.dirname(DB_PATH) or ".").mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(
        DB_PATH,
        timeout=30,
        check_same_thread=False,
        isolation_level="IMMEDIATE",  # Yazmalar icin immediate lock, BUSY onleme
    )
    conn.row_factory = sqlite3.Row
    # --- SQLite WAL + concurrency optimizasyonlari ---
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA cache_size=-20000")            # ~20MB page cache
    conn.execute("PRAGMA wal_autocheckpoint=1000")
    conn.execute("PRAGMA temp_store=MEMORY")
    conn.execute("PRAGMA mmap_size=268435456")         # 256MB mmap
    conn.execute("PRAGMA journal_size_limit=67108864") # 64MB cap
    return conn

def _get_sqlite():
    global _sqlite_conn
    if _sqlite_conn is None:
        with _lock:
            if _sqlite_conn is None:
                _sqlite_conn = _sqlite_connect()
                # Schema'yı calistir
                ensure_schema(_sqlite_conn, backend="sqlite")
    return _sqlite_conn

# ---------------------------------------------------------------------------
# Ortak cursor / execute yardimcilari (retry destegi)
# ---------------------------------------------------------------------------
class _Row(dict):
    """Dict gibi gorunen, sqlite3.Row ile psycopg dict_row uyumlu wrapper."""
    def __init__(self, src):
        super().__init__()
        if src is None: return
        try:
            for k in src.keys():
                self[k] = src[k]
        except Exception:
            pass

def _retry(op, max_attempts=3):
    """SQLITE_BUSY / psycopg OperationalError icin ussel backoff ile retry."""
    last = None
    for attempt in range(1, max_attempts + 1):
        try:
            return op()
        except Exception as e:
            last = e
            msg = str(e).lower()
            busy = ("busy" in msg or "locked" in msg or
                    "database is locked" in msg or
                    "could not obtain lock" in msg or
                    "connection timeout" in msg)
            if busy and attempt < max_attempts:
                time.sleep(0.05 * (2 ** attempt) + random.random() * 0.02)
                continue
            raise
    raise last

def _execute(sql: str, params: tuple = (), commit: bool = False, fetch: str | None = None):
    """
    Arka plani sec, sorguyu calistir.
      fetch=None → son satir yok
      fetch='one' → tek row
      fetch='all' → liste row
      commit=True → yazma islemi, transaction ile sar
    """
    # Parametre yer tutucu uyumu (sqlite '?', postgres '%s')
    pg = (BACKEND == "postgres" and _get_pg())
    if pg and "?" in sql:
        # Basit donusum: ? → %s (dikkat: LIKE 'abc?' gibi case'leri etkilemesin)
        import re
        sql = re.sub(r"\?", "%s", sql)

    def op():
        if pg:
            pool = _get_pg()
            with pool.connection() as conn:
                if commit:
                    with conn.transaction():
                        cur = conn.execute(sql, params)
                        if fetch == "one":
                            r = cur.fetchone(); return _Row(r) if r else None
                        if fetch == "all":
                            return [_Row(r) for r in cur.fetchall()]
                        return cur.rowcount
                else:
                    cur = conn.execute(sql, params)
                    if fetch == "one":
                        r = cur.fetchone(); return _Row(r) if r else None
                    if fetch == "all":
                        return [_Row(r) for r in cur.fetchall()]
                    return cur.rowcount
        else:
            # SQLite — isolation_level=IMMEDIATE ile autocommit benzeri davranir,
            # ancak commit=True ile acikca commit() cagiriyoruz.
            conn = _get_sqlite()
            try:
                cur = conn.execute(sql, params)
                result = None
                if fetch == "one":
                    r = cur.fetchone(); result = _Row(r) if r else None
                elif fetch == "all":
                    result = [_Row(r) for r in cur.fetchall()]
                else:
                    result = cur.rowcount
                if commit:
                    conn.commit()
                return result
            except Exception:
                if commit:
                    try: conn.rollback()
                    except Exception: pass
                raise

    return _retry(op)

# ---------------------------------------------------------------------------
# Public: ensure() — DB hazirla
# ---------------------------------------------------------------------------
def ensure():
    init_db()
    if BACKEND == "postgres":
        _get_pg()  # schema ensure_schema ile
    else:
        _get_sqlite()
    _get_redis()

# ---------------------------------------------------------------------------
# MEMORY (KV + versiyon + TTL)
# ---------------------------------------------------------------------------
def mem_get(key: str, default: Any = None) -> Any:
    # Redis cache oncelikli
    r = _get_redis()
    if r is not None:
        try:
            v = r.get(f"mg:mem:{key}")
            if v is not None:
                return json.loads(v)
        except Exception: pass
    row = _execute("SELECT value, ttl_seconds, updated_at FROM memory_global WHERE key=?", (key,), fetch="one")
    if not row: return default
    if row.get("ttl_seconds") and time.time() - float(row["updated_at"] or 0) > float(row["ttl_seconds"]):
        return default
    v = row["value"]
    try: val = json.loads(v)
    except Exception: val = v
    if r is not None:
        try: r.setex(f"mg:mem:{key}", 300, json.dumps(val, ensure_ascii=False, default=str))  # 5d cache
        except Exception: pass
    return val

def mem_set(key: str, value: Any, ttl: int | None = None) -> None:
    v = json.dumps(value, ensure_ascii=False, default=str) if not isinstance(value, str) else value
    existing = _execute("SELECT version FROM memory_global WHERE key=?", (key,), fetch="one")
    now = time.time()
    if existing:
        _execute("UPDATE memory_global SET value=?, version=version+1, updated_at=?, ttl_seconds=? WHERE key=?",
                 (v, now, ttl, key), commit=True)
    else:
        _execute("INSERT INTO memory_global(key,value,ttl_seconds,updated_at,version) VALUES (?,?,?,?,1)",
                 (key, v, ttl, now), commit=True)
    r = _get_redis()
    if r is not None:
        try:
            payload = json.dumps(value, ensure_ascii=False, default=str) if not isinstance(value, str) else value
            if ttl: r.setex(f"mg:mem:{key}", ttl, payload)
            else: r.set(f"mg:mem:{key}", payload)
        except Exception: pass

# ---------------------------------------------------------------------------
# PROJECT memory
# ---------------------------------------------------------------------------
def project_get(pid: str) -> dict | None:
    row = _execute("SELECT * FROM memory_project WHERE project_id=?", (pid,), fetch="one")
    return dict(row) if row else None

def project_upsert(pid: str, **fields) -> None:
    fields["updated_at"] = time.time()
    existing = _execute("SELECT project_id FROM memory_project WHERE project_id=?", (pid,), fetch="one")
    if existing:
        sets = ",".join(f"{k}=?" for k in fields)
        _execute(f"UPDATE memory_project SET {sets} WHERE project_id=?", (*fields.values(), pid), commit=True)
    else:
        fields["project_id"] = pid
        cols = ",".join(fields.keys()); qs = ",".join("?"*len(fields))
        _execute(f"INSERT INTO memory_project({cols}) VALUES ({qs})", tuple(fields.values()), commit=True)

def project_state_set(pid: str, state: str) -> None:
    now = time.time()
    _execute("UPDATE projects SET current_state=?, updated_at=? WHERE project_id=?", (state, now, pid), commit=True)
    project_upsert(pid, current_state=state, updated_at=now)
    # Event emit
    event_emit("project.state_changed", {"pid": pid, "state": state}, pid=pid)

# ---------------------------------------------------------------------------
# DEPARTMENT memory
# ---------------------------------------------------------------------------
def dept_get(pid: str, dept: str) -> dict | None:
    row = _execute("SELECT context, version FROM memory_department WHERE project_id=? AND department=?",
                   (pid, dept), fetch="one")
    if not row: return None
    try: ctx = json.loads(row["context"]) if row["context"] else {}
    except Exception: ctx = row["context"]
    return {"context": ctx, "version": row["version"]}

def dept_upsert(pid: str, dept: str, context: Any) -> None:
    now = time.time()
    existing = _execute("SELECT version FROM memory_department WHERE project_id=? AND department=?",
                        (pid, dept), fetch="one")
    v = (int(existing["version"]) + 1) if existing else 1
    c = json.dumps(context, ensure_ascii=False, default=str) if not isinstance(context, str) else context
    if existing:
        _execute("UPDATE memory_department SET context=?, version=?, updated_at=? WHERE project_id=? AND department=?",
                 (c, v, now, pid, dept), commit=True)
    else:
        _execute("INSERT INTO memory_department(project_id,department,context,version,updated_at) VALUES (?,?,?,?,?)",
                 (pid, dept, c, v, now), commit=True)

# ---------------------------------------------------------------------------
# TASK memory
# ---------------------------------------------------------------------------
def task_get(tid: str) -> dict | None:
    row = _execute("SELECT * FROM memory_task WHERE task_id=?", (tid,), fetch="one")
    return dict(row) if row else None

def task_upsert(tid: str, **fields) -> None:
    fields["updated_at"] = time.time()
    existing = _execute("SELECT task_id FROM memory_task WHERE task_id=?", (tid,), fetch="one")
    for k in list(fields.keys()):
        if k in ("input", "output", "critic_result", "agents_used") and fields[k] is not None and not isinstance(fields[k], str):
            fields[k] = json.dumps(fields[k], ensure_ascii=False, default=str)
    if existing:
        sets = ",".join(f"{k}=?" for k in fields)
        _execute(f"UPDATE memory_task SET {sets} WHERE task_id=?", (*fields.values(), tid), commit=True)
    else:
        fields["task_id"] = tid
        cols = ",".join(fields.keys()); qs = ",".join("?"*len(fields))
        _execute(f"INSERT INTO memory_task({cols}) VALUES ({qs})", tuple(fields.values()), commit=True)

# ---------------------------------------------------------------------------
# PROJECTS / TASKS
# ---------------------------------------------------------------------------
def project_create(pid: str, title: str, founder_msg: str, priority: str = "P2") -> None:
    now = time.time()
    _execute("INSERT OR REPLACE INTO projects(project_id,title,founder_message,current_state,priority,created_at,updated_at) VALUES (?,?,?,?,?,?,?)",
             (pid, title, founder_msg, "IDEATION", priority, now, now), commit=True)
    _execute("INSERT OR REPLACE INTO memory_project(project_id,title,summary,current_state,created_at,updated_at) VALUES (?,?,?,?,?,?)",
             (pid, title, founder_msg, "IDEATION", now, now), commit=True)

def project_list(limit: int = 50) -> list[dict]:
    return _execute("SELECT project_id,title,current_state,priority,created_at FROM projects ORDER BY created_at DESC LIMIT ?",
                    (limit,), fetch="all") or []

def project_detail(pid: str) -> dict | None:
    return _execute("SELECT * FROM projects WHERE project_id=?", (pid,), fetch="one")

def task_create(tid: str, pid: str, ttype: str, title: str,
                deps: list | None = None, dept: str | None = None, model: str | None = None) -> None:
    now = time.time()
    _execute("INSERT OR REPLACE INTO tasks(task_id,project_id,task_type,title,depends_on,assigned_department,assigned_model,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
             (tid, pid, ttype, title, json.dumps(deps or []), dept, model, "pending", now, now), commit=True)
    task_upsert(tid, project_id=pid, task_type=ttype, input=title, status="pending")

def tasks_for_project(pid: str) -> list[dict]:
    return _execute("SELECT * FROM tasks WHERE project_id=? ORDER BY created_at", (pid,), fetch="all") or []

def tasks_ready(pid: str) -> tuple[list[dict], list[dict]]:
    ready, blocked, to_skip = [], [], []
    pending = _execute("SELECT * FROM tasks WHERE project_id=? AND status='pending'", (pid,), fetch="all") or []
    done_rows = _execute("SELECT task_id,status FROM tasks WHERE project_id=? AND status IN ('done','failed','skipped')", (pid,), fetch="all") or []
    done = {r["task_id"] for r in done_rows}
    status_map = {r["task_id"]: r["status"] for r in done_rows}

    for r in pending:
        try: deps = json.loads(r.get("depends_on") or "[]")
        except Exception: deps = []
        dep_map = {}
        if deps:
            placeholders = ",".join("?" * len(deps))
            drows = _execute(f"SELECT task_id,status FROM tasks WHERE project_id=? AND task_id IN ({placeholders})",
                             (pid, *deps), fetch="all") or []
            for dr in drows:
                dep_map[dr["task_id"]] = dr["status"]
        failed_dep = [d for d in deps if dep_map.get(d) in ("failed", "skipped")]
        if failed_dep:
            to_skip.append(r["task_id"]); blocked.append(r); continue
        if all(d in done for d in deps):
            ready.append(r)
    now = time.time()
    for t in to_skip:
        _execute("UPDATE tasks SET status='skipped', updated_at=? WHERE task_id=?", (now, t), commit=True)
        task_upsert(t, status="skipped")
    return ready, blocked

def task_mark(tid: str, status: str, result: Any = None, model: str | None = None, score: float | None = None) -> None:
    updates: dict[str, Any] = {"status": status, "updated_at": time.time()}
    if result is not None:
        updates["result"] = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, default=str)
    if model: updates["assigned_model"] = model
    sets = ",".join(f"{k}=?" for k in updates)
    _execute(f"UPDATE tasks SET {sets} WHERE task_id=?", (*updates.values(), tid), commit=True)
    tfields: dict[str, Any] = {"status": status}
    if result is not None: tfields["output"] = result
    if score is not None: tfields["score"] = score
    task_upsert(tid, **tfields)

# ---------------------------------------------------------------------------
# EVENT BUS
# ---------------------------------------------------------------------------
def event_emit(etype: str, payload: Any, pid: str | None = None, tid: str | None = None) -> int:
    now = time.time()
    pjson = json.dumps(payload, ensure_ascii=False, default=str)
    # SQLite: lastrowid; Postgres: RETURNING id
    pg = (BACKEND == "postgres" and _get_pg())
    if pg:
        row = _execute(
            "INSERT INTO event_bus(event_type,project_id,task_id,payload,status,created_at) VALUES (%s,%s,%s,%s,'pending',%s) RETURNING id",
            (etype, pid, tid, pjson, now), commit=True, fetch="one")
        eid = row["id"] if row else 0
    else:
        conn = _get_sqlite()
        cur = conn.execute(
            "INSERT INTO event_bus(event_type,project_id,task_id,payload,status,created_at) VALUES (?,?,?,?,'pending',?)",
            (etype, pid, tid, pjson, now))
        conn.commit()
        eid = cur.lastrowid
    # Redis pub/sub bildirimi
    r = _get_redis()
    if r is not None:
        try:
            r.publish(f"mg:event:{etype}", json.dumps({"id": eid, "type": etype, "pid": pid}, default=str))
            r.lpush("mg:event:stream", json.dumps({"id": eid, "type": etype, "pid": pid, "payload": payload, "ts": now}, default=str))
            r.ltrim("mg:event:stream", 0, 999)
        except Exception: pass
    return eid

def events_poll(etype: str | None = None, limit: int = 20) -> list[dict]:
    if etype:
        return _execute("SELECT * FROM event_bus WHERE event_type=? AND status='pending' ORDER BY id LIMIT ?",
                        (etype, limit), fetch="all") or []
    return _execute("SELECT * FROM event_bus WHERE status='pending' ORDER BY id LIMIT ?",
                    (limit,), fetch="all") or []

def event_mark_done(eid: int) -> None:
    _execute("UPDATE event_bus SET status='done', processed_at=? WHERE id=?", (time.time(), eid), commit=True)

# ---------------------------------------------------------------------------
# AUDIT / MODEL USAGE
# ---------------------------------------------------------------------------
def audit(project_id: str | None, task_id: str | None, workflow: str, event: str, detail: Any = None) -> None:
    _execute("INSERT INTO audit_log(project_id,task_id,workflow,event,detail,created_at) VALUES (?,?,?,?,?,?)",
             (project_id, task_id, workflow, event,
              json.dumps(detail, ensure_ascii=False, default=str) if detail and not isinstance(detail, str) else detail,
              time.time()), commit=True)

def model_log(account_id: str, model: str, tokens_in: int, tokens_out: int, cost_usd: float) -> None:
    _execute("INSERT INTO model_usage(account_id,model,tokens_in,tokens_out,cost_usd,day) VALUES (?,?,?,?,?,date('now'))",
             (account_id, model, tokens_in, tokens_out, cost_usd), commit=True)
    # Redis counter'i de arttir (rate-limit icin hizli okuma)
    r = _get_redis()
    if r is not None:
        try:
            day = time.strftime("%Y-%m-%d")
            key = f"mg:model:{account_id}:{day}"
            pipe = r.pipeline()
            pipe.hincrbyfloat(key, "cost", float(cost_usd))
            pipe.hincrby(key, "tokens_in", int(tokens_in))
            pipe.hincrby(key, "tokens_out", int(tokens_out))
            pipe.expire(key, 86400 * 2)
            pipe.execute()
        except Exception: pass

def model_usage_today(account_id: str) -> dict:
    # Redis cache kontrol
    r = _get_redis()
    if r is not None:
        try:
            day = time.strftime("%Y-%m-%d"); key = f"mg:model:{account_id}:{day}"
            cached = r.hgetall(key)
            if cached:
                return {
                    "cost": float(cached.get(b"cost", b"0")),
                    "tokens": int(cached.get(b"tokens_in", b"0")) + int(cached.get(b"tokens_out", b"0")),
                }
        except Exception: pass
    pg = (BACKEND == "postgres" and _get_pg())
    day_expr = "CURRENT_DATE" if pg else "date('now')"
    row = _execute(
        f"SELECT COALESCE(SUM(cost_usd),0) AS cost, COALESCE(SUM(tokens_in+tokens_out),0) AS tokens FROM model_usage WHERE account_id=? AND day={day_expr}",
        (account_id,), fetch="one")
    return dict(row) if row else {"cost": 0, "tokens": 0}

# ---------------------------------------------------------------------------
# Saglik / stats
# ---------------------------------------------------------------------------
def health() -> dict:
    info: dict[str, Any] = {"backend": BACKEND, "redis": False}
    try:
        _execute("SELECT 1", fetch="one")
        info["db_ok"] = True
    except Exception as e:
        info["db_ok"] = False; info["db_error"] = str(e)
    r = _get_redis()
    if r is not None:
        try:
            r.ping(); info["redis"] = True
        except Exception: pass
    try:
        if BACKEND == "sqlite":
            row = _get_sqlite().execute("PRAGMA journal_mode").fetchone()
            info["journal_mode"] = row[0] if row else None
    except Exception: pass
    return info

