# 🏢 MEGACORP-AI OS v3 — Multi-Agent İşletim Sistemi

Dünya çapında bir yazılım şirketini tamamen yerelde çalıştıran gerçek bir
**multi-agent AI işletim sistemi**. Workflow koleksiyonu olmaktan çıktı; global
hafıza, akıllı planlayıcı, dinamik yönlendirici, çok hesaplı model router,
paralel ajan üretimi, consensus seçici, kendi kendini onaran (self-healing)
pipeline, durum makinesi ve event bus ile gerçek bir OS.

---

## 🏗️ Mimari (10 Teslim Kriteri Tamam)

```
Founder Request
     │
     ▼
┌─────────────────────────────────────────────┐
│ 01 PLANNER AGENT                            │ → Görev grafiği (task graph) üretir
│     (goal → tasks + bağımlılıklar)          │
└─────────────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────────────┐
│ 02 DYNAMIC ROUTER                           │ → Görev tipi → departman
│     backend→engineering, ui→design, vb.     │
└─────────────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────────────┐
│ 03 MODEL ROUTER                             │ → 4 OpenRouter hesabı + Ollama failover
│     • simple_code  → Codestral              │ • Günlük token limit takibi
│     • general_dev → Devstral                │ • Rate limit → otomatik geçiş
│     • architecture→ Mistral Large           │
└─────────────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────────────┐
│ PARALLEL WORKERS (3-4 ajan aynı görev için) │
│   ├─ Agent A                                │
│   ├─ Agent B                                │
│   ├─ Agent C                                │
│   └─ Agent D                                │
└─────────────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────────────┐
│ 04 CONSENSUS ENGINE                         │ → En iyi çözümü seçer
│     (perf / bakım / güvenlik / ölçek /     │   performans/bakım/güvenlik/ölçek/sadelik
│      sadelik skorlarıyla)                   │
└─────────────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────────────┐
│ 🧐 CRITIC (Quality Gate)                    │ → Kodu okumakla kalmaz ÇALIŞTIRIR
│     • npm test / build çalıştırır          │   (npm test / tsc)
│     • JSON skoru (0-100)                    │
│     • onaylamazsa feedback loop             │
└─────────────────────────────────────────────┘
     │ (hata varsa)
     ▼
┌─────────────────────────────────────────────┐
│ SELF-HEALING PIPELINE                       │ → Hata sınıflandırma → Patch üretme
│     • Log Collector                         │ → Otomatik yama uygulama → Retest
│     • Error Classifier (syntax/type/dep/…) │ → Başarısız olursa yeniden dene (4 hak)
│     • Fix Generator                         │
│     • Patch Apply → Retest                  │
└─────────────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────────────┐
│ STATE MACHINE + EVENT BUS                   │
│   IDEATION→PLANNING→ARCHITECTURE→DEV→TEST→ │ • Eventler: task.created, code.generated,
│   DEPLOYMENT→MONITORING→MAINTENANCE         │   test.failed, critic.rejected, ...
└─────────────────────────────────────────────┘
     │
     ▼
💾 GLOBAL MEMORY (SQLite) + disk → logs/audit
```

---

## 📊 Sistem Bileşenleri

