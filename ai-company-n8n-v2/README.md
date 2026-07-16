# 🏢 MEGACORP AI — Dünya Çapında Yazılım Şirketi (1000+ AI Çalışanı)

> **Kurucu (sen) tek bir mesaj gönderirsin.** Bu mesaj; 1000+ AI çalışanı, 101 birbirine bağlı workflow, self-healing critic döngüleri ve lokal kaynaklara (CPU, GPU, disk, terminal, web) tam erişimle gerçekten çalışan bir ürüne dönüştürülür.

---

## 📊 Sayılarla MEGACORP
| Ölçüm | Değer |
|---|---|
| **Toplam workflow** | **101** |
| **Toplam node** | 1.422 |
| **Toplam bağlantı** | 1.435 |
| **Benzersiz AI rol** | 95 |
| **Simüle edilen kafa sayısı** | ~1024 |
| **Departman** | 22 |
| **Self-heal döngüsü** | Her workflow'da varsayılan 3 tekrar, master'da 4 |
| **Quality gate (Critic)** | Tüm üretim workflow'larında zorunlu |
| **Lokal erişim** | Terminal (bash), disk (read/write), web (HTTP), tarayıcı (Puppeteer MCP), Python/Node (GPU/CPU), Git, SQLite/Postgres |
| **Output klasörü** | `projects/` (kod, tasarım, döküman, infra, DB) |
| **Log/audit** | `logs/audit.log` |

---

## 📁 Proje Yapısı
```
ai-company-n8n-v2/
├── orchestrator/        (2 workflow) Master + Pipeline Planner
├── clevel/              (10) CEO/CTO/CPO/CFO/COO/CRO/CSO/CDO/CLCO
├── product/             (7) PRD, user research, squad, sign-off
├── design/              (5) Wireframe, Figma spec, a11y
├── engineering/         (10) Tech spec, BE/FE/mobile/API/DB/CR/build
├── ai_ml/               (5) LLM mimari, RAG, prompts, eval, GPU fine-tune
├── data/                (4) Tracking, ETL, dashboard, A/B test
├── qa/                  (5) Unit/E2E/manual/load test
├── devops/              (5) CI, Terraform, canary deploy, monitoring
├── security/            (3) Threat model, SAST/DAST, pentest
├── sre/                 (4) SLO, runbook, chaos, postmortem
├── gtm/                 (6) Pazarlama/GTM
├── sales/               (4) Playbook/pitch/outbound/partnerships
├── customer_success/    (5) Onboarding, support, retention
├── hr/                  (3) Hiring, L&D, perf review
├── legal/               (3) KVKK/sözleşme/IP
├── finance/             (3) Bütçe/fiyat/forecast
├── office/              (2) Lansman/operasyon
├── innovation/          (3) Tech radar, AR-GE, dev ekosistemi
├── platform/            (4) i18n, docs, SDK, status page
├── self_heal/           (5) Hata tespiti/auto-fix/regression/cost/monitör
├── feedback/            (3) Kullanıcı feedback/NPS/loop
├── shared/
│   ├── agent_roles.json       ~1024 AI çalışan rolü, persona, raporlama
│   ├── js_snippets.js         workflow'lar içi paylaşılan JS kodları
│   └── manifest.json          workflow katalogu
├── mcp_local/servers.json     MCP sunucu konfigürasyonu (10+ araç)
├── scripts/
│   ├── start.ps1              Windows PowerShell ile n8n başlatır
│   ├── generate_workflows.js  101 workflow'u sıfırdan üretir
│   ├── import_all.js          n8n REST API'ye toplu import
│   ├── check_workflows.js     JSON + bağlantı validasyonu
│   └── cli_demo.js            Zinciri konsolda simüle eder
├── credentials/              API anahtarları ve kimlik bilgileri
│   ├── openai.example.env
│   ├── github.example.env
│   └── slack.example.env
├── examples/
│   ├── example_request.json   Örnek kurucu isteği (AI özetleme özelliği)
│   └── curl.ps1                Webhook'a test isteği gönderir
├── projects/                  TÜM ÜRETİLEN KOD/DOKÜMAN/TASARIM BURAYA
├── logs/                      İşlem kaydı
└── tests/                     Otomatik testler
    └── workflow_validation.test.js
```

---

## 🚀 Kurulum (Windows)

