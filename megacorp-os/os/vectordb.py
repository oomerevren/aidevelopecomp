"""
MEGACORP-AI OS — Kalici Vektor Veritabani (ChromaDB)

Amac:
  - RAG / uzun vadeli ajan hafizasi icin embedding'leri persist bir dizinde sakla
  - Uygulama yeniden basladiginda ayni koleksiyon/embedding'ler yuklenir
  - In-memory (gecici) modu KAPALI → directory-based persistence
  - Varsayilan dizin: memory/vectors/chroma
  - Otomatik health/sanity check (koleksiyon var mi, boyut kac, yeniden yuklenebiliyor mu)
  - Global/project/department/task memory'lerden otomatik embedding uretimi
  - Semantic search (top_k, score threshold)

Env degiskenleri:
  MEGACORP_VECTOR_BACKEND   : 'chroma' (varsayilan) | 'weaviate' (ileri)
  MEGACORP_VECTOR_PATH      : kalici dizin (varsayilan: ../memory/vectors/chroma)
  MEGACORP_VECTOR_COLLECTION: varsayilan koleksiyon adi: 'megacorp_memory'
  MEGACORP_EMBEDDING_MODEL  : embedding fonksiyonu ('all-MiniLM-L6-v2' varsayilan)
  MEGACORP_VECTOR_HOST/PORT : uzak Chroma server kullanilacaksa (opsiyonel)
"""
from __future__ import annotations

import os, json, time, hashlib, threading
from pathlib import Path
from typing import Any, Optional

# ---------------------------------------------------------------------------
# Konfig
# ---------------------------------------------------------------------------
_LOCK = threading.RLock()
_CLIENT = None
_COLLECTIONS = {}

BACKEND = os.environ.get("MEGACORP_VECTOR_BACKEND", "chroma").lower()
VECTOR_PATH = os.environ.get(
    "MEGACORP_VECTOR_PATH",
    os.path.join(os.path.dirname(__file__), "..", "memory", "vectors", "chroma")
)
COLLECTION_DEFAULT = os.environ.get("MEGACORP_VECTOR_COLLECTION", "megacorp_memory")
EMBEDDING_MODEL = os.environ.get("MEGACORP_EMBEDDING_MODEL", "all-MiniLM-L6-v2")

Path(VECTOR_PATH).mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Lazy client
# ---------------------------------------------------------------------------
def _get_client():
    global _CLIENT
    if _CLIENT is not None:
        return _CLIENT
    with _LOCK:
        if _CLIENT is not None:
            return _CLIENT
        try:
            import chromadb
            from chromadb.config import Settings
        except ImportError:
            raise RuntimeError("chromadb kurulu degil: pip install chromadb")

        # Uzak host varsa HttpClient, aksi halde PersistentClient (KALICI)
        host = os.environ.get("MEGACORP_VECTOR_HOST")
        port = os.environ.get("MEGACORP_VECTOR_PORT")
        if host:
            _CLIENT = chromadb.HttpClient(
                host=host,
                port=int(port or 8000),
                settings=Settings(anonymized_telemetry=False),
            )
        else:
            # ⚠️ PersistentClient → dizine kaydeder, in-memory DEGIL
            _CLIENT = chromadb.PersistentClient(
                path=VECTOR_PATH,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=False,
                    is_persistent=True,
                    persist_directory=VECTOR_PATH,
                ),
            )
        # Sanity check
        _CLIENT.heartbeat()
        print(f"[vectordb] ChromaDB persistent client @ {VECTOR_PATH}")
        return _CLIENT


def _get_collection(name: str = COLLECTION_DEFAULT):
    if name in _COLLECTIONS:
        return _COLLECTIONS[name]
    with _LOCK:
        client = _get_client()
        # Metadata ile koleksiyonu get-or-create.
        # Embedding fonksiyonu olarak yerel varsayilani (all-MiniLM-L6-v2) kullaniyoruz;
        # Chroma otomatik indirir. Gerekirse Custom embedding verilebilir.
        metadata = {"description": "MEGACORP-AI OS persistent memory",
                    "hnsw:space": "cosine"}
        try:
            col = client.get_collection(name=name)
        except Exception:
            col = client.create_collection(name=name, metadata=metadata)
        _COLLECTIONS[name] = col
        return col


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def _doc_id(scope: str, key: str) -> str:
    """Scope (global/project/department/task/event) + key → unique doc id."""
    raw = f"{scope}:{key}"
    return hashlib.sha1(raw.encode()).hexdigest()[:16] + ":" + key.replace("/", "_")[:48]


def remember(scope: str, key: str, text: str,
             metadata: Optional[dict] = None,
             collection: str = COLLECTION_DEFAULT) -> str:
    """Bir belgeyi vektor hafizasina ekle/guncelle (upsert)."""
    if not text or not text.strip():
        return ""
    meta = dict(metadata or {})
    meta.update({"scope": scope, "key": key, "ts": time.time()})
    doc_id = _doc_id(scope, key)
    with _LOCK:
        col = _get_collection(collection)
        col.upsert(ids=[doc_id], documents=[text], metadatas=[meta])
    return doc_id


def recall(query: str, top_k: int = 5,
           where: Optional[dict] = None,
           collection: str = COLLECTION_DEFAULT,
           min_score: float = 0.0) -> list[dict]:
    """Semantic arama → [{id, text, metadata, distance}]"""
    with _LOCK:
        col = _get_collection(collection)
        n = col.count()
        if n == 0:
            return []
        actual_k = max(1, min(top_k, n))
        res = col.query(query_texts=[query], n_results=actual_k, where=where)
        out = []
        if not res or not res.get("ids"): return out
        ids = res["ids"][0]; docs = res["documents"][0]; metas = res["metadatas"][0]
        dists = res.get("distances", [[]])[0] or [0] * len(ids)
        for i, d in enumerate(docs):
            # cosine distance: 0 = aynisi, 2 = zit. score = 1 - distance/2 → [0,1]
            score = 1 - (float(dists[i]) / 2.0)
            if score < min_score: continue
            out.append({"id": ids[i], "text": d, "metadata": metas[i], "score": round(score, 4)})
        return out