| Katman | Dosya | Açıklama |
|---|---|---|
| **DB Şeması** | `os/db_init.py` | 8 tablo: memory_global, memory_project, memory_department, memory_task, projects, tasks, event_bus, model_usage, audit_log |
| **Global Memory** | `os/db.py` | 4 seviye hafıza: global/proje/departman/görev. Versiyonlama + TTL. |
| **LLM Client** | `os/llm.py` | 4 OpenRouter hesabı + Ollama + mock_stub fallback. Hesap limitli, otomatik failover. |
| **Planner** | `os/agents.py` | Hedef → görev grafiği. |
| **Router** | `os/agents.py` | Tip→departman yönlendirme. |
| **Model Router** | `os/llm.py` | Görev tipine göre model seçimi + günlük limit kontrolü + failover. |
| **Paralel Execution** | `os/engine.py` | Görev başına 1-4 paralel ajan aynı çözümü farklı yaklaşımlarla üretir. |
| **Consensus** | `os/agents.py` | Paralel çıktıları 6 kriterde skorlayıp kazananı seçer. |
| **Critic** | `os/agents.py` | Kalite denetimi + skor + engelleyici sorunlar. |
| **Self-Heal** | `os/engine.py` + `os/agents.py` | Çalıştırma → hata sınıflandırma → patch üret → uygulama → retest. Maks 4 tur. |
| **Durum Makinesi** | `os/db.py` | IDEATION→PLANNING→ARCHITECTURE→DEVELOPMENT→TESTING→DEPLOYMENT→MONITORING→MAINTENANCE |
| **Event Bus** | `os/db.py` | Event yayın/dinle tabanlı gevşek bağlılık. |
| **REST API** | `os/api.py` | Port 5679. `/api/founder`, `/api/projects/:id`, `/api/events`, `/api/models/usage` |
| **n8n UI** | `workflows/*.json` | Webhook giriş paneli + otomatik dashboard + manuel işlem tetikleyicileri. |
| **CLI** | `os/cli.py` | Doğrudan terminalden proje çalıştırmak için. |
| **Tools** | `os/tools.py` | Dosya yazma, terminal komutu çalıştırma, patch uygulama, git commit, Node projesi scaffold. |
| **MCP** | `mcp/servers.json` | 8 MCP sunucusu: filesystem, terminal, browser, github, memory, fetch, python-repl, sqlite. |

---

## 🗄️ Veri Tabanı Şeması

```sql
memory_global      (id, key, value, version, ttl_seconds, updated_at)
memory_project     (project_id PK, title, summary, architecture, decisions, current_state, ...)
memory_department  (id, project_id, department, context, version, updated_at)
memory_task        (task_id PK, project_id, task_type, input, output, critic_result, score, ...)
projects           (project_id PK, title, founder_message, current_state, priority, ...)
tasks              (task_id PK, project_id, task_type, title, depends_on, status, result, ...)
event_bus          (id, event_type, project_id, task_id, payload, status, created_at, processed_at)
model_usage        (id, account_id, model, tokens_in, tokens_out, cost_usd, day)
audit_log          (id, project_id, task_id, workflow, event, detail, created_at)
```

---

## 🚀 Çalıştırma

### 1. Kurulum (hazır)
```bash
cd megacorp-os
npm install       # n8n için (isteğe bağlı, UI sağlar)
pip install ...   # Sadece standart kütüphane kullanır, pip gerekmez!
```

### 2. Ortam Değişkenleri
OpenRouter kullanmak istiyorsanız 1-4 arası anahtar tanımlayabilirsiniz.
Ollama varsa otomatik olarak kullanır (bakım gerektirmez).
Hiçbiri yoksa mock_stub devreye girer (test amaçlı).

```bash
export OPENROUTER_API_KEY_1=sk-or-v1-...
export OPENROUTER_API_KEY_2=sk-or-v1-...
export OPENROUTER_API_KEY_3=sk-or-v1-...
export OPENROUTER_API_KEY_4=sk-or-v1-...
# Opsiyonel
export OLLAMA_URL=http://127.0.0.1:11434/api/chat
export LOCAL_MODEL=qwen2.5-coder
```

### 3. Başlatma
```bash
bash scripts/start_os.sh
```

Şunlar açılır:
- Python REST API → http://127.0.0.1:5679
- n8n UI → http://127.0.0.1:5678 (opsiyonel)

### 4. Kurucu isteği gönder

**cURL ile (API üzerinden):**
```bash
curl -X POST http://127.0.0.1:5679/api/founder \
  -H "Content-Type: application/json" \
  -d @examples/founder.json
```

**CLI ile (senkron, konsolda izle):**
```bash
python3 os/cli.py "AI destekli PDF sözleşme özetleme modülü yap."
```

**n8n Webhook üzerinden:**
```bash
curl -X POST http://127.0.0.1:5678/webhook/founder \
  -H "Content-Type: application/json" \
  -d @examples/founder.json
```

### 5. Projeyi izle
```bash
curl http://127.0.0.1:5679/api/projects/<project_id> | jq
# veya
python3 os/cli.py --project <project_id>
```

---

## 📈 Model Yönlendirme Tablosu

