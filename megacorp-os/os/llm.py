"""
MEGACORP-AI OS — Multi-account OpenRouter LLM client w/ smart routing, failover, token accounting.
4 account kullanir (openrouter_acct1..4). Gunluk limit asiminda otomatik diger hesaba gecer.
Hata/rate-limit durumunda retry + exponential backoff.
"""
import os, json, time, re, uuid, urllib.request, urllib.error
from db import mem_get, model_log, model_usage_today, audit

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
LOCAL_OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434/api/chat")
LOCAL_MODEL = os.environ.get("LOCAL_MODEL", "llama3.1")
ACCOUNTS = {}
for i in range(1,5):
    k = os.environ.get(f"OPENROUTER_API_KEY_{i}") or os.environ.get("OPENROUTER_API_KEY")
    if k: ACCOUNTS[f"openrouter_acct{i}"] = k

# Local Ollama varsa "local" hesabini ekle
def _ollama_available():
    try:
        import urllib.request
        req = urllib.request.Request(LOCAL_OLLAMA_URL.replace("/api/chat","/api/tags"), method="GET")
        with urllib.request.urlopen(req, timeout=2) as r:
            return r.status == 200
    except: return False
if _ollama_available():
    ACCOUNTS["local_ollama"] = "ollama"
    print("[llm] Local Ollama detected → added as fallback account")

# Hiç hesap yoksa (OpenRouter keyleri yok + Ollama yoksa) "mock" hesabı ekle
# — bu sadece JSON şablonu döndürür; sistemin çalıştığını görmek ve UI testi için.
# Gerçek LLM çıktısı için OPENROUTER_API_KEY_1..4 veya OLLAMA kurun.
if not ACCOUNTS:
    ACCOUNTS["mock_stub"] = "stub"
    print("[llm] ⚠️ Hiç LLM hesabı bulunamadı (OPENROUTER_API_KEY yok, Ollama yok). Mock stub aktif. Gerçek çıktı için env ayarlayın.")

def pick_account(task_type: str):
    """Rota tablosuna gore model ve hesap secer; limit asimli hesaplari atlar."""
    routing = mem_get("model.routing") or {}
    models  = mem_get("openrouter.models") or {}
    limits  = mem_get("model.daily_limits") or {}
    limits["local_ollama"] = 9999.0  # sinirsiz
    rule = routing.get(task_type) or routing.get("general_dev")
    if not rule:
        rule = {"model":"mistral-large","accounts":["openrouter_acct1"]}
    model_code = rule["model"]
    model_id = models.get(model_code, "mistralai/mistral-large-2411")
    candidates = list(rule["accounts"])
    if "local_ollama" in ACCOUNTS: candidates.append("local_ollama")
    if "mock_stub" in ACCOUNTS: candidates.append("mock_stub")
    for acct in candidates:
        if acct not in ACCOUNTS: continue
        if acct == "local_ollama":
            return acct, LOCAL_MODEL, model_code
        used = model_usage_today(acct)
        limit = limits.get(acct, 10.0)
        if used['cost'] < limit * 0.95:
            return acct, model_id, model_code
    # Fallback: local
    if "local_ollama" in ACCOUNTS: return "local_ollama", LOCAL_MODEL, model_code
    if "mock_stub" in ACCOUNTS: return "mock_stub", "mock-stub", model_code
    raise RuntimeError("Tum OpenRouter hesaplarinin gunluk limiti dolu!")

def estimate_cost(model_id, tin, tout):
    # kabaca USD/1M token — guncel 2025 rakamlari (yaklasik)
    prices = {
        "mistralai/mistral-large-2411": (2.0, 6.0),
        "mistralai/codestral-2501":     (0.3, 0.9),
        "mistralai/devstral-small":    (0.1, 0.3),
    }
    pi, po = prices.get(model_id, (1.0, 3.0))
    return (tin/1_000_000)*pi + (tout/1_000_000)*po

def _clean_json(s):
    if not isinstance(s,str): return s
    t = s.strip()
    # strip markdown fences
    t = re.sub(r"^```(?:json)?\s*","",t,flags=re.I)
    t = re.sub(r"\s*```$","",t)
    # Try extract first {...}
    m = re.search(r"\{.*\}",t,flags=re.S)
    if m: t = m.group(0)
    return t

def _inject_memory_context(messages, project_id=None, task_id=None, user_query=None):
    """Vektor DB'den ilgili hafiza parcalarini bulup system prompt'a ekle."""
    try:
        import vectordb
        # En son user message'i query olarak kullan
        query = user_query or next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        if not query or len(query) < 5:
            return messages
        where = None
        if project_id:
            where = {"project_id": project_id}
        ctx = vectordb.recall(query, top_k=4, where=where, min_score=0.25)
        if not ctx:
            return messages
        ctx_block = "\n## Relevant Long-Term Memory (RAG)\n"
        for i, c in enumerate(ctx, 1):
            meta = c.get("metadata") or {}
            scope = meta.get("scope", "?")
            ctx_block += f"[{i}] ({scope}, score={c['score']:.2f}) {c['text'][:800]}\n"
        # System prompt'a ekle
        new_msgs = list(messages)
        inserted = False
        for i, m in enumerate(new_msgs):
            if m["role"] == "system":
                new_msgs[i] = dict(m, content=m["content"] + "\n" + ctx_block)
                inserted = True; break
        if not inserted:
            new_msgs.insert(0, {"role": "system", "content": ctx_block.strip()})
        return new_msgs
    except Exception:
        return messages