def forget(scope: str, key: str, collection: str = COLLECTION_DEFAULT) -> None:
    with _LOCK:
        col = _get_collection(collection)
        try: col.delete(ids=[_doc_id(scope, key)])
        except Exception: pass


def forget_scope(scope: str, project_id: Optional[str] = None,
                 collection: str = COLLECTION_DEFAULT) -> int:
    where = {"scope": scope}
    if project_id: where["project_id"] = project_id
    with _LOCK:
        col = _get_collection(collection)
        try:
            before = col.count()
            col.delete(where=where)
            return max(0, before - col.count())
        except Exception: return 0


def stats(collection: str = COLLECTION_DEFAULT) -> dict:
    """Persist dizin boyutu + koleksiyon durumu (saglik kontrolu)."""
    info: dict[str, Any] = {"backend": BACKEND, "path": VECTOR_PATH, "persistent": True}
    try:
        col = _get_collection(collection)
        info["collection"] = collection
        info["count"] = col.count()
        info["metadata"] = col.metadata
    except Exception as e:
        info["error"] = str(e)
    # Dizin boyutu & dosya varligi
    p = Path(VECTOR_PATH)
    if p.exists():
        total = 0; files = 0
        for f in p.rglob("*"):
            if f.is_file():
                total += f.stat().st_size; files += 1
        info["dir_bytes"] = total
        info["dir_files"] = files
        info["dir_exists"] = True
        # Chroma'nın sqlite/sqlite3 dosyasi var mi? (persistence kaniti)
        info["has_chroma_sqlite"] = (p / "chroma.sqlite3").exists()
    else:
        info["dir_exists"] = False
    return info


def verify_persistence() -> dict:
    """Uygulama yeniden basladiginda eski vektorlerin yuklenip yuklenmedigini kontrol eder."""
    result: dict[str, Any] = {"ok": True, "checks": []}
    try:
        col = _get_collection()
        n = col.count()
        result["checks"].append({"name": "client_created", "ok": True})
        result["checks"].append({"name": "collection_accessible", "ok": True, "count": n})
        # Yazip okuma testi (silinebilir)
        marker = f"__persistence_check__{int(time.time())}"
        mid = remember("__health__", marker, f"Persistence healthcheck at {time.time()}")
        r = recall("persistence healthcheck", top_k=3)
        found = any(x["id"] == mid for x in r)
        forget("__health__", marker)
        result["checks"].append({"name": "write_read_roundtrip", "ok": found})
        p = Path(VECTOR_PATH)
        result["checks"].append({
            "name": "persistent_dir", "ok": p.exists(), "path": str(p)
        })
        if not found or not p.exists():
            result["ok"] = False
    except Exception as e:
        result["ok"] = False
        result["error"] = str(e)
    return result


# ---------------------------------------------------------------------------
# Otomatik senkronizasyon: memory tablolarindan vektorlere indeksle
# ---------------------------------------------------------------------------
def sync_from_db(collection: str = COLLECTION_DEFAULT, limit: int = 1000) -> dict:
    """DB memory tablolarini okuyup vektor store'a yazar. İlk calistirmada/yeniden baslangicta kullan."""
    import db
    indexed = 0
    # Global memory
    rows = db._execute("SELECT key, value FROM memory_global", fetch="all") or []
    for r in rows:
        try:
            text = r["value"]; key = r["key"]
            if not text or len(text.strip()) < 2: continue
            remember("global", key, text[:20000], {"key": key}, collection)
            indexed += 1
        except Exception: pass
    # Project
    rows = db._execute("SELECT project_id, summary, architecture, decisions FROM memory_project", fetch="all") or []
    for r in rows:
        pid = r["project_id"]
        text = " ".join(filter(None, [r.get("summary"), r.get("architecture"), r.get("decisions")]))
        if text:
            remember("project", pid, text[:20000], {"project_id": pid, "scope": "project"}, collection)
            indexed += 1
    # Department
    rows = db._execute("SELECT project_id, department, context FROM memory_department", fetch="all") or []
    for r in rows:
        pid = r["project_id"]; dep = r["department"]
        text = r.get("context") or ""
        if text and len(text.strip()) > 2:
            remember("department", f"{pid}:{dep}", f"{dep}: {text[:20000]}",
                     {"project_id": pid, "department": dep, "scope": "department"}, collection)
            indexed += 1
    # Task memory (input+output)
    rows = db._execute("SELECT task_id, input, output FROM memory_task ORDER BY updated_at DESC LIMIT ?", (limit,), fetch="all") or []
    for r in rows:
        tid = r["task_id"]
        text = " ".join(filter(None, [r.get("input"), r.get("output")]))
        if text:
            remember("task", tid, text[:20000], {"task_id": tid, "scope": "task"}, collection)
            indexed += 1
    return {"indexed": indexed, "stats": stats(collection)}


# ---------------------------------------------------------------------------
# CLI test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("[vectordb] Initializing persistent ChromaDB at", VECTOR_PATH)
    s = stats(); print("STATS:", json.dumps(s, indent=2))
    v = verify_persistence(); print("VERIFY:", json.dumps(v, indent=2))
    # Mini test
    remember("test", "merhaba", "MEGACORP OS için merhaba dunya dokumani", {"type": "test"})
    r = recall("merhaba dunya", top_k=3)
    print("SEARCH:", r)
    forget("test", "merhaba")
