"""
MEGACORP-AI OS — Veritabani semasi (SQLite + Postgres).
MEGACORP_DB_BACKEND=postgres ise Postgres DDL'i calistirilir.
Varsayilan: SQLite, WAL modu + concurrency PRAGMA'lari db.py tarafindan uygulanir.
"""
from __future__ import annotations

import sqlite3, os, json, time, re
from pathlib import Path

DB_PATH = os.environ.get(
    "MEGACORP_DB",
    os.path.join(os.path.dirname(__file__), '..', 'memory', 'megacorp.db')
)

# ---------------------------------------------------------------------------
# DDL (SQLite; Postgres icin ufak donusumler)
# ---------------------------------------------------------------------------
SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS memory_global (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  key TEXT UNIQUE NOT NULL,
  value TEXT NOT NULL,
  version INTEGER DEFAULT 1,
  ttl_seconds INTEGER DEFAULT NULL,
  updated_at REAL DEFAULT (strftime('%s','now'))
);

CREATE TABLE IF NOT EXISTS memory_project (
  project_id TEXT PRIMARY KEY,
  title TEXT,
  summary TEXT,
  architecture TEXT,
  decisions TEXT DEFAULT '[]',
  current_state TEXT DEFAULT 'IDEATION',
  created_at REAL DEFAULT (strftime('%s','now')),
  updated_at REAL DEFAULT (strftime('%s','now'))
);

CREATE TABLE IF NOT EXISTS memory_department (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id TEXT NOT NULL,
  department TEXT NOT NULL,
  context TEXT,
  version INTEGER DEFAULT 1,
  updated_at REAL DEFAULT (strftime('%s','now')),
  UNIQUE(project_id, department)
);

CREATE TABLE IF NOT EXISTS memory_task (
  task_id TEXT PRIMARY KEY,
  project_id TEXT,
  task_type TEXT,
  input TEXT,
  output TEXT,
  critic_result TEXT,
  score REAL,
  model_used TEXT,
  agents_used TEXT DEFAULT '[]',
  retries INTEGER DEFAULT 0,
  status TEXT DEFAULT 'pending',
  created_at REAL DEFAULT (strftime('%s','now')),
  updated_at REAL DEFAULT (strftime('%s','now'))
);

CREATE TABLE IF NOT EXISTS projects (
  project_id TEXT PRIMARY KEY,
  title TEXT,
  founder_message TEXT,
  current_state TEXT DEFAULT 'IDEATION',
  priority TEXT DEFAULT 'P2',
  created_at REAL DEFAULT (strftime('%s','now')),
  updated_at REAL DEFAULT (strftime('%s','now'))
);

CREATE TABLE IF NOT EXISTS tasks (
  task_id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL,
  task_type TEXT,
  title TEXT,
  depends_on TEXT DEFAULT '[]',
  assigned_department TEXT,
  assigned_model TEXT,
  status TEXT DEFAULT 'pending',
  result TEXT,
  created_at REAL DEFAULT (strftime('%s','now')),
  updated_at REAL DEFAULT (strftime('%s','now'))
);

CREATE TABLE IF NOT EXISTS event_bus (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  event_type TEXT NOT NULL,
  project_id TEXT,
  task_id TEXT,
  payload TEXT,
  status TEXT DEFAULT 'pending',
  created_at REAL DEFAULT (strftime('%s','now')),
  processed_at REAL
);

CREATE TABLE IF NOT EXISTS model_usage (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id TEXT NOT NULL,
  model TEXT NOT NULL,
  tokens_in INTEGER DEFAULT 0,
  tokens_out INTEGER DEFAULT 0,
  cost_usd REAL DEFAULT 0.0,
  day TEXT NOT NULL,
  created_at REAL DEFAULT (strftime('%s','now'))
);

CREATE TABLE IF NOT EXISTS audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id TEXT,
  task_id TEXT,
  workflow TEXT,
  event TEXT,
  detail TEXT,
  created_at REAL DEFAULT (strftime('%s','now'))
);