def chat(messages, task_type="general_dev", temperature=0.2, max_tokens=4000,
         response_json=True, project_id=None, task_id=None, use_memory=True):
    """
    Mesaj listesi gonderir, JSON cevap bekler.
    Failover ile 4 deneme yapar. use_memory=True ise vektor hafizadan ilgili
    baglam otomatik olarak system prompt'a enjekte edilir (RAG).
    """
    if use_memory:
        messages = _inject_memory_context(messages, project_id=project_id, task_id=task_id)
    last_err = None
    for attempt in range(4):
        acct, model_id, model_code = pick_account(task_type)
        # Local Ollama call
        if acct == "local_ollama":
            body = {"model": model_id, "messages": messages, "stream": False, "options": {"temperature": temperature, "num_predict": max_tokens}, "format": "json" if response_json else None}
            data = json.dumps({k:v for k,v in body.items() if v is not None}).encode()
            req = urllib.request.Request(LOCAL_OLLAMA_URL, data=data, method="POST", headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req, timeout=300) as resp:
                obj = json.loads(resp.read().decode())
            content = obj["message"]["content"]
            tin = sum(len(m["content"])//4 for m in messages); tout = len(content)//4
            cost = 0.0
            model_log(acct, model_id, tin, tout, cost)
            audit(project_id, task_id, "llm","call",{"model":model_id,"account":acct,"local":True})
            if response_json:
                cleaned = _clean_json(content)
                try: return json.loads(cleaned), {"model":model_id,"account":acct,"cost":0,"local":True}
                except json.JSONDecodeError as e:
                    last_err = f"ollama JSON parse: {e}; raw[:300]={cleaned[:300]}"
                    continue
            return content, {"model":model_id,"account":acct,"cost":0,"local":True}
        # Mock stub — deterministic placeholder responses for smoke testing
        if acct == "mock_stub":
            # Produce minimal plausible JSON matching common shapes
            if task_type == "planner":
                content = json.dumps({"goal":messages[-1]["content"][:60],"tasks":[{"id":"T1","type":"architecture","title":"Sistem mimarisi tasarla","depends_on":[]},{"id":"T2","type":"database","title":"Veritabani semasi","depends_on":["T1"]},{"id":"T3","type":"backend","title":"Backend API gelistir","depends_on":["T2"]},{"id":"T4","type":"frontend","title":"Frontend UI gelistir","depends_on":["T1"]},{"id":"T5","type":"test","title":"Testler","depends_on":["T3","T4"]},{"id":"T6","type":"deployment","title":"Canliya al","depends_on":["T5"]}]})
            elif task_type == "critic":
                content = json.dumps({"approved":True,"scores":{"correctness":8,"performance":7,"security":8,"maintainability":7,"scalability":7,"simplicity":7},"total_score":78,"blocking_issues":[],"minor_suggestions":["daha fazla test eklenebilir"],"fix_instructions":""})
            elif task_type == "consensus":
                content = json.dumps({"winner":"Agent_A","winner_index":0,"total_score":85,"scores":[],"reason":"tek cozum (mock)"})
            elif task_type == "classification":
                content = json.dumps({"error_class":"syntax","location":"mock","root_cause":"yok","suggested_fix":""})
            else:
                content = json.dumps({"files":[{"path":"src/hello.ts","language":"typescript","content":"export function hello(name: string): string { return `Hello, ${name}!`; }\\n"}],"notes":"mock output","commands_to_run":[]})
            model_log(acct,"mock-stub",100,100,0.0)
            if response_json:
                return json.loads(content), {"model":"mock-stub","account":acct,"cost":0,"mock":True}
            return content, {"model":"mock-stub","account":acct,"cost":0,"mock":True}
        # OpenRouter call
        body = {
            "model": model_id,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_json: body["response_format"] = {"type":"json_object"}
        data = json.dumps(body).encode()
        req = urllib.request.Request(OPENROUTER_URL, data=data, method="POST", headers={
            "Authorization": f"Bearer {ACCOUNTS[acct]}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://megacorp.local",
            "X-Title": "MEGACORP-AI OS"
        })
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                raw = resp.read().decode()
            obj = json.loads(raw)
            choice = obj["choices"][0]
            content = choice["message"]["content"]
            usage = obj.get("usage", {})
            tin  = usage.get("prompt_tokens",0); tout = usage.get("completion_tokens",0)
            cost = estimate_cost(model_id, tin, tout)
            model_log(acct, model_id, tin, tout, cost)
            audit(project_id, task_id, "llm", "call", {"model":model_id,"account":acct,"tokens_in":tin,"tokens_out":tout,"cost":cost})
            if response_json:
                cleaned = _clean_json(content)
                try: return json.loads(cleaned), {"model":model_id,"account":acct,"cost":cost,"tokens_in":tin,"tokens_out":tout}
                except json.JSONDecodeError as e:
                    last_err = f"JSON parse: {e}; raw[:500]={cleaned[:500]}"
                    time.sleep(1.5*(attempt+1)); continue
            return content, {"model":model_id,"account":acct,"cost":cost,"tokens_in":tin,"tokens_out":tout}
        except urllib.error.HTTPError as e:
            body_text = e.read().decode()
            last_err = f"HTTP {e.code}: {body_text[:300]}"
            if e.code == 429: time.sleep(5*(attempt+1)); continue  # rate limit — retry başka hesap
            time.sleep(2*(attempt+1)); continue
        except Exception as e:
            last_err = str(e); time.sleep(2*(attempt+1)); continue
    raise RuntimeError(f"LLM call failed after retries: {last_err}")

def sys_user(system, user, **kw):
    return chat([{"role":"system","content":system},{"role":"user","content":user}], **kw)
