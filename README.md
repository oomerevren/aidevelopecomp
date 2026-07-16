# 🏢 MEGACORP AI — Dünya Çapında Otomatik Yazılım Şirketi Simülasyonu

> **Tek bir kurucu mesajı → 1000+ AI çalışanı → 101 n8n workflow → Tam çalışır, production-ready kod/doküman/tasarım/infra output**

[![n8n](https://img.shields.io/badge/n8n-workflow-orange?logo=n8n)](https://n8n.io/)
[![Workflows](https://img.shields.io/badge/Workflows-101-blue)](#-workflow-mimarisi)
[![AI Roles](https://img.shields.io/badge/AI_Roles-95_unique-purple)](#-ai-çalışanları-roller)
[![Headcount](https://img.shields.io/badge/Simüle_Edilen_Kafa-1024+-green)](#-ai-çalışanları-roller)
[![Departments](https://img.shields.io/badge/Departmanlar-22-red)](#-departmanlar-ve-workflow-aşamaları)
[![Self-Heal](https://img.shields.io/badge/Self_Healing-Aktif-brightgreen)](#-self-healing--kalite-garantileri)
[![MCP](https://img.shields.io/badge/MCP_Local-10+_Servers-teal)](#-mcp-local---lokal-kaynak-erişimi)

---

## 🎯 Proje Nedir?

**MEGACORP AI**, n8n workflow otomasyon platformu üzerinde inşa edilmiş, **tam otomatik bir yazılım şirketi simülasyonudur**. Kurucu (sen) tek bir doğal dil mesajı gönderir; sistem bu mesajı 22 departman, 95 benzersiz AI rolü, ~1024 simüle edilmiş kafa ve 101 birbirine bağlı workflow üzerinden geçirerek; **gerçekten çalışan kod, Figma tasarım spesifikasyonları, API sözleşmeleri, veritabanı şemaları, CI/CD pipeline'ları, test dosyaları, güvenlik raporları, pazarlama materyalleri, satış pitch deckleri, hukuki sözleşmeler, finansal modeller ve operasyonel runbook'lar** üretir.

Tüm çıktılar `projects/` klasörüne dosya olarak yazılır, her adım `logs/audit.log`'a kaydedilir ve süreç **self-healing (kendini onaran) kalite kapıları** ile korunur.

---

## ✨ Temel Özellikler

| Özellik | Detay |
|---------|-------|
| **🤖 95 Benzersiz AI Rolü** | CEO, CTO, CPO, CFO, COO, CRO, CSO, CDO, CLCO + VPE, Principal Architect, Senior BE/FE/Mobile, ML Engineer, QA Automation, SRE, Security, Growth, AE, CSM, HRBP, GC, FP&A, R&D, DevRel ve daha fazlası |
| **👥 1024+ Simüle Edilen Kafa** | Her rol için `n` (kişi sayısı) tanımlandı; toplam ~1024 sanal çalışan |
| **🔗 101 Bağlantılı Workflow** | Orchestrator → C-Level → Product → Design → Engineering → AI/ML → Data → QA → DevOps → Security → SRE → GTM → Sales → CS → HR/Legal/Finance/Office → Innovation/Platform → Self-Heal → Feedback Loop |
| **🧐 Self-Healing Quality Gates** | Her workflow sonunda **Staff Principal Critic** (bağımsız kalite kontrolcüsü) çıktıları 0-10 arası puanlar; onaylanmazsa `maxRetries` (varsayılan 3, master'da 4) kez feedback ile tekrar |
| **💻 Tam Lokal Kaynak Erişimi** | Terminal (bash/PowerShell), dosya sistemi (read/write), GPU (CUDA/Metal), Python REPL (PyTorch, Ollama), Git, SQLite/PostgreSQL, Web (HTTP + Puppeteer), MCP (10+ server) |
| **📁 Persistent Output** | Tüm üretim `projects/<departman>/<workflow_id>.json` + kod/dosya ağacı olarak diske yazılır |
| **📓 Audit Trail** | Her tamamlanan workflow: timestamp, request_id, retry sayısı, critic skoru, workflow adı ile `logs/audit.log`'a append edilir |
| **⚡ CLI Demo Modu** | LLM çağrısı yapmadan tüm zinciri konsolda simüle eden `scripts/cli_demo.js` |

---

## 📊 Sayılarla MEGACORP

| Ölçüm | Değer |
|-------|-------|
| **Toplam Workflow** | **101** |
| **Toplam Node** | **1.422** |
| **Toplam Bağlantı** | **1.435** |
| **Benzersiz AI Rol** | **95** |
| **Simüle Edilen Kafa Sayısı** | **~1.024** |
| **Departman** | **22** |
| **Self-Heal Döngüsü** | Her workflow'da varsayılan 3 tekrar, Master'da 4 |
| **Quality Gate (Critic)** | Tüm üretim workflow'larında **zorunlu** |
| **Lokal Erişim Araçları** | Terminal, Disk, GPU, Web, Git, DB, Python, Memory, Slack, GitHub, Google Drive, Fetch |
| **Output Klasörü** | `projects/` (kod, tasarım, döküman, infra, DB, test, config) |
| **Log/Audit** | `logs/audit.log` |

---

## 🏗️ Mimari Genel Bakış

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        FOUNDER MESSAGE (Webhook/Manual)                     │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  🎯 ORCHESTRATOR (2) — Master Command Center + Pipeline Planner             │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  🏛️ C-LEVEL STRATEJİ KONSEYİ (10) — CEO/CTO/CPO/CFO/COO/CRO/CSO/CDO/CLCO   │
│  → Konsensüs: APPROVED | REJECTED | REVISION                                │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  📦 PRODUCT (7) → 🎨 DESIGN (5) → 💻 ENGINEERING (10) → 🧠 AI/ML (5)       │
│  → 📊 DATA (4) → 🧪 QA (5) → 🔒 SECURITY (3) → 🚢 DEVOPS (5)               │
│  → 🚨 SRE (4) → 📣 GTM (6) → 💼 SALES (4) → 💚 CUSTOMER SUCCESS (5)       │
│  → 👥 HR (3) → ⚖️ LEGAL (3) → 💸 FINANCE (3) → 🏢 OFFICE (2)               │
│  → 🔬 INNOVATION (3) → 🔧 PLATFORM (4) → 🩺 SELF-HEAL (5) → 🔁 FEEDBACK (3)│
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  💾 PROJECTS/ + 📓 AUDIT.LOG + ✅ FOUNDER'A HTTP 200 RAPOR                  │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 📁 Proje Yapısı

```
aidevelopecomp/
├── ai-company-n8n-v2/                    # Ana proje kökü
│   ├── orchestrator/                     # 2 workflow: Master + Pipeline Planner
│   ├── clevel/                           # 10 workflow: C-Level konseyi
│   ├── product/                          # 7 workflow: PRD, research, squad, sign-off
│   ├── design/                           # 5 workflow: Design system, wireframe, Figma, a11y, critique
│   ├── engineering/                      # 10 workflow: Tech spec, BE/FE/Mobile/API/DB/CR/Build
│   ├── ai_ml/                            # 5 workflow: LLM arch, RAG, prompts, eval, fine-tune
│   ├── data/                             # 4 workflow: Tracking, ETL, dashboard, A/B test
│   ├── qa/                               # 5 workflow: Strategy, unit, E2E, manual, load
│   ├── devops/                           # 5 workflow: CI, Terraform, deploy, monitoring, release
│   ├── security/                         # 3 workflow: Threat model, SAST/DAST, pentest
│   ├── sre/                              # 4 workflow: SLO, runbook, chaos, postmortem
│   ├── gtm/                              # 6 workflow: GTM strategy, positioning, ads, content, social, PR
│   ├── sales/                            # 4 workflow: Playbook, pitch, outbound, partnerships
│   ├── customer_success/                 # 5 workflow: Onboarding, docs, support, retention, escalation
│   ├── hr/                               # 3 workflow: Hiring, L&D, perf review
│   ├── legal/                            # 3 workflow: KVKK/GDPR, contracts, IP
│   ├── finance/                          # 3 workflow: Budget, pricing, forecast
│   ├── office/                           # 2 workflow: Launch event, ops checklist
│   ├── innovation/                       # 3 workflow: Tech radar, horizon R&D, dev ecosystem
│   ├── platform/                         # 4 workflow: i18n, docs site, SDK, status page
│   ├── self_heal/                        # 5 workflow: Error detect, auto-fix, regression, cost, agent monitor
│   ├── feedback/                         # 3 workflow: User feedback, NPS, loop back
│   ├── shared/
│   │   ├── agent_roles.json              # ~1024 AI çalışan rolü, persona, raporlama hiyerarşisi
│   │   ├── js_snippets.js                # Workflow'lar arası paylaşılan JS yardımcıları
│   │   └── manifest.json                 # Workflow kataloğu (otomatik üretilir)
│   ├── mcp_local/
│   │   └── servers.json                  # 10+ MCP sunucu konfigürasyonu (lokal araçlar)
│   ├── scripts/
│   │   ├── start.ps1                     # Windows PowerShell ile n8n başlatıcı
│   │   ├── generate_workflows.js         # 101 workflow'u sıfırdan üreten generator
│   │   ├── import_all.js                 # n8n REST API'ye toplu import
│   │   ├── check_workflows.js            # JSON + bağlantı validasyonu
│   │   └── cli_demo.js                   # Zinciri LLM'siz konsolda simüle eden demo
│   ├── credentials/                      # API anahtarları (örnek .env dosyaları)
│   │   ├── openai.example.env
│   │   ├── github.example.env
│   │   └── slack.example.env
│   ├── examples/
│   │   ├── example_request.json          # Örnek kurucu isteği (AI özetleme özelliği)
│   │   └── curl.ps1                      # Webhook'a test isteği gönderen script
│   ├── projects/                         # TÜM ÜRETİLEN KOD/DOKÜMAN/TASARIM/INFRA BURAYA
│   ├── logs/                             # İşlem kayıtları (audit.log)
│   └── tests/                            # Otomatik testler
│       └── workflow_validation.test.js
├── .n8n/                                 # n8n konfigürasyonu
└── README.md                             # Bu dosya
```

---

## 🚀 Kurulum (Windows)

### 1. Önkoşullar

- [Node.js](https://nodejs.org/) **v18+** (LTS önerilir)
- [PowerShell 5.1+](https://aka.ms/windowspowershell) (Windows 10/11'de varsayılan)
- [Git](https://git-scm.com/)
- **Opsiyonel ama önerilen:** [Docker](https://www.docker.com/) (PostgreSQL, Redis vb. için)

### 2. Projeyi Klonlayın ve Bağımlılıkları Yükleyin

```powershell
# Repository'yi klonlayın
git clone https://github.com/oomerevren/aidevelopecomp.git
cd aidevelopecomp/ai-company-n8n-v2

# Bağımlılıkları yükleyin (n8n + MCP server'ları + test araçları)
npm install
```

### 3. Gerekli Klasörleri Oluşturun

```powershell
New-Item -ItemType Directory -Path "projects" -Force
New-Item -ItemType Directory -Path "logs" -Force
New-Item -ItemType Directory -Path "credentials" -Force
```

### 4. API Anahtarlarını Yapılandırın

`credentials/` klasörü altındaki örnek dosyaları kopyalayın ve kendi anahtarlarınızla güncelleyin:

```powershell
Copy-Item credentials\openai.example.env credentials\openai.env
Copy-Item credentials\github.example.env credentials\github.env
Copy-Item credentials\slack.example.env credentials\slack.env
```

Ardından her `.env` dosyasını açın ve placeholder değerleri gerçek API keylerinizle değiştirin:

```env
# credentials/openai.env
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx

# credentials/github.env
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxxxxxx

# credentials/slack.env
SLACK_TOKEN=xoxb-xxxxxxxxxxxxxxxxxxxxxxxx
SLACK_TEAM=TXXXXXXXXX
```

> **Not:** Bu dosyalar `.gitignore`'a eklenmeli ve asla commit edilmemelidir.

### 5. n8n'i Başlatın

```powershell
.\scripts\start.ps1
```

Bu komut şu ortam değişkenlerini ayarlayıp n8n'i başlatır:
- `N8N_PORT=5678`, `N8N_HOST=127.0.0.1`
- `N8N_ENCRYPTION_KEY` (şifreleme anahtarı)
- `N8N_RUNNERS_ENABLED=true` (Execute Command node'larının çalışması için)
- `N8N_MCP_ENABLED=true` (MCP client desteği için)
- `NODE_FUNCTION_ALLOW_EXTERNAL=*` (dış modül require izni)

n8n arayüzü: **http://127.0.0.1:5678**

---

## ⚡ Hızlı Başlangıç (5 Dakika)

### 1. n8n'i Başlatın
```powershell
.\scripts\start.ps1
```

### 2. Workflow'ları Oluşturun (İlk kez veya güncelleme sonrası)
```powershell
node scripts\generate_workflows.js
```
Bu script `shared/agent_roles.json` ve departman tanımını okuyup **101 workflow JSON dosyasını** ilgili departman klasörlerine yazar ve `shared/manifest.json` üretir.

### 3. Workflow'ları n8n'e İçe Aktarın

**Tek tek (UI ile):**
- n8n UI → **Workflows → Import from File** → Her departman klasöründeki `.json` dosyalarını seçin

**Toplu (Script ile - önerilen):**
```powershell
$env:N8N_API_KEY = "your_n8n_api_key_here"  # n8n Settings > API > Create API Key
node scripts\import_all.js
```

### 4. Master Workflow'u Aktif Edin
- n8n UI'da **`00 🧠 MASTER — Founder Command Center`** workflow'unu açın
- Sağ üst **Active** toggle'ını açın

### 5. İlk Kurucu Mesajını Gönderin
```powershell
.\examples\curl.ps1
```
Bu, `examples/example_request.json` içindeki örnek mesajı webhook endpoint'ine POST eder.

### 6. Sonuçları İzleyin
- **n8n UI:** Execution log'larından her workflow'nun durumunu takip edin
- **Dosya çıktısı:** `projects/` klasörü altına departman bazlı çıktılar yazılır
- **Audit log:** `logs/audit.log` dosyasından tam izlenebilirlik

---

## 🔄 İş Akışı Detayı (Agile + Squad + Kalite Kapılı)

Her talep şu **zorunlu zincirden** geçer:

```
Founder mesajı (webhook / manual trigger)
         │
         ▼
[00] 🧠 EA/COS/Scribe     → Brief netleştir, OKR oturt, karar kaydı tut
         │    └─► Bilgi eksikse → HTTP 202 ile netleştirme soruları döner
         ▼
[01] ⚙️ Pipeline Planner  → Hangi workflow'lar hangi sırayla/koşulla çalışacak
         │
         ▼
[10-19] 🏛️ C-LEVEL KONSEYİ (10 workflow)
   CEO/CTO/CPO/CFO/COO/CRO/CSO/CDO/CLCO → Her biri bağımsız değerlendirme
   → C-Level Konsensüs: APPROVED | REJECTED | REVISION
         │
         ▼
[20-26] 📦 PRODUCT (7 workflow)
   PRD → Review → User Research → Metrics → Squad Atama → User Story → CPO Sign-off
         │
         ▼
[30-34] 🎨 DESIGN (5 workflow)
   Design System → Wireframe → HiFi Figma Spec → Accessibility → Design Critique
         │
         ▼
[40-49] 💻 ENGINEERING (10 workflow)
   Tech Spec → Task Breakdown → ┌─ Backend (Node/TS, PostgreSQL/Redis/Kafka)
                                 ├─ Frontend (React 18, Tailwind, shadcn/ui)
                                 ├─ Mobile (React Native / iOS / Android)
                                 ├─ API/OpenAPI Contract
                                 ├─ DB Schema + Migration
                                 ├─ Senior Code Review
                                 ├─ Integration
                                 └─ Build & Lint Verify
         │
         ├─► [50-54] 🧠 AI/ML (5 workflow): LLM Arch, RAG, Prompts, Eval, GPU Fine-tune
         ├─► [55-58] 📊 DATA (4 workflow): Tracking Plan, ETL/dbt, Dashboard, A/B Test
         │
         ▼
[60-64] 🧪 QA (5 workflow)
   Test Strategy → Unit → E2E (Playwright) → Manual/Exploratory → Load (k6)
         │
         ▼
[80-82] 🔒 SECURITY (3 workflow)
   Threat Model (STRIDE) → SAST/DAST/SCA → Penetration Test → Critic onayı
         │
         ▼
[70-74] 🚢 DEVOPS (5 workflow)
   CI Pipeline → Terraform Infra → Canary Deploy → Monitoring/Alerting → Release Notes
         │
         ▼
[85-88] 🚨 SRE (4 workflow)
   SLO/SLI → Incident Runbook → Chaos Engineering → Postmortem Template
         │
         ▼
[90-95] 📣 GTM (6 workflow)
   GTM Strategy → Positioning → Paid Ads → Content/SEO → Social/Video → PR/Launch
         │
         ▼
[100-103] 💼 SALES (4 workflow)
   Playbook → Pitch Deck/Demo → Outbound Cadence → Partnerships
         │
         ▼
[110-114] 💚 CUSTOMER SUCCESS (5 workflow)
   Onboarding → Help Center/Docs → Support Runbook (L1-L2-L3) → Retention/NPS → Escalation
         │
         ▼
[120-122] 👥 HR | [130-132] ⚖️ LEGAL | [140-142] 💸 FINANCE | [150-151] 🏢 OFFICE
         │
         ▼
[155-157] 🔬 INNOVATION | [165-168] 🔧 PLATFORM
         │
         ▼
[175-179] 🩺 SELF-HEAL (5 workflow - SÜREKLİ ÇALIŞIR)
   Error Detect → Auto-Fix → Regression Scan → Cost Guard → Agent Monitor
         │
         ▼
[185-187] 🔁 FEEDBACK LOOP (3 workflow)
   User Feedback → NPS Analysis → Loop Back to Product
         │
         ▼
💾 TÜM ÇIKTILAR projects/ klasörüne + logs/audit.log'a
✅ Founder'a tam rapor HTTP 200 olarak döner
```

---

## 🧪 Self-Healing & Kalite Garantileri

Her **üretim workflow'unda** (critic: false olmayanlarda) şu mekanizmalar **zorunludur**:

| Mekanizma | Nasıl Çalışır? |
|-----------|----------------|
| **🧐 Critic / Quality Gate** | Her fazın çıktısı, **Staff Principal Critic** adlı bağımsız bir AI ajan tarafından 6 boyutta puanlanır: Biçim (JSON geçerlilik/sema), Kapsam, Kalite (kod çalışır mı, test var mı), Güvenlik (SQLi/XSS/Auth), Ölçeklenebilirlik, Açıklık. Skor 0-10. |
| **🔄 Retry with Feedback Injection** | Critic onaylamazsa (`approve: false`), çıktının `_self_heal_feedback` alanı zincirin **ilk ajanına** enjekte edilir. Maksimum `maxRetries` (varsayılan 3, master 4) kez tekrar. |
| **🛡️ Exhaustion Fallback** | Tekrar limiti dolarsa, mevcut en iyi çıktı kaydedilip raporlanır — **hiçbir veri kaybolmaz**. |
| **🔍 Auto-Fix (wf 176)** | Ayrı workflow, tespit edilen hataları otomatik düzeltmek için kod yaması (patch) üretir. |
| **♻️ Regression Scanner (wf 177)** | Değişikliklerin eski işlevleri bozmamasını denetler (test suite yeniden çalıştırma). |
| **💸 Cost Guard (wf 178)** | Token kullanımı, bulut maliyeti (API çağrıları, GPU saati) anormalliklerini yakalar. |
| **👁️ Agent Monitor (wf 179)** | Tüm AI ajanların çıktı kalitesi, latency, hata oranını sürekli izler; anomaly detection. |
| **📓 Audit Log** | Her tamamlanan workflow `logs/audit.log` dosyasına: `timestamp [workflow_id] rid=xxx retries=N score=X.Y wf=Workflow Adı` formatında yazılır. |
| **💾 Persistent Output** | Her fazın çıktısı `projects/<dept>/<wfid>.json` ve ilgili kod/doküman dosyaları olarak diske yazılır. |

**Critic Şablonu (her workflow'a enjekte edilir):**
```json
{
  "approve": true|false,
  "score": 0-10,
  "blocking_issues": ["kritik engeller"],
  "minor_suggestions": ["küçük iyileştirmeler"],
  "fix_instructions": "Ajanlara geri verilecek somut düzeltme talimatları"
}
```

---

## 💻 Lokal Kaynak Kullanımı (MCP + Execute Command)

Sistem **tam yerel erişim** sağlar — bulut bağımlılığı yoktur:

| Kaynak | Nasıl Kullanılıyor? | Workflow Örnekleri |
|--------|---------------------|-------------------|
| **CPU / Çekirdekler** | `Execute Command` node'u ile `bash`/`python`/`make`/`npm`/`git`/`docker`/`terraform` komutları çalıştırılır | Tüm engineering, devops, ai_ml, qa workflow'ları |
| **GPU (CUDA/Metal)** | `Execute Command` + MCP Python REPL ile `torch`, `ollama`, `llama.cpp`, `vLLM` doğrudan çalıştırılır; `nvidia-smi` kontrolleri AI/ML workflow'larında mevcut | `54_finetune`, `51_rag`, `53_eval` |
| **Dosya Sistemi** | `Read/Write Files` node + `@modelcontextprotocol/server-filesystem` ile `projects/` altına kod/tasarım/döküman yazılır; mevcut dosyalar okunur | Tüm workflow'lar output yazarken |
| **Terminal** | `Execute Command` ile herhangi bir CLI: `git commit`, `npm install`, `docker build`, `terraform apply`, `python train.py`, `k6 run` | Engineering build, DevOps deploy, QA load test |
| **Web (HTTP + Browser)** | `HTTP Request` node + `@modelcontextprotocol/server-fetch` ve `@modelcontextprotocol/server-puppeteer` ile herhangi bir URL'e istek, sayfa kazıma, screenshot alma | GTM research, Competitor analysis, Design reference |
| **Git** | Yerel `git` CLI ile branch/commit/push/PR; GitHub MCP ile issue/PR/label yönetimi | DevOps release, Engineering integration |
| **Veritabanı** | SQLite MCP (`server-sqlite`) + Postgres MCP (`server-postgres`) ile sorgu çekme, şema oluşturma, migration | Data ETL, Engineering DB schema, Analytics |
| **Python REPL** | `mcp-python-repl` (uvx) ile canlı Python: Pandas, NumPy, PyTorch, Matplotlib, Scikit-learn | AI/ML training, Data analysis, Eval metrics |
| **Memory (Hafıza)** | `@modelcontextprotocol/server-memory` ile şirketin kalıcı hafızası: kararlar, SSS, ekip bilgisi, önceki sprint çıktıları | Tüm workflow'lar arası bağlam paylaşımı |
| **Slack / GitHub / GDrive** | İlgili MCP server'ları ile mesaj gönderme, issue oluşturma, dosya paylaşma | GTM announcements, Sales notifications, Legal contracts |

**MCP Konfigürasyonu:** `mcp_local/servers.json` — n8n Settings > AI > MCP altına import edilebilir (n8n ≥1.50).

---

## 🤖 AI Çalışanları — Roller ve Hiyerarşi

`shared/agent_roles.json` dosyasında **95 benzersiz rol**, her biri için:
- `id`: Benzersiz kimlik (örn. `SR-BE`, `CPO`, `MLE-SR`)
- `title`: Görev unvanı
- `reports_to`: Kime rapor eder (hiyerarşi)
- `n`: Simüle edilen kişi sayısı (toplam ~1024)
- `persona`: Kişilik/uzmanlık tanımı (system prompt'a enjekte edilir)
- `temperature`: LLM yaratıcılık seviyesi (0.0 = deterministik, 1.0 = yaratıcı)

### Kategori Bazında Özet

| Kategori | Rol Sayısı | Toplam Kafa | Önemli Roller |
|----------|------------|-------------|---------------|
| **Founder Ofisi** | 3 | 3 | EA-001, COS-001, SCRIBE-001 |
| **C-Level** | 10 | 10 | CEO, CTO, CPO, CFO, COO, CRO, CSO, CDO, CLCO |
| **Product** | 4 | 22 | GPM, PM, APM, PO |
| **Design** | 6 | 30 | HOD, SR-DS, DS, UXR, VDS, DSYS |
| **Engineering** | 17 | 228 | VPE, DIR-ENG, EM, PR-ARC, ST-ARC, SR-BE, MID-BE, JR-BE, SR-FE, MID-FE, JR-FE, IOS, AND, RN, FULL, EMB, GAME |
| **AI/ML** | 5 | 23 | HEAD-AI, ML-ENG, MLE-SR, RESEARCH, AIPM |
| **Data** | 5 | 27 | HEAD-DATA, DE, DA, BI, ANALYTICS |
| **QA** | 6 | 32 | HEAD-QA, QA-MGR, QAA, QAM, PEN, PERF |
| **DevOps** | 5 | 27 | HEAD-INFRA, SRE, DEVOPS, DEVOPS-JR, RELEX |
| **Security** | 3 | 11 | APPSEC, NETSEC, SOC |
| **SRE** | 4 | 16 | SRE-ONCALL, OBS, INC, CHAOS |
| **GTM** | 8 | 24 | HEAD-GTM, GROWTH, CONTENT, COPY, SEO, PR, SOCIAL, VIDEO |
| **Sales** | 5 | 48 | HEAD-SALES, AE, SDR, SE, PARTNER |
| **Customer Success** | 6 | 64 | HEAD-CS, CSM, SUP-L1, SUP-L2, SUP-L3, ONB |
| **HR** | 6 | 19 | CHRO, HRBP, TALENT, REC, LND, DEI |
| **Legal** | 5 | 8 | GC, CORP-L, PRIV, IP-L, PROC |
| **Finance** | 3 | 10 | FP&A, ACC, TREAS |
| **Office** | 2 | 4 | OFFICE, EXEC-OPS |
| **Innovation** | 3 | 9 | RND, INTRA, ECO |
| **Platform** | 4 | 12 | DEVOREL, DOCS, I18N, ACCESS |
| **TOPLAM** | **95** | **~1.024** | |

Her workflow, ilgili departmanın rollerinden **2-5 ajan** örneğini oluşturur ve sıralı/paralel çalıştırır.

---

## 🛠️ Scriptler ve Araçlar

| Script | Açıklama | Kullanım |
|--------|----------|----------|
| `scripts/generate_workflows.js` | `shared/agent_roles.json` + departman tanımından 101 workflow JSON üretir | `node scripts/generate_workflows.js` |
| `scripts/import_all.js` | Tüm workflow'ları n8n REST API'ye toplu import eder | `N8N_API_KEY=xxx node scripts/import_all.js` |
| `scripts/check_workflows.js` | JSON sözdizimi + node/bağlantı tutarlılığı validasyonu | `node scripts/check_workflows.js` |
| `scripts/cli_demo.js` | LLM çağrısı **yapmadan** tüm zinciri konsolda simüle eder (demo/debug) | `node scripts/cli_demo.js "istek metni"` |
| `scripts/start.ps1` | Windows PowerShell ile n8n'i doğru env değişkenleriyle başlatır | `.\scripts\start.ps1` |

### generate_workflows.js Çıktısı
```
Generated 101 workflows.
  ai_ml                   : 5
  clevel                  : 10
  customer_success        : 5
  data                    : 4
  design                  : 5
  devops                  : 5
  engineering             : 10
  feedback                : 3
  finance                 : 3
  gtm                     : 6
  hr                      : 3
  innovation              : 3
  legal                   : 3
  office                  : 2
  orchestrator            : 2
  platform                : 4
  product                 : 7
  qa                      : 5
  sales                   : 4
  security                : 3
  self_heal               : 5
  sre                     : 4
Manifest: shared/manifest.json
```

### check_workflows.js Çıktısı (Başarılıysa)
```
Total workflows: 101
Total nodes: 1422
Total connections: 1435
Errors: 0
```

---

## 🧪 Testler

```powershell
# Workflow validasyon testi (JSON + bağlantı tutarlılığı)
node scripts\check_workflows.js

# Jest tabanlı testler (eğer eklendiyse)
npm test
```

Testler şunları doğrular:
- Tüm workflow dosyaları geçerli JSON
- Her `connection` kaynağı ve hedefi `nodes` dizisinde mevcut
- Zorunlu node'lar (Normalize Input, Critic, Write Output, Audit Log) var
- ID çakışması yok (manifest'te unique)

---

## ⚙️ Özelleştirme Rehberi

### 1. Kendi Teknoloji Stack'inizi Kullanmak
`shared/agent_roles.json` içindeki mühendislik rolleri (`SR-BE`, `SR-FE`, `MLE-SR`, vb.) `persona` ve `userPrompt` alanlarını düzenleyin. Örn.:
- `SR-BE` → Go/Rust/Java yerine Node/TypeScript persona'sı
- `SR-FE` → Vue/Svelte yerine React/TypeScript persona'sı

### 2. Yeni Departman/Rol Eklemek
1. `shared/agent_roles.json`'a yeni rol grubu ekleyin
2. `scripts/generate_workflows.js`'te `W` dizisine yeni departman tanımı ekleyin (ID aralığı çakışmamalı)
3. `node scripts/generate_workflows.js` çalıştırın
4. `node scripts/check_workflows.js` ile doğrulayın
5. `node scripts/import_all.js` ile n8n'e yükleyin

### 3. Gerçek Entegrasyonlar (Slack, Jira, Linear, Figma, GitHub, VS)
n8n'in **yerleşik node'larını** ilgili workflow'larda bağlayın:
- **Slack:** `slack` node → kanal mesajı, DM, thread
- **Jira/Linear:** `httpRequest` + API token → issue/create, transition, comment
- **Figma:** `httpRequest` + Figma REST API → frame export, comment
- **GitHub:** `github` node veya MCP → issue, PR, release, label
- **VS Code:** `executeCommand` + `code --install-extension` / workspace açma

### 4. Farklı LLM Sağlayıcıları
n8n LangChain node'ları `openai`, `anthropic`, `ollama`, `azure-openai`, `google-vertex`, `bedrock` destekler. Her agent node'unda `model` parametresini değiştirin.

### 5. Self-Heal Parametrelerini Ayarlama
Her workflow config'inde:
```javascript
critic: true,           // Quality gate aç/kapa
maxRetries: 3,          // Yeniden deneme sayısı (master: 4)
temperature: 0.2,       // Agent yaratıcılığı
```

---

## 🔒 Güvenlik Notları

> ⚠️ **KRİTİK:** Bu sistem **Execute Command** node'u ve **MCP server'ları** ile tam yerel sistem erişimi sağlar (dosya sistemi, terminal, GPU, veritabanı, ağ).
>
> - **Yalnızca güvenilir girdilerle** çalıştırın.
> - **İnternete açık deploy etmek isterseniz:**
>   - `N8N_ENCRYPTION_KEY` güçlü bir değerle ayarlayın
>   - n8n UI için **API Key authentication** zorunlu kılın (`N8N_USER_MANAGEMENT_DISABLED=false`)
>   - Webhook endpoint'lerinin önüne **reverse proxy** (nginx/Traefik) + **rate limiter** koyun
>   - `N8N_BLOCK_ENV_ACCESS_IN_NODE=true` ile env değişkenlerine erişimi kısıtlayın (ancak bu MCP'leri bozabilir)
>   - Ağ seviyesinde **firewall** ile sadece gerekli portları açın
> - **Credentials** klasörü asla commit edilmemeli (`.gitignore` kontrol edin)

---

## 📂 İlk Bakılacak Dosyalar (Yeni Başlayanlar İçin)

1. **`shared/agent_roles.json`** → Tüm 1024 AI çalışan rolü, persona, hiyerarşi
2. **`ai-company-n8n-v2/orchestrator/00_master.json`** → Ana komuta merkezi workflow
3. **`ai-company-n8n-v2/examples/example_request.json`** → Test için örnek kurucu isteği
4. **`ai-company-n8n-v2/scripts/generate_workflows.js`** → Workflow üretici mantığı
5. **`ai-company-n8n-v2/mcp_local/servers.json`** → Lokal araç (MCP) konfigürasyonu
6. **`ai-company-n8n-v2/shared/js_snippets.js`** → Paylaşılan JS yardımcıları

---

## 🗺️ Yol Haritası / Geliştirme Önerileri

- [ ] **Multi-tenant**: Birden fazla kurucu/şirket izolasyonu
- [ ] **Web UI**: n8n UI'sından bağımsız bir founder dashboard'u
- [ ] **Vector Memory**: `server-memory` yerine pgvector/Chroma tabanlı semantik hafıza
- [ ] **Human-in-the-loop**: Critic REDDEDİNCE Slack/Email ile insan onayı bekleme
- [ ] **Cost Dashboard**: Token/GPU/$ maliyetleri gerçek zamanlı Grafana panosu
- [ ] **Plugin Marketplace**: Üçüncü parti departman/rol paketleri
- [ ] **Kubernetes Operator**: n8n + workflow'ları K8s'de yönetim
- [ ] **Telemetry/Observability**: OpenTelemetry export (traces, metrics, logs)

---

## 🤝 Katkıda Bulunma

1. Fork edin
2. Feature branch oluşturun: `git checkout -b feature/amazing-feature`
3. Değişikliklerinizi yapın ve `node scripts/check_workflows.js` geçtiğinden emin olun
4. Commit edin: `git commit -m 'feat: amazing feature'`
5. Push edin: `git push origin feature/amazing-feature`
6. Pull Request açın

**Kod standartları:**
- Node.js 18+ (ESM yok, CommonJS)
- 2 space indent, single quotes, trailing commas
- Türkçe yorumlar ve string'ler
- Her yeni workflow için `critic: true` (istisnalar belgelendirilmeli)

---

## 📄 Lisans

MIT License — Serbest kullanım, değiştirme, dağıtım. Detaylar için `LICENSE` dosyasına bakın.

---

## 🙏 Teşekkürler

- [n8n](https://n8n.io/) — Mükemmel workflow otomasyon platformu
- [LangChain](https://langchain.com/) — LLM orkestrasyonu
- [Model Context Protocol](https://modelcontextprotocol.io/) — Lokal araç standartlaştırması
- [shadcn/ui](https://ui.shadcn.com/) — Referans frontend component kütüphanesi
- Tüm açık kaynak topluluğuna

---

## 📞 İletişim / Destek

- **GitHub Issues:** [Bug raporu / Özellik isteği](https://github.com/oomerevren/aidevelopecomp/issues)
- **Discussions:** [Sorular / Tartışmalar](https://github.com/oomerevren/aidevelopecomp/discussions)

---

> **MEGACORP AI** — *Kurucu emirlerinizde. 1000+ AI çalışan, 101 workflow, sıfır manuel müdahale.* 🏢🚀

**Star ⭐ if you find this useful!**