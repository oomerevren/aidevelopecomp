#!/usr/bin/env python3
"""Generate n8n workflow JSON files for the MEGACORP-AI OS.
These act as UI triggers/dashboards on top of the Python OS (which already runs
the core engine, memory, planner, router, consensus, self-healing, etc.)."""
import json, os, uuid
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, 'workflows'); os.makedirs(WF, exist_ok=True)

_id = lambda: uuid.uuid4().hex[:12]

def N(t, name, params, col=0, row=0, v=1):
    return {"id": _id(), "name": name, "type": t, "typeVersion": v,
            "position": [col*280, 200+row*200], "parameters": params}

def gen_master(name, wid, trigger_kind="webhook"):
    nodes = []; conns = {}
    def add(n): nodes.append(n); return n
    def connect(a,b,i=0,j=0):
        conns.setdefault(a["name"], {"main":[]})
        while len(conns[a["name"]]["main"]) <= i: conns[a["name"]]["main"].append([])
        conns[a["name"]]["main"][i].append({"node": b["name"], "type": "main", "index": j})
    col=0
    if trigger_kind == "webhook":
        wh = add(N("n8n-nodes-base.webhook","Founder Webhook",{"httpMethod":"POST","path":"founder","responseMode":"responseNode","options":{}},col,0,2))
    else:
        wh = add(N("n8n-nodes-base.manualTrigger","Start",{},col,0))
    col += 1
    norm = add(N("n8n-nodes-base.code","Normalize",{"jsCode":"""
let b = $input.first().json;
if (b.body && typeof b.body === 'string') { try { b = Object.assign({}, b, JSON.parse(b.body)); } catch(e){} }
if (!b.message) return [{json:{error:'message required'}}];
return [{json: {message: b.message, title: b.title||null, priority: b.priority||'P2'}}];"""},col,0,2))
    connect(wh, norm); col += 1
    call = add(N("n8n-nodes-base.httpRequest","Call OS API → /api/founder",{
        "url":"http://127.0.0.1:5679/api/founder","method":"POST",
        "sendBody":True,"bodyParameters":{"parameters":[
            {"name":"message","value":"={{ $json.message }}"},
            {"name":"title","value":"={{ $json.title }}"},
            {"name":"priority","value":"={{ $json.priority }}"}
        ]},"jsonParameters":False,
        "options":{"timeout":300000}
    },col,0,4.2))
    connect(norm, call); col += 1
    pol = add(N("n8n-nodes-base.wait","Wait for completion",{
        "resume":"webhook","responseMode":"responseNode",
        "options":{}},col,0)); col += 1
    # Poll loop via splitInBatches-like using code node would be complex; keep simple:
    # Poll every 10s for 50 times using code node
    poll = add(N("n8n-nodes-base.code","Poll Project Status",{"jsCode":"""
const project_id = $('Call OS API → /api/founder').first().json.project_id;
const sleep = ms => new Promise(r=>setTimeout(r,ms));
for (let i=0;i<200;i++){
  const r = await fetch('http://127.0.0.1:5679/api/projects/'+project_id).then(x=>x.json());
  const states = (r.tasks||[]).map(t=>t.status);
  if (states.every(s=>['done','failed','skipped'].includes(s))){
    return [{json:{project_id, result:r}}];
  }
  await sleep(3000);
}
throw new Error('Timeout waiting for project '+project_id);"""},col,0,2))
    connect(call, poll); col += 1
    resp = add(N("n8n-nodes-base.respondToWebhook","✅ Report",{
        "respondWith":"json","responseBody":"={{ JSON.stringify($json.result, null, 2) }}",
        "options":{"responseHeaders":{"entries":[{"name":"Content-Type","value":"application/json; charset=utf-8"}]}}
    },col,0,1.1))
    connect(poll, resp)
    return {"name":name,"nodes":nodes,"connections":conns,
            "active":True,"settings":{"executionOrder":"v1"},"pinData":{},
            "versionId":wid+"-v1","webhookId":"founder-webhook"}

