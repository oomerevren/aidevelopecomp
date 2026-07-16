"""
MEGACORP-AI OS — Agent Library
"""
import json
from llm import sys_user
from db import mem_get, dept_get, project_get

# ---- System prompts ----
PLANNER_SYS = """Sen MEGACORP AI OS'un Master Planner ajanisin.
Kurucunun hedefini alir, bunu birbirine bagli gorevler agina (task graph) donusturursun.
Her gorev bir tip (type) sahibi olur ve onceki gorevlere bagimliliklari belirtilir.

GOREV TIPLERI sunlardandir (type alani tam olarak bunlardan biri olmalidir):
- architecture   : sistem mimarisi, teknoloji secimi
- database       : veritabani semasi, migration
- backend        : sunucu/API kodu
- frontend       : web UI kodu
- mobile         : iOS/React Native kodu
- ui             : tasarim / arayuz
- security       : guvenlik denetimi
- test           : unit/e2e/manual test
- deployment     : CI/CD, canary deploy
- qa             : QA / kalite kontrol
- docs           : dokumantasyon
- content        : pazarlama icerigi / PR
- legal          : KVKK, sozlesme
- pricing        : fiyatlandirma modeli
- devops         : infra/monitoring

KURALLAR:
1. "architecture" ve "ui" once gelir; backend/frontend/mobile bunlara bagimli olur.
2. Her gorevin mutlaka en az 1 bagimliligi olabilir; "architecture" ve "ui" genelde [] bagimlidir.
3. Kod gorevleri (backend/frontend/mobile) "test" gorevine, test "deployment"a baglanir.
4. JSON disinda hicbir sey yazma.
"""

PLANNER_USER_TPL = """Kurucu hedefi:
\"\"\"{goal}\"\"\"

Teknoloji stack (global memory'den): {stack}

Lutfen gorev agini uret. Cikti YAPISI (JSON):
{{
  "goal": "ozet",
  "tasks": [
    {{"id":"T1","type":"architecture","title":"...","depends_on":[]}},
    {{"id":"T2","type":"database","title":"...","depends_on":["T1"]}},
    ...
  ]
}}
En az 8, en fazla 20 gorev olsun. Her seyi dusun: guvenlik, test, deploy, docs, pricing."""

ROUTER_SYS = """Sen MEGACORP AI OS Dynamic Router ajanisin.
Gorevi tipine gore en uygun departmana ve modele yonlendirirsin.
Cevap SADECE JSON: {"department": "...", "task_type_model": "...", "parallel": true|false, "parallel_agents": 1-4}
- Kod gorevleri (backend/frontend/mobile/database): department=engineering, parallel=true, 3-4 paralel ajan.
- Tasarim (ui): department=design, parallel=true, 3 ajan.
- Mimari (architecture): department=engineering, parallel=true, 4 ajan.
- Guvenlik: department=security, parallel=false.
- Test/QA: department=qa, parallel=true, 2-3 ajan.
- Deployment/devops: department=devops, parallel=false.
- Docs: department=customer_success, parallel=false.
- Content: department=gtm, parallel=true, 2 ajan.
- Legal: department=legal, parallel=false.
- Pricing: department=finance, parallel=false.
"""

CRITIC_SYS = """Sen Principal Staff Engineer seviyesinde bir Critic/Kalite Denetleyicisin.
Uretilen kodu veya ciktayi acimasizca elestir. Asagidaki boyutlarin her birine 0-10 puan ver:
  - correctness : dogru calisir mi?
  - performance : hiz/verim
  - security    : SQLi/XSS/auth/aciklar
  - maintainability : temizlik, tip kullanimi, test
  - scalability : yuksek trafige dayanir mi?
  - simplicity  : gereksiz karmasa yok mu?
Ayrica toplam_skor (0-100) ve approved (boolean) don. Engelle-yici sorunlar (blocking issues) ve
kucuk oneriler listele, FIX icin net talimat yaz.
SADECE JSON:
{ "approved":bool, "scores":{"correctness":0,"performance":0,"security":0,"maintainability":0,"scalability":0,"simplicity":0}, "total_score":0, "blocking_issues":[], "minor_suggestions":[], "fix_instructions":"..." }."""

