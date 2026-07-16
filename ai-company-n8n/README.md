# 🚀 AI-Native 100 Kişilik Şirket — n8n Orchestrator

> Kurucu olarak **tek bir mesaj** gönderirsin. Bu n8n workflow'u, 100 kişilik
> tamamı **yapay zekâ çalışanlardan** oluşan bir teknoloji şirketinin tamamını
> o mesajın üstünde çalıştırır. İstek netleştirilir → C-Level onayından geçer
> → Ürün/Tasarım/Mühendislik/QA/DevOps/Pazarlama/Satış/CS/HR zincirinden geçer
> → Canlıya alınır. Sonunda tam rapor döner.

Bu repo, senin tabloda tanımladığın organizasyon şemasının ve Agile iş akışının
**birebir n8n'e uygulanmış halidir**. Her rol bir **AI Agent node** olarak
modellenmiştir; her departman ayrı bir **sub-workflow** olarak çalışır.

---

## 📁 Proje Yapısı

```
ai-company-n8n/
├── workflows/                         # n8n workflow JSON'ları (import edilebilir)
│   ├── 00_main_orchestrator.json      # 🚀 Kurucu webhook'u + tüm zincirin orkestrasyonu
│   ├── 01_clevel_review.json          # 🏛️ CEO / CTO / CPO / CFO onay zinciri
│   ├── 02_product_design.json         # 🎨 Head of Product + PM + Researcher + Designer
│   ├── 03_engineering.json            # 💻 VPE + EM + Architect + BE/FE/Mobile/Devs + Data
│   ├── 04_qa.json                     # 🧪 QA Lead + Automation + Manual
│   ├── 05_devops_security.json        # 🚢 Security + DevOps (Canary deploy)
│   ├── 06_marketing_sales.json        # 📣 CMO + Growth + Content + Sales + Partnerships
│   ├── 07_customer_success.json       # 💚 Head of CS + CSM + Support
│   └── 08_hr_ops.json                 # 👥 HR Director + Recruiter + Office Manager
├── agents/
│   ├── company_roster.json            # Tüm roller, raporlama zinciri, KPI'lar
│   └── system_prompts.json            # 100 rol için ayrı ayrı system prompt
├── mcp/
│   └── mcp_servers.example.json       # Opsiyonel MCP sunucuları (GitHub, Linear, Slack, Postgres, ...)
├── credentials/
│   └── openai.example.env
├── scripts/
│   ├── start_n8n.sh                   # n8n'i başlatır
│   ├── import_workflows.js            # Tüm workflow'ları n8n REST API ile import eder
│   └── cli_demo.js                    # Zinciri CLI'da simüle eder (LLM çağırmaz)
├── examples/
│   ├── example_request.json           # Örnek kurucu mesajı (AI özetleme özelliği)
│   └── curl_test.sh                   # Webhook'a test isteği gönderir
└── README.md
```

---

## 🏢 Organizasyon Şeması ve Raporlama Zinciri

| Departman | Kişi | Rapor Eder |
|---|---|---|
| Yönetim (C-Level) | 4 | Founder / Board |
| Ürün & Tasarım | 12 | CPO |
| Mühendislik & Yazılım | 50 | CTO / VPE |
| Kalite Güvence (QA) | 8 | VPE |
| Pazarlama & Satış | 12 | CMO / CEO |
| Müşteri İlişkileri | 10 | COO / Head of CS |
| İK & Operasyon | 4 | CEO / CFO |
| **TOPLAM** | **100** | — |

---

## 🔄 İş Akışı (Tam olarak senin tarif ettiğin gibi)