def gen_dashboard():
    nodes=[]; conns={}
    def add(n): nodes.append(n); return n
    def connect(a,b,i=0,j=0):
        conns.setdefault(a["name"],{"main":[]})
        while len(conns[a["name"]]["main"])<=i:conns[a["name"]]["main"].append([])
        conns[a["name"]]["main"][i].append({"node":b["name"],"type":"main","index":j})
    sched = add(N("n8n-nodes-base.scheduleTrigger","Every 30s",{"rule":{"interval":[{"field":"seconds","secondsInterval":30}]}},0,0))
    poll = add(N("n8n-nodes-base.httpRequest","Poll Projects",{"url":"http://127.0.0.1:5679/api/projects","method":"GET","options":{}},1,0,4.2))
    connect(sched, poll)
    ev = add(N("n8n-nodes-base.httpRequest","Poll Events",{"url":"http://127.0.0.1:5679/api/events?limit=20","method":"GET"},1,1,4.2))
    connect(sched, ev)
    usage = add(N("n8n-nodes-base.httpRequest","Model Usage",{"url":"http://127.0.0.1:5679/api/models/usage","method":"GET"},1,2,4.2))
    connect(sched, usage)
    merge = add(N("n8n-nodes-base.merge","Combine",{"mode":"append","combineBy":"all"},2,1,2.4))
    connect(poll,merge); connect(ev,merge); connect(usage,merge)
    log = add(N("n8n-nodes-base.executeCommand","Append to dashboard log",{
        "command":"cat >> /home/user/megacorp-os/logs/dashboard.log << 'EOF'\n{{ new Date().toISOString() }}\nProjects: {{ JSON.stringify($json) }}\nEOF",
        "options":{}},3,1))
    connect(merge, log)
    return {"name":"📊 MEGACORP Dashboard Monitor","nodes":nodes,"connections":conns,
            "active":True,"settings":{"executionOrder":"v1"},"pinData":{},"versionId":"dashboard-v1"}

def gen_simple(name, method, path, body_expr=None):
    nodes=[]; conns={}
    def add(n): nodes.append(n); return n
    def connect(a,b,i=0,j=0):
        conns.setdefault(a["name"],{"main":[]})
        while len(conns[a["name"]]["main"])<=i:conns[a["name"]]["main"].append([])
        conns[a["name"]]["main"][i].append({"node":b["name"],"type":"main","index":j})
    s = add(N("n8n-nodes-base.manualTrigger","Start",{},0,0))
    p = add(N("n8n-nodes-base.httpRequest","Call OS",{
        "url":f"http://127.0.0.1:5679{path}","method":method,
        "sendBody":True,"jsonParameters":True,"bodyParametersJson":body_expr or "{}","options":{}
    },1,0,4.2))
    connect(s,p)
    return {"name":name,"nodes":nodes,"connections":conns,"active":False,"settings":{"executionOrder":"v1"},"pinData":{},"versionId":name.replace(' ','-')+"-v1"}

wf = gen_master("00 🧠 MASTER — Founder Command Center","master","webhook")
json.dump(wf, open(os.path.join(WF,"00_master.json"),"w"),indent=2)

wf = gen_dashboard()
json.dump(wf, open(os.path.join(WF,"01_dashboard.json"),"w"),indent=2)

wf = gen_simple("02 📋 List Projects","GET","/api/projects")
json.dump(wf, open(os.path.join(WF,"02_list_projects.json"),"w"),indent=2)

wf = gen_simple("03 📈 Model Usage","GET","/api/models/usage")
json.dump(wf, open(os.path.join(WF,"03_model_usage.json"),"w"),indent=2)

wf = gen_simple("04 📜 Events","GET","/api/events")
json.dump(wf, open(os.path.join(WF,"04_events.json"),"w"),indent=2)

wf = gen_simple("05 🩺 Health","GET","/api/health")
json.dump(wf, open(os.path.join(WF,"05_health.json"),"w"),indent=2)

wf = gen_simple("06 🔁 Rerun Task","POST","/api/task/{{ $parameter.task_id }}/run")
# Add parameter for task id
wf["nodes"][1]["parameters"]["url"] = "=http://127.0.0.1:5679/api/task/"+"{{ $('Start').first().json.task_id }}/run"
json.dump(wf, open(os.path.join(WF,"06_rerun_task.json"),"w"),indent=2)

print("Generated", len(os.listdir(WF)),"n8n workflows in", WF)