CONSENSUS_SYS = """Sen MEGACORP Consensus Engine'sin. Paralel calisan birden fazla ajanin cozumlerini
degerlendirir, en iyisini secersin. Degerlendirme kriterleri:
  1. Dogruluk / Calisirlik
  2. Performans
  3. Guvenlik
  4. Bakim kolayligi
  5. Olceklenebilirlik
  6. Kod sadeligi
SADECE JSON:
{ "winner": "Agent_X", "winner_index": 0, "total_score": 0, "scores": [{"name":"Agent_A","total":0,"per_dim":{}}...], "reason": "..." }."""

SELFHEAL_CLASSIFY_SYS = """Sen hata siniflandiricisiyin. Derleme/test stderr logunu alir, hatanin tipini tespit edersin.
Hata siniflari: syntax, type_error, dependency, api_contract, database_migration, security, logic, network, config.
JSON: { "error_class": "...", "location": "dosya:satir", "root_cause": "...", "suggested_fix": "..." }."""

FIX_GEN_SYS = """Sen Fix Generator ajaniysin. Hatanin sinifini, konumunu ve mevcut kodu bilirsin.
Minimum degisiklikle (invasive olmayan) yamayi uret.
JSON: { "patches": [ { "file": "...", "old_snippet": "...", "new_snippet": "..." } ], "explanation": "..." }."""

# ---------- Wrappers ---------
def planner_agent(goal, stack=None, project_id=None):
    if stack is None: stack = mem_get("company.stack", {})
    resp, meta = sys_user(PLANNER_SYS, PLANNER_USER_TPL.format(goal=goal, stack=stack),
                          task_type="planner", temperature=0.2, max_tokens=2500, project_id=project_id)
    return resp, meta

def router_agent(task_type, title, project_id=None):
    user = f"Gorev tipi: {task_type}\nGorev basligi: {title}\nHangi departmana kac paralel ajanla yonlendireyim? JSON don."
    resp, meta = sys_user(ROUTER_SYS, user, task_type="planner", temperature=0, max_tokens=500, project_id=project_id)
    return resp, meta

def critic_agent(artifact, kind="code", project_id=None, task_id=None):
    sys_t = CRITIC_SYS
    user_t = f"Cikti Turu: {kind}\n--- CIKTI ---\n{artifact}\n---\nEleştir ve puanla."
    resp, meta = sys_user(sys_t, user_t, task_type="critic", temperature=0, max_tokens=2000, project_id=project_id, task_id=task_id)
    return resp, meta

def consensus_agent(solutions, problem, project_id=None, task_id=None):
    sys_t = CONSENSUS_SYS
    sols_fmt = ""
    for i, s in enumerate(solutions):
        sols_fmt += f"\n\n=== Agent_{chr(65+i)} ({s.get('agent_id','?')}) ===\n{json.dumps(s.get('output',s), ensure_ascii=False)[:6000]}\n"
    user_t = f"Sorun/Task: {problem}\n\nParalel cozumler:{sols_fmt}\n\nEn iyi cozumu sec ve skorlandir."
    resp, meta = sys_user(sys_t, user_t, task_type="consensus", temperature=0, max_tokens=2500, project_id=project_id, task_id=task_id)
    return resp, meta

def error_classifier(stderr, project_id=None, task_id=None):
    sys_t = SELFHEAL_CLASSIFY_SYS
    user_t = f"STDERR LOG (ilk 4000 karakter):\n---\n{str(stderr)[:4000]}\n---\nSiniflandir."
    resp, meta = sys_user(sys_t, user_t, task_type="classification", temperature=0, max_tokens=1000, project_id=project_id, task_id=task_id)
    return resp, meta

