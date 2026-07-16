# MEGACORP-AI OS v3.1 — Mimari Güncelleme Notları

Bu güncelleme ile 3 kritik backend katmanı eklendi: **SQLite Concurrency**, **Express 5 Global Error Handler**, **Persistent Vector DB**.

---

## 1. SQLite Kilitlenme (SQLITE_BUSY) Önlemi + Çoklu Backend Desteği

### `os/db.py` ve `os/db_init.py`

**WAL Modu Optimizasyonu (aktif)**:
```sql
PRAGMA journal_mode=WAL;            -- okuyucu/yazıcı birbirini bloklamaz
PRAGMA synchronous=NORMAL;          -- WAL'da güvenli + hızlı
PRAGMA busy_timeout=30000;          -- 30s bekleme
PRAGMA foreign_keys=ON;
PRAGMA cache_size=-20000;           -- 20MB page cache
PRAGMA wal_autocheckpoint=1000;     -- checkpoint yoğunluğunu azaltır
PRAGMA temp_store=MEMORY;           -- geçici tablolar RAM'de
PRAGMA mmap_size=268435456;         -- 256MB memory-mapped I/O
PRAGMA journal_size_limit=67108864; -- 64MB cap
```

**Uygulama seviyesi önlemler**:
- Tek paylaşımlı `sqlite3.Connection` nesnesi + `threading.RLock`
- `isolation_level=IMMEDIATE` → yazma işlemlerinde başlangıçta lock alır, `SQLITE_BUSY_SNAPSHOT` hatalarını önler
- Tüm `commit` gerektiren işlemler üssel backoff ile **3 defa retry** edilir
- `busy_timeout=30000` sayesinde SQLite kendi seviyesinde 30s bekler

**PostgreSQL / Redis Desteği (env ile switch)**:

| Env | Değer | Açıklama |
|-----|-------|----------|
| `MEGACORP_DB_BACKEND` | `sqlite` (varsayılan) / `postgres` | İlişkisel DB backend'i |
| `MEGACORP_PG_URL` | `postgresql://user:pass@host:port/db` | Postgres bağlantı URL'i |
| `MEGACORP_USE_REDIS` | `0` / `1` | Redis cache + rate-limit + pub/sub |
| `MEGACORP_REDIS_URL` | `redis://127.0.0.1:6379/0` | Redis bağlantı URL'i |

Docker ile ayağa kaldırmak için:
```bash
docker run -d --name mg-postgres -p 5432:5432 \
  -e POSTGRES_USER=megacorp -e POSTGRES_PASSWORD=megacorp -e POSTGRES_DB=megacorp \
  postgres:16-alpine

docker run -d --name mg-redis -p 6379:6379 redis:7-alpine

MEGACORP_DB_BACKEND=postgres MEGACORP_USE_REDIS=1 bash scripts/start_os.sh
```

Bağımlılıklar:
```bash
pip install psycopg[binary] psycopg-pool redis    # Postgres+Redis için
```

DDL otomatik dönüştürülür (`INTEGER PRIMARY KEY AUTOINCREMENT` → `SERIAL PRIMARY KEY`, `strftime('%s','now')` → `EXTRACT(EPOCH FROM NOW())`).

---

## 2. Express 5.2.1 Global Asenkron Hata Yönetimi

### `server/index.js` — Port 5680

**Neden**: Python http.server doğrudan servis edilebilir olsa da, production'da Express 5 ön katman olarak:
- Timeout / network / LLM fetch hatalarını standart JSON'a çevirir
- Rate-limit uygular
- `X-Trace-Id` üretir (tüm n8n/LangGraph zincirinde takip)
- Idempotency key ile duplicate request önler
- CORS ve güvenlik başlıkları ekler
- Global `unhandledRejection` / `uncaughtException` yakalayıcılar ile **sunucu çökmez**

**Kurulum**:
```bash
cd server && npm install     # express@5.2.1 otomatik kurulur
```

**Hata formatı** (tüm senaryolar için aynı):
```json
{
  "error": {
    "code": "UPSTREAM_NETWORK_ERROR",
    "message": "Network error talking to upstream service",
    "retryable": true,
    "status": 502,
    "traceId": "uuid",
    "ts": "ISO-8601",
    "details": { ... }
  }
}
```

**Hata kodları ve ajan davranışı**:

| HTTP | Kod | `retryable` | Ajan aksiyonu |
|------|-----|-------------|---------------|
| 400 | `INVALID_JSON` / `BAD_REQUEST` | false | Tekrar deneme, input düzelt |
| 404 | `NOT_FOUND` | false | Rotayı kontrol et |
| 408/504 | `PY_ENGINE_TIMEOUT` | true | Backoff ile tekrar dene |
| 409 | `DUPLICATE_INFLIGHT` | false | Idempotency key değiştir |
| 413 | `PAYLOAD_TOO_LARGE` | false | Boyutu küçült |
| 429 | `RATE_LIMITED` | true | `Retry-After` ile bekle |
| 502 | `UPSTREAM_NETWORK_ERROR` / `PY_ENGINE_ERROR` | true | Başka model/failover |
| 503 | `PY_ENGINE_DOWN` | true | Kuyruğa al, bekle |
| 500 | `INTERNAL_ERROR` | true | Üst seviyeye escalate et |

Endpoint'ler:
- `GET /api/health/gateway` — Gateway sağlık
- `POST /api/founder` — Python engine'e proxy
- `GET/POST /api/...` — tüm Python API endpoint'leri aynı yanıtı verir

---

## 3. Kalıcı Vektör Veritabanı (ChromaDB Persistence)

### `os/vectordb.py`

**Sorun çözüldü**: ChromaDB'nin varsayılan `EphemeralClient` (in-memory) modu yerine **`PersistentClient`** kullanılıyor.

- **Kalıcı dizin**: `memory/vectors/chroma/` (ChromaDB'nin kendi `chroma.sqlite3` dosyası)
- **Embedding modeli**: `all-MiniLM-L6-v2` (Chroma otomatik indirir, ~80MB)
- **Benzerlik metriği**: cosine distance (0 = aynı, 2 = zıt; score = 1 - d/2)
- **Uygulama yeniden başladığında** tüm embedding'ler otomatik yüklenir
- `verify_persistence()` fonksiyonu her açılışta write→read→silme roundtrip testi yapar
- `sync_from_db()` fonksiyonu `memory_global`, `memory_project`, `memory_department`, `memory_task` tablolarını otomatik olarak vektörleştirir
- **RAG entegrasyonu**: `llm.chat(..., use_memory=True)` çağrılarında kullanıcının sorusuna göre ilgili hafıza otomatik olarak system prompt'a enjekte edilir
- **Yeni API endpoint**: `GET /api/memory/search?q=...&top_k=5` — semantik arama

**API**:
```python
import vectordb
vectordb.remember("project", pid, "Proje ozeti metni", metadata={"project_id": pid})
results = vectordb.recall("React component", top_k=5, where={"scope": "project"})
vectordb.forget("project", pid)
stats = vectordb.stats()       # dosya sayısı, boyut, koleksiyon boyutu
check = vectordb.verify_persistence()  # restart sonrası doğrulama
```

**Sağlık kontrolü**:
```bash
curl http://127.0.0.1:5679/api/health/vectors
```
Yanıt örneği:
```json
{
  "ok": true,
  "stats": { "count": 42, "dir_bytes": 1200000, "has_chroma_sqlite": true, ... },
  "persistence": { "ok": true, "checks": [ ... ] }
}
```

---

## Çalıştırma

```bash
# 1) Bağımlılıklar
pip install chromadb                            # vektör DB
pip install psycopg[binary] psycopg-pool redis  # opsiyonel Postgres+Redis
cd server && npm install                        # Express 5

# 2) DB init + API (5679) + Gateway (5680) + n8n (5678)
bash scripts/start_os.sh

# 3) Test
curl http://127.0.0.1:5680/api/health/gateway
curl http://127.0.0.1:5679/api/health/vectors
curl -X POST http://127.0.0.1:5680/api/founder -H 'Content-Type: application/json' \
     -d '{"message":"Basit bir todo app yap"}'
```

## Port Haritası

| Port | Servis |
|------|--------|
| 5678 | n8n UI (workflow editörü) |
| 5679 | Python engine API (source of truth) |
| 5680 | Express 5 Gateway (public-facing, global error handler) |
| 5432 | Postgres (opsiyonel, MEGACORP_DB_BACKEND=postgres) |
| 6379 | Redis (opsiyonel, MEGACORP_USE_REDIS=1) |