### 1. Önkoşullar
- [Node.js](https://nodejs.org/) (v18+)
- [PowerShell 5.1+](https://aka.ms/windowspowershell)
- [n8n](https://n8n.io/) (otomatik kurulum `npm install` ile yapılacak)

### 2. Projeyi Klonlayın ve Bağımlılıkları Yükleyin
```powershell
cd C:\Users\ömer\Pictures\Yeni klasör\ai-company-n8n-v2
npm install
```

### 3. Gerekli Klasörleri Oluşturun
```powershell
New-Item -ItemType Directory -Path "projects" -Force
New-Item -ItemType Directory -Path "logs" -Force
New-Item -ItemType Directory -Path "credentials" -Force
```

### 4. API Anahtarlarını Yapılandırın
`credentials/` klasörü altındaki `.env` örnek dosyalarını kopyalayın ve kendi anahtarlarınızla güncelleyin:
```powershell
Copy-Item credentials\openai.example.env credentials\openai.env
Copy-Item credentials\github.example.env credentials\github.env
Copy-Item credentials\slack.example.env credentials\slack.env
```

### 5. n8n'i Başlatın
```powershell
.\[scripts\start.ps1](scripts\start.ps1)
```
Bu komut, `http://127.0.0.1:5678` adresinde n8n arayüzünü başlatacaktır.

---

## 🔄 İş Akışı (Agile + Squad + Kalite Kapılı)
Her talep şu zincirden geçer:
```
Founder mesajı (webhook /manual)
   │
   ▼
[00] 🧠 EA/COS/Scribe  →  brief netleştir, OKR oturt
   │    └─► bilgi eksikse → HTTP 202 ile netleştirme soruları
   ▼
[01] ⚙️ Pipeline Planner → hangi workflow'lar hangi sırayla/farklı koşullar
   │
   ▼
[10]🏛️ C-Level Strateji Konseyi
   │  CEO/CTO/CPO/CFO/COO/CRO/CSO/CDO/CLCO → konsensüs
   │  → APPROVED | REJECTED | REVISION
   ▼
[11]💰 Yatırım onayı, [12]🗺️ Roadmap, [13]🏗️ Mimari Kurul, [14]⚠️ Risk,
[15]💵 Bütçe, [16]💲 Fiyatlandırma, [17]📣 Duyuru, [18]⚖️ Hukuk, [19]✅ Go/No-Go
   │
   ▼
[20]📄 PRD → [21] PRD review → [22]🧑‍🔬 User research → [23]📊 Metrikler →
[24]🗂️ Squad atama → [25]🎯 User story → [26]✍️ CPO onayı
   │
   ▼
[30]🎨 Design system → [31]📐 Wireframe → [32]🖼️ HiFi Figma spec →
[33]♿ A11y → [34]👀 Design critique
   │
   ▼
[40]📐 Tech spec → [41]🔨 Task breakdown →
   ├─► [42]⚙️ Backend (Node/TS, PostgreSQL/Redis/Kafka)
   ├─► [43]🖥️ Frontend (React 18/Tailwind/shadcn/ui)
   ├─► [44]📱 Mobile (RN/iOS/Android)
   ├─► [45]🔌 API/OpenAPI sözleşmesi
   ├─► [46]🗄️ DB schema+migration
   ├─► [47]👀 Senior code review
   ├─► [48]🔗 Entegrasyon
   └─► [49]🏗️ Build/lint verify
   │
   ├── [50-54] 🧠 AI/ML (LLM mimari, RAG, prompts, eval, GPU fine-tune)
   ├── [55-58] 📊 Veri (tracking, ETL, dashboard, A/B test)
   │
   ▼
[60]🎯 QA strateji → [61]🧪 Unit → [62]🎮 E2E Playwright →
[63]🕵️ Manuel/exploratory → [64]⚡ Load/k6
   │
   ▼
[80-82] 🔒 Security (Threat model, SAST/DAST, Pentest)  →  critic onayı
   │
   ▼
[70]🔁 CI → [71]☁️ Terraform → [72]🚀 Canary deploy → [73]📈 Monitoring → [74]📝 Release notes
   │
   ▼
[85-88] 🚨 SRE (SLO, incident runbook, chaos, postmortem)
   │
   ▼
[90-95] 📣 Pazarlama/GTM (konum, reklamlar, içerik/SEO, sosyal, PR)
   │
   ▼
[100-103] 💼 Satış (playbook, pitch, outbound, partnerler)
   │
   ▼
[110-114] 💚 Müşteri Başarısı (onboarding, docs, L1-L3 destek, retention)
   │
   ▼
[120-122] 👥 HR (JD, oryantasyon, perf review)
[130-132] ⚖️ Hukuk (şartlar, sözleşmeler, IP)
[140-142] 💸 Finans (bütçe, fiyat, forecast)
[150-151] 🏢 Ofis operasyonları
   │
   ▼
[155-168] 🔬 AR-GE + 🔧 Platform (i18n, docs, SDK, status page)
   │
   ▼
[175-179] 🩺 Self-heal (hata izleme, auto-fix, regression, maliyet koruma, agent monitör)
[185-187] 🔁 Feedback loop (kullanıcı→NPS→product)
   │
   ▼
💾 TÜM ÇIKTILAR projects/ klasörüne yazılır + audit log'a düşer
✅ Founder'a tam rapor HTTP 200 olarak döner
```

---

## 🧪 Self-Healing & Quality Guarantees
Her workflow'da **zorunlu** mekanizmalar:

| Mekanizma | Nasıl çalışır? |
|---|---|
| **🧐 Critic / Quality Gate** | Her fazın çıktısı, **Staff-level Principal Critic** adlı bağımsız bir AI tarafından biçim/kapsam/kalite/güvenlik/ölçek/açıklık açısından puanlanır (0-10). |
| **🔄 Retry with Feedback Injection** | Critic onaylamazsa, çıktı `_self_heal_feedback` ile birlikte zincirin ilk ajanına geri gönderilir. Maksimum 3-5 tekrar. |
| **🛡️ Exhaustion fallback** | Tekrar limiti dolarsa, mevcut en iyi çıktı kaydedilip raporlanır (kayıp yok). |
| **🔍 Auto-Fix (176)** | Ayrı workflow, tespit edilen hataları otomatik düzeltmek için kod yaması üretir. |
| **♻️ Regression Scanner (177)** | Değişikliklerin eski işlevleri bozmamasını denetler. |
| **💸 Cost Guard (178)** | Token kullanımı, bulut maliyeti anormalliklerini yakalar. |
| **👁️ Agent Monitor (179)** | Tüm AI ajanların çıktı kalitesi, latency, hata oranını sürekli izler. |
| **📓 Audit Log** | Her tamamlanan workflow `logs/audit.log` dosyasına zaman/skor/tekrar sayısıyla yazılır. |
| **💾 Persistent Output** | Her fazın çıktısı `projects/<dept>/<wfid>.json` ve ilgili kod/doküman dosyaları olarak diske yazılır. |

---

## 💻 Lokal Kaynak Kullanımı
| Kaynak | Nasıl kullanılıyor? |
|---|---|
| **CPU / Çekirdekler** | `Execute Command` node'u ile `bash`/`python`/`make`/`npm` komutları çalıştırılır. Tüm sistem komutlarına erişim var. |
| **GPU (CUDA/Metal)** | `Execute Command` + MCP Python REPL ile `torch`, `ollama`, `llama.cpp` vb. doğrudan çalıştırılabilir. `nvidia-smi` kontrolleri AI/ML workflow'larında mevcut. |
| **Dosya sistemi** | `Read/Write Files` + `@modelcontextprotocol/server-filesystem` ile `projects/` altına kod/tasarım/doküman yazılır; mevcut dosyalar okunur. |
| **Terminal** | `Execute Command` ile herhangi bir komut: `git commit`, `npm install`, `docker build`, `terraform apply`, `python train.py` vb. |
| **Web** | `HTTP Request` node + `@modelcontextprotocol/server-fetch` ve `@modelcontextprotocol/server-puppeteer` ile herhangi bir URL'e istek gönderilir, sayfa kazınır, screenshot alınır. |
| **Git** | Yerel `git` CLI ile branch/commit/push/PR. GitHub MCP ile issue/PR/label yönetimi. |
| **Veritabanı** | SQLite MCP + Postgres MCP ile sorgu çekilir, şema oluşturulur. |
| **Python REPL** | `mcp-python-repl` ile canlı Python kodu çalıştır (Pandas, NumPy, PyTorch, Matplotlib). |
| **Memory** | `@modelcontextprotocol/server-memory` ile şirketin kalıcı hafızası (kararlar, SSS, ekip bilgisi). |

---

## 📂 İlk Bakılacak Dosyalar
1. `shared/agent_roles.json` → Tüm 1024 AI çalışan
2. `orchestrator/00_master.json` → Ana komuta merkezi
3. `examples/example_request.json` → Test için örnek istek
4. `scripts/generate_workflows.js` → Workflow üretici
5. `mcp_local/servers.json` → Lokal araçlar

---

## ⚠️ Güvenlik Notları
> ⚠️ **Güvenlik:** Execute Command ve MCP'ler tam yerel erişim sağlar. Bu sistem **yalnızca güvenilir girdilerle** çalıştırılmalıdır. İnternete açık deploy etmek isterseniz `N8N_ENCRYPTION_KEY` ayarlayın, API key zorunlu kılın ve webhook önüne bir reverse proxy + rate limiter koyun.

---

## 🚀 Hızlı Başlangıç

### 1. n8n'i Başlat
```powershell
.\[scripts\start.ps1](scripts\start.ps1)
```

### 2. Kurucu Mesajını Gönder
```powershell
.\[examples\curl.ps1](examples\curl.ps1)
```

### 3. Workflow'ları İçe Aktar
- n8n UI'da: **Workflows → Import from File** ile her departman klasöründeki JSON'ları yükleyin.
- **Toplu import için**:
  ```powershell
  $env:N8N_API_KEY = "your_api_key_here"
  node scripts\import_all.js
  ```

### 4. Master Workflow'u Aktif Et
- `00 🧠 MASTER — Founder Command Center` workflow'unu açın ve **Active** düğmesine basın.

---

## 🧩 Özelleştirme Önerileri
- **Kendi teknoloji stack'inizi kullanmak**: `shared/agent_roles.json` içinde `SR-BE`/`SR-FE` rollerinin persona'sını düzenleyin.
- **Ek departman/rol eklemek**: `shared/agent_roles.json` ve `scripts/generate_workflows.js` dosyalarını güncelleyin.
- **Gerçek Slack/Jira/Linear/Figma entegrasyonu**: n8n'in yerleşik node'larını ilgili workflow'larda bağlayın.

---

## 📊 Testler
Testleri çalıştırmak için:
```powershell
npm test
```

---

İyi çalışmalar — MEGACORP emirlerinizde! 🏢🚀