def fix_generator(error_info, files_context, project_id=None, task_id=None):
    sys_t = FIX_GEN_SYS
    user_t = f"Hata Bilgisi: {json.dumps(error_info, ensure_ascii=False)}\n\nIlgili Dosyalar:\n{json.dumps(files_context, ensure_ascii=False)[:6000]}\n\nYamayi uret (minimal, temiz)."
    resp, meta = sys_user(sys_t, user_t, task_type="general_dev", temperature=0.1, max_tokens=2500, project_id=project_id, task_id=task_id)
    return resp, meta

def worker_agent(task_type, role_desc, user_prompt, parallel_idx=None, project_id=None, task_id=None):
    """Herhangi bir departman gorevini calistiran jenerik isci ajan."""
    role_type_map = {
        "architecture": ("architecture", 0.1),
        "database":     ("general_dev", 0.1),
        "backend":      ("general_dev", 0.2),
        "frontend":     ("general_dev", 0.2),
        "mobile":       ("general_dev", 0.2),
        "ui":           ("general_dev", 0.4),
        "security":     ("critic", 0),
        "test":         ("general_dev", 0),
        "deployment":   ("general_dev", 0),
        "qa":           ("critic", 0),
        "docs":         ("docs", 0.2),
        "content":      ("docs", 0.7),
        "legal":        ("critic", 0),
        "pricing":      ("critic", 0),
        "devops":       ("general_dev", 0),
    }
    llm_task, temp = role_type_map.get(task_type, ("general_dev", 0.2))
    sys_t = f"""Sen MEGACORP AI OS calisan ajanisin. Gorev tipin: {task_type}. Rol tanimin: {role_desc}.
Teknoloji stack: Typescript/React/Node/PostgreSQL/Redis/AWS (aksi belirtilmedikce).
- Uretim kalitesinde, temiz, guvenli, test edilebilir kod/dokuman uret.
- Kod icin: dosya yollari ve tam icerik uret.
- JSON Cevabi:
{{
  "files": [ {{ "path":"src/...", "language":"typescript|tsx|sql|yaml|md", "content":"..." }} ],
  "notes": "...",
  "commands_to_run": [ "npm test", "tsc --noEmit" ]
}}"""
    uid = f"agent_{parallel_idx}" if parallel_idx is not None else "agent"
    user_t = f"{user_prompt}\n\nCevabini JSON olarak ver."
    resp, meta = sys_user(sys_t, user_t, task_type=llm_task, temperature=temp, max_tokens=5000, project_id=project_id, task_id=task_id)
    resp["agent_id"] = uid
    return resp, meta

ROLE_DESCRIPTIONS = {
    "architecture": "Senior Principal Software Architect. Scale-first, event-driven thinking.",
    "database": "Senior Database Engineer. PostgreSQL, Redis, migration, indexing.",
    "backend": "Senior Backend Engineer. Node.js/TypeScript, REST/GraphQL, clean architecture.",
    "frontend": "Senior Frontend Engineer. React 18, Tailwind, shadcn/ui, a11y, perf.",
    "mobile": "Senior Mobile Engineer. React Native, iOS/Android native köprüler.",
    "ui": "Senior Product Designer. Kullanıcı deneyimi, bilgi mimarisi, görsel tasarım.",
    "security": "Senior AppSec Engineer. OWASP Top 10, threat modeling.",
    "test": "Senior QA Automation. Playwright/Jest, coverage, edge cases.",
    "deployment": "Senior DevOps. Canary deploy, rollback, monitoring.",
    "qa": "QA Lead. Test stratejisi, exit criteria.",
    "docs": "Senior Technical Writer. Clear, complete, API docs.",
    "content": "Senior Content Marketer. SEO, story-telling, dönüşüm odaklı.",
    "legal": "Senior Privacy Counsel. KVKK/GDPR compliance.",
    "pricing": "Senior FP&A Analyst. Paketleme, fiyat psikolojisi.",
    "devops": "Senior SRE. Terraform, Kubernetes, CI/CD.",
}