CREATE INDEX IF NOT EXISTS idx_event_type ON event_bus(event_type, status);
CREATE INDEX IF NOT EXISTS idx_tasks_project ON tasks(project_id, status);
CREATE INDEX IF NOT EXISTS idx_mem_dept ON memory_department(project_id, department);
CREATE INDEX IF NOT EXISTS idx_model_day ON model_usage(account_id, model, day);
"""

def _to_postgres_ddl(sqlite_ddl: str) -> str:
    """SQLite DDL'ini Postgres DDL'ine kabaca donustur."""
    out = sqlite_ddl
    out = re.sub(r"\bINTEGER PRIMARY KEY AUTOINCREMENT\b", "SERIAL PRIMARY KEY", out)
    out = re.sub(r"\bTEXT\b", "TEXT", out)
    out = re.sub(r"\bREAL\b", "DOUBLE PRECISION", out)
    out = out.replace("DEFAULT (strftime('%s','now'))", "DEFAULT EXTRACT(EPOCH FROM NOW())")
    out = out.replace("date('now')", "CURRENT_DATE")
    out = out.replace("INSERT OR IGNORE", "INSERT")            # conflict handle asagida
    out = out.replace("INSERT OR REPLACE", "INSERT")
    return out

def _seed_defaults(cursor_exec, placeholder="?") -> None:
    now = time.time()
    defaults = {
        "company.name": "MEGACORP AI",
        "company.stack": json.dumps({"language":"typescript","backend":"node","frontend":"react+tailwind+shadcn","database":"postgres+redis","cloud":"aws","mobile":"react_native"}),
        "company.departments": json.dumps(["engineering","design","product","qa","devops","security","gtm","sales","customer_success","legal","finance"]),
        "workflow.routing": json.dumps({
            "backend":"engineering","frontend":"engineering","mobile":"engineering",
            "database":"engineering","api":"engineering","architecture":"engineering",
            "ui":"design","ux":"design","brand":"design",
            "security":"security","threat_model":"security","pentest":"security",
            "deployment":"devops","infra":"devops","ci":"devops",
            "pricing":"finance","budget":"finance",
            "legal":"legal","contracts":"legal",
            "marketing":"gtm","content":"gtm","sales":"sales",
            "support":"customer_success","docs":"customer_success",
            "test":"qa","qa":"qa"
        }),
        "model.routing": json.dumps({
            "simple_code":    {"model":"codestral",     "accounts":["openrouter_acct4"]},
            "general_dev":    {"model":"devstral",      "accounts":["openrouter_acct3","openrouter_acct4"]},
            "architecture":   {"model":"mistral-large", "accounts":["openrouter_acct1","openrouter_acct2"]},
            "stubborn_bug":   {"model":"mistral-large", "accounts":["openrouter_acct1"]},
            "bulk_refactor":  {"model":"devstral",      "accounts":["openrouter_acct3"]},
            "docs":           {"model":"codestral",     "accounts":["openrouter_acct4"]},
            "planner":        {"model":"mistral-large", "accounts":["openrouter_acct1"]},
            "critic":         {"model":"mistral-large", "accounts":["openrouter_acct2"]},
            "consensus":      {"model":"mistral-large", "accounts":["openrouter_acct2"]},
            "classification": {"model":"codestral",     "accounts":["openrouter_acct4"]}
        }),
        "model.daily_limits": json.dumps({
            "openrouter_acct1": 5.00,
            "openrouter_acct2": 5.00,
            "openrouter_acct3": 3.00,
            "openrouter_acct4": 2.00
        }),
        "openrouter.models": json.dumps({
            "mistral-large": "mistralai/mistral-large-2411",
            "codestral":     "mistralai/codestral-2501",
            "devstral":      "mistralai/devstral-small"
        })
    }
    for k, v in defaults.items():
        ph = placeholder
        # Postgres icin conflict handle
        if ph == "%s":
            cursor_exec(
                f"INSERT INTO memory_global(key,value,updated_at,version) VALUES ({ph},{ph},{ph},1) ON CONFLICT (key) DO NOTHING",
                (k, v, now))
        else:
            cursor_exec("INSERT OR IGNORE INTO memory_global(key,value,updated_at) VALUES (?,?,?)", (k, v, now))

def ensure_schema(conn, backend: str = "sqlite") -> None:
    """Mevcut baglanti uzerinde DDL + seed calistir."""
    if backend == "postgres":
        ddl = _to_postgres_ddl(SQLITE_SCHEMA)
        with conn.cursor() as cur:
            cur.execute(ddl)
            _seed_defaults(cur.execute, placeholder="%s")
        conn.commit()
    else:
        conn.executescript(SQLITE_SCHEMA)
        _seed_defaults(conn.execute, placeholder="?")
        conn.commit()

def _sqlite_init() -> None:
    Path(os.path.dirname(DB_PATH) or ".").mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA foreign_keys=ON")
    ensure_schema(conn, backend="sqlite")
    # WAL checkpoint
    try: conn.execute("PRAGMA wal_checkpoint(FULL)")
    except Exception: pass
    conn.close()

def _postgres_init() -> None:
    try:
        import psycopg_pool, psycopg
    except ImportError:
        print("[db_init] psycopg/psycopg_pool yok, lutfen: pip install psycopg[binary] psycopg-pool")
        raise
    url = os.environ.get("MEGACORP_PG_URL")
    if not url:
        h = os.environ.get("MEGACORP_PG_HOST","127.0.0.1")
        p = os.environ.get("MEGACORP_PG_PORT","5432")
        u = os.environ.get("MEGACORP_PG_USER","megacorp")
        pw = os.environ.get("MEGACORP_PG_PASSWORD","megacorp")
        db = os.environ.get("MEGACORP_PG_DB","megacorp")
        url = f"postgresql://{u}:{pw}@{h}:{p}/{db}"
    with psycopg.connect(url, autocommit=True) as conn:
        ensure_schema(conn, backend="postgres")

def init_db(backend: str | None = None) -> None:
    backend = backend or os.environ.get("MEGACORP_DB_BACKEND","sqlite").lower()
    if backend == "postgres":
        _postgres_init()
        print(f"[db] Postgres schema ready")
    else:
        _sqlite_init()
        print(f"[db] SQLite initialized at {DB_PATH}")

if __name__ == "__main__":
    init_db()