```
Founder mesajı
  │
  ▼
[00] 🚀 Kurucu Asistan  →  Netleştir / Brief'e dönüştür
  │     └─► Eğer bilgi eksikse → Kurucuya netleştirme soruları döndür (202 Accepted)
  │
  ▼
[01] 🏛️ C-Level Review
  │     • CEO → strateji
  │     • CTO → teknik fizibilite & süre tahmini
  │     • CPO → ürün roadmap uyumu
  │     • CFO → bütçe/ROI
  │     └─► Konsensüs: APPROVED / REJECTED / REVISION_REQUESTED
  │
  ▼ (onaylandıysa)
[02] 🎨 Product & Design
  │     • Head of Product → squad ataması, RICE skoru
  │     • Product Manager → PRD, user story'ler, Jira taslakları
  │     • User Researcher → araştırma planı
  │     • UI/UX Designer → wireframe + high-fidelity Figma spec + ASCII prototip
  │
  ▼
[03] 💻 Engineering
  │     • VP of Engineering → sprint plan, DoD
  │     • Software Architect → sistem tasarımı, API sözleşmesi, data modeli
  │     • Engineering Manager → task dağılımı, story point
  │     • Senior BE / Mid BE / Junior BE  → TypeScript kod + test (Node.js/PostgreSQL/Redis)
  │     • Senior FE / Mid+Jr FE          → React + Tailwind + shadcn/ui kod
  │     • Mobile (iOS/Android)           → React Native ekran kod
  │     • Data Engineer                  → tracking planı, ETL şeması
  │
  ▼
[04] 🧪 QA
  │     • QA Lead → test stratejisi, exit criteria
  │     • QA Automation → Playwright/Jest test kodları
  │     • Manual QA → test case'ler, exploratory charter, bug şablonu
  │
  ▼
[05] 🚢 DevOps & Security
  │     • Security → OWASP denetimi, bulgu listesi
  │     • DevOps → CI pipeline, Terraform, canary deploy planı, monitoring, rollback
  │
  ▼
[06] 📣 Marketing & Sales
  │     • CMO → GTM stratejisi, bütçe
  │     • Growth → Google/Meta/LinkedIn kampanya planı
  │     • Content/SEO → blog + sosyal + PR + email
  │     • Sales → pitch, pricing, objection handling, cold outreach
  │     • Partnerships → iş birlikleri, entegrasyon roadmap'i
  │
  ▼
[07] 💚 Customer Success
  │     • Head of CS → retention stratejisi, churn erken uyarı
  │     • CSM → müşteri e-posta şablonları, onboarding checklist, QBR ajandası
  │     • Support → help-center, FAQ, runbook, ticket taxonomy
  │
  ▼
[08] 👥 HR & Ops
  │     • HR → iç iletişim, eğitim, kutlama
  │     • Recruiter → yeni açık roller, JD, mülakat pipeline'ı
  │     • Office Manager → operasyon, lansman kutlaması
  │
  ▼
✅ Final Rapor (Founder'a döner)
```

---

## ⚡ Hızlı Başlangıç

### 1. Kurulum (zaten yapıldı)

```bash
cd ai-company-n8n
npm install      # n8n'i local'e yükler (zaten kurulu geldiyse atla)
```

### 2. n8n'i başlat

```bash
npm run start
```

Şu adresten erişebilirsin: **http://127.0.0.1:5678**

İlk açılışta senden bir sahip hesabı oluşturmanı isteyecek.

### 3. OpenAI API key ekle

UI'da: **Settings → Credentials → New Credential → OpenAI API** seçip anahtarını yapıştır.
İstersen Anthropic/Gemini/OpenRouter/Local Ollama da kullanabilirsin; sadece her
Agent node'unda modeli değiştirmen yeterli.

### 4. Workflow'ları içe aktar

Seçenek A — UI'dan tek tek:
`workflows/` klasöründeki 9 JSON dosyasını sırayla **Workflows → Import from File** ile yükle.

Seçenek B — Script ile (API key ile):
```bash
export N8N_API_KEY=senin-api-keyin
npm run import
```

### 5. Ana workflow'u aktif et

`00 🚀 AI Company - Founder Orchestrator` workflow'unu aç ve sağ üstten **Active**
konumuna getir. Bu, `/webhook/founder-message` endpoint'ini dinlemeye başlar.

### 6. Kurucu mesajını gönder

```bash
bash examples/curl_test.sh
```

ya da doğrudan:

```bash
curl -X POST http://127.0.0.1:5678/webhook/founder-message \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Uygulamaya AI destekli otomotik özetleme özelliği eklemek istiyorum. Kullanıcı herhangi bir metin seçip Özetle butonuna bastığında kısa ve detaylı iki versiyon üretilsin.",
    "context": "yeni ozellik",
    "priority": "high"
  }'
```

Hızlı demo (LLM çağırmadan tüm zincirin akışını görmek için):
```bash
npm run demo
```

---

## 🔁 Webhook Yanıt Davranışları

| Durum | HTTP | Açıklama |
|---|---|---|
| Mesaj boş/kısa | 400 | Minimum 20 karakter uyarısı |
| Ek bilgi gerekiyor | 202 | `clarification_required` — sorular döner |
| C-Level reddetti | 200 | `rejected` + gerekçeler |
| Revizyon istendi | 202 | `revision_requested` + revizyon listesi |
| Tüm zincir tamamlandı | 200 | `launched` + her departmanın tam çıktısı |

Bu akış **tam olarak senin altın kuralına** uygun: kurucu hiçbir zaman doğrudan
yazılımcıya atlamaz. Talep önce C-Level filtresinden geçer, sonra PM/Designer
evreleri atlanmadan kodlamaya gelinir.

---

## 🤖 AI Çalışan Kişilikleri

Tüm rollerin **system prompt**'ları `agents/system_prompts.json` dosyasında
tek tek tanımlı. Her rolün:
- Konuşma tonu (CEO kararlı, QA titiz, Content yaratıcı, vb.)
- Sıcaklık (temperature: C-Level 0.2, İçerik 0.7, QA 0.0)
- Çıktı formatı (JSON şeması)

Bu dosyayı düzenleyerek her çalışanın "karakterini" istediğin gibi
özelleştirebilirsin. Örneğin daha "hacker-kültürlü" bir takım istiyorsan
`senior_be` promptunu güncelleyebilirsin.

---

## 🔧 MCP ve Araç Entegrasyonları