| İş Tipi | Model | Hesap(lar) |
|---|---|---|
| Mimari karar | Mistral Large | acct1 veya acct2 |
| Genel geliştirme | Devstral Small | acct3 veya acct4 |
| Basit kod | Codestral | acct4 |
| İnatçı bug | Mistral Large | acct1 |
| Toplu refactor | Devstral | acct3 |
| Dokümantasyon | Codestral | acct4 |
| Planner/Critic/Consensus | Mistral Large | acct1 veya acct2 |

Her hesap için **günlük USD limiti** takip edilir, limit dolunca otomatik olarak
bir sonraki hesaba geçer. Tüm hesaplar doluysa ve yerelde Ollama varsa oraya
düşer. Hiçbiri yoksa mock_stub ile test akışı çalışır.

---

## ♻️ Self-Healing Nasıl Çalışır?

1. **Build & Test** — Yazılan kod proje klasörüne yazılır, `npm test`/`build` koşar.
2. **Failure Detection** — Çıkış kodu 0 değilse hata yakalanır.
3. **Log Collection** — stderr son 4000 karakteri alınır.
4. **Error Classifier** — Ajan hata tipini ayıklar:
   - `syntax`, `type_error`, `dependency`, `api_contract`,
   - `database_migration`, `security`, `logic`, `network`, `config`.
5. **Fix Generator** — Hata bilgisi + mevcut dosyalar verilerek yama üretilir.
6. **Patch Apply** — Eski kod yenisiyle değiştirilir (başarısız olursa sona ekleme yapar).
7. **Retest** — Komut tekrar çalıştırılır.
8. **Döngü** — En fazla 4 deneme. Başarısız olursa critic feedback ile insan önüne düşer.

Buna ek olarak **Critic Kalite Kapısı** 70 skorunun altındaki çıktıyı da
self-heal loop'a sokar (retries → critic onaylayana kadar).

---

## 🧪 Consensus Engine

Kritik görevler (mimari, backend, frontend, ui) **3-4 paralel ajan** tarafından
farklı yaklaşımlarla çözülür. Consensus ajanı her bir çözüme şu 6 kriterde 0-10
puan verir:
1. Doğruluk / çalışırlık
2. Performans
3. Güvenlik
4. Bakım kolaylığı
5. Ölçeklenebilirlik
6. Kod sadeliği

En yüksek toplam skorlu çözüm **kazanan** seçilir ve o çözümün dosyaları yazılır.
Diğer çözümler audit log'a kaydedilir.

---

## 📁 Proje Çıktıları

Her proje `projects/<project_id>/` altında şu yapıda dosya üretir:
- `package.json`, `tsconfig.json`, `.gitignore`
- `src/…` kaynak kod
- `src/**/*.test.*` testler
- `.git/` otomatik commit geçmişi

Departman çıktıları (PRD, mimari kararlar, hukuki metin, pazarlama metni vb.)
ayrıca `memory/megacorp.db` içinde `memory_department` tablosunda JSON olarak
saklanır.

---

## 🔌 API Endpointleri

| Metot | Yol | Açıklama |
|---|---|---|
| POST | `/api/founder` | Yeni proje başlat (async, 202 döner) |
| POST | `/api/task/:tid/run` | Bir görevi tekrar çalıştır |
| GET | `/api/projects` | Son 50 proje |
| GET | `/api/projects/:pid` | Proje + tasklar + eventler |
| GET | `/api/events?limit=N` | İşlenmemiş eventler |
| GET | `/api/models/usage` | Hesap bazlı günlük kullanım |
| GET | `/api/health` | Sağlamlık |
| GET | `/api/memory?key=…` | Global hafıza oku |

---

## ⚠️ Notlar

- **Yerel çalışır**, tam disk/terminal/GPU/CPU erişimi vardır. Güvenilmeyen
  girdilerle internete açmayın.
- Kod ajanları **Execute Command** ile bilgisayarınızda komut çalıştırabilir.
  Proje klasörü dışına yazmayı `write_files` içindeki path-traversal denetimi engeller.
- Ağ yoksa npm install atlanır, sadece scaffold dosyaları yazılır; testler
  için yerel derleyici yoksa critic kendi skorlamasıyla karar verir.
- LLM anahtarı yoksa mock_stub ile uçtan uca akış gösterilir ama kod üretimi
  şablon düzeyinde kalır. Gerçek sonuçlar için OpenRouter anahtarı veya Ollama önerilir.

İyi çalışmalar patron! 🏢🚀