`mcp/mcp_servers.example.json` içinde hazır MCP sunucu tanımları var:

| Araç | Ne sağlar? |
|---|---|
| `@modelcontextprotocol/server-github` | Kod PR'larını açma, review, merge |
| `@modelcontextprotocol/server-linear` | Jira/Linear'a otomatik ticket açma |
| `@modelcontextprotocol/server-postgres` | Canlı DB sorgulama, migration |
| `@modelcontextprotocol/server-slack` | Takım içi bildirim, kanala mesaj |
| `@modelcontextprotocol/server-gdrive` | Doküman/PRD depolama |
| `@modelcontextprotocol/server-puppeteer` | Web scraping, rakip inceleme |
| `@modelcontextprotocol/server-filesystem` | Kod dosyalarını doğrudan okuma/yazma |

n8n v1.50+ sürümünde **Settings → AI → MCP** bölümünden bu JSON'ı vererek
tüm araçları aktive edebilirsin. Bu araçlar eklendiğinde AI çalışanlar artık
sadece "plan yapmakla" kalmaz, gerçekten **kod yazar, repo'ya push'lar,
Linear'a ticket açar, Slack'te haber verir** hale gelir.

Ek n8n node bağlantıları önerebileceğim entegrasyonlar:
- **Figma API** — Designer otomatik Figma dosyası oluştursun
- **GitHub/GitLab node** — Senior BE/FE kod commit'lesin
- **Jira/Linear node** — Jira ticket'ları açılsın
- **Slack/Teams node** — Her onay sonrası kanala haber verilsin
- **Stripe node** — Fiyatlandırma sonrası product/catalog güncellensin
- **Notion node** — PRD otomatik Notion sayfasına yazılsın
- **Google Docs/Drive** — Basın bülteni, doküman olarak depolansın

Bu node'ları ilgili workflow'larda Agent'in "Tool" kısmına bağlayarak
çalışanlara gerçek dünya yetenekleri kazandırabilirsin.

---

## 🧪 Squad Modeli

Mühendislik departmanı, senin tarif ettiğin **Squad (Müfreze) Modeli**'ne göre
organize olacak şekilde Head of Product atama yapıyor:

- `AI_Squad` — AI/ML ve özetleme gibi özellikler
- `Payments_Squad` — Ödeme sistemleri
- `Core_Squad` — Çekirdek ürün özellikleri
- `Growth_Squad` — Büyüme ve viral özellikler
- `Mobile_Squad` — Native mobil

Atama, `02_product_design.json` içindeki Head of Product node'unda dinamik
olarak gerçekleşir. Her squad:
- 1 PM
- 1 UI/UX Designer
- 3 Backend (1 Senior + 2 Mid/Jr)
- 2 Frontend
- 1 QA Automation

şeklinde otomatik dengelenir.

---

## 📊 Neleri Özelleştirebilirsin?

1. **Şirket adı / marka:** System prompt'ların her yerinde "şirketin CEO'susun"
   diye geçiyor; kendi marka adını ekleyebilirsin.
2. **Tech stack:** Architect prompt'unda varsayılan `TypeScript + React + Node.js +
   PostgreSQL + Redis + AWS` yazıyor; kendi stack'inle değiştir.
3. **Bütçe:** CFO prompt'unda rakamlar otomatik hesaplanıyor. Sabit bütçe tavanı
   verebilirsin.
4. **Roller:** Yeni rol eklemek/çıkarmak için `agents/company_roster.json`
   ve ilgili workflow'a bir Agent node eklemen yeterli.
5. **Dil:** Tüm prompt'lar Türkçe. İngilizce/Almanca vb. çevirmek için
   system prompt'ların sonuna "Answer in English" vb. ekleyebilirsin.

---

## ⚠️ Altın Kural Hatırlatması

Sistem, kurucunun **adım 6'ya atlayıp doğrudan yazılımcıya "bunu yap" demesini**
mimari olarak engeller. Orchestrator içindeki akışta hiçbir yol
`CEO → CTO → CPO → CFO → Head of Product → PM → Designer → EM → Architect`
zincirini atlayarak Developer'lara ulaşmaz.
Böylece "tasarım olmaz, test edilmez, DB planlanmaz, sistem çöker" riski
ortadan kalkar.

---

## 🧩 Bir Sonraki Adımlar (öneriler)

1. n8n başlatıldıktan sonra her departman workflow'una **Wait node** ekleyerek
   onay aralarında insan müdahalesi (ör. CTO onayı manuel verilsin)
   koyabilirsin.
2. Slack'e bildirim bağla; her aşamada #company-ai kanalına mesaj gitsin.
3. Tüm isteklere bir `request_id` ile durum takibi yapacak bir
   **Postgres / Airtable node** ekle (CRM/iş takibi).
4. Production'da rate-limit ve auth için n8n'in API key auth'unu aç
   (`X-N8N-API-KEY`).
5. LangFuse / LangSmith bağla — AI çalışanların çıktı kalitesini izle,
   maliyetleri ve latency'leri takip et.

İyi çalışmalar! 🚀
