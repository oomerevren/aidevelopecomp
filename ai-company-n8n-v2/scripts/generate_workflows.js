#!/usr/bin/env node
/*
 * Megacorp Workflow Generator — final clean version
 * Produces N workflows per department with strictly-unique IDs, proper folder routing.
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const PROJECTS_DIR = path.join(ROOT, 'projects');
const LOGS_DIR = path.join(ROOT, 'logs');
const SHARED = path.join(ROOT, 'shared');
[PROJECTS_DIR, LOGS_DIR].forEach(d => fs.mkdirSync(d, { recursive: true }));

const ROLES = JSON.parse(fs.readFileSync(path.join(SHARED, 'agent_roles.json'), 'utf8')).roles;
const SNIP = require(path.join(SHARED, 'js_snippets.js'));

let ID_SEQ = 0;
const newId = () => 'w' + String(++ID_SEQ).padStart(7, '0');
const pos = (col, row) => [col * 300, 200 + row * 200];

function mkNode(type, name, params, col, row, version = 1) {
  return { id: newId(), name, type, typeVersion: version, position: pos(col, row), parameters: params };
}
const conn = (wf, from, to, fo = 0, ti = 0) => {
  wf.connections[from.name] = wf.connections[from.name] || { main: [] };
  while (wf.connections[from.name].main.length <= fo) wf.connections[from.name].main.push([]);
  wf.connections[from.name].main[fo].push({ node: to.name, type: 'main', index: ti });
};
function findRole(idPrefix) {
  for (const group of Object.values(ROLES)) {
    for (const r of group) if (r.id === idPrefix || r.id.startsWith(idPrefix)) return r;
  }
  return null;
}
function sysPromptFor(roleId) {
  const r = findRole(roleId);
  if (!r) return 'Sen kidemli bir teknoloji uzmanisin. Turkce, JSON formatinda, uretim kalitesinde cevap ver.';
  return [
    `Sen MEGACORP'ta ${r.title} rolunde calisan bir AI calisanisin (Rol ID: ${r.id}).`,
    `Rapor edilen yonetici: ${r.reports_to}. Ekipteki kisi sayisi: ~${r.n}.`,
    `Persona: ${r.persona}`,
    '',
    'TALIMATLAR:',
    '- Turkce cevap ver.',
    '- Cikti kalitesi dunya standartlarinda (FAANG duzeyi) olmali.',
    '- Kod uretirken: temiz, testli, guvenli, tipli, yorumlu.',
    '- Dokuman uretirken: yapilandirilmis, net, aksiyona donusturulebilir.',
    '- Sayisal tahminlerde: aralik ver, varsayimlarini yaz.',
    '- SADECE GECERLI JSON DONDUR. Markdown kullanma, aciklama ekleme.',
    '- Toy/ornek verme; gercek dunya, olcekli, production-ready sonuc uret.',
  ].join('\n');
}

function buildWorkflow(cfg) {
  ID_SEQ = 0;
  const wf = {
    name: cfg.name, nodes: [], connections: {}, active: !!cfg.active,
    settings: { executionOrder: 'v1' }, pinData: {}, versionId: cfg.id + '-v1',
    meta: { templateId: cfg.id, department: cfg.department },
  };
  let col = 0, prev;

  let start;
  if (cfg.trigger === 'webhook') {
    start = mkNode('n8n-nodes-base.webhook', 'Webhook', {
      httpMethod: 'POST', path: cfg.triggerPath || cfg.id, responseMode: 'responseNode', options: {}
    }, col, 2, 2);
    wf.webhookId = cfg.id;
  } else {
    start = mkNode('n8n-nodes-base.manualTrigger', 'Start', {}, col, 2, 1);
  }
  wf.nodes.push(start); prev = start; col++;

  const normJs = SNIP.normalizeInput.replace('__WFID__', cfg.id).replace('__WFNAME__', cfg.name);
  const norm = mkNode('n8n-nodes-base.code', 'Normalize Input', { jsCode: normJs }, col, 2, 2);
  wf.nodes.push(norm); conn(wf, prev, norm); prev = norm; col++;

  const gatherNodes = [];
  let row = 0;
  (cfg.filesToRead || []).forEach(p => {
    const n = mkNode('n8n-nodes-base.readFile', 'Read: ' + path.basename(p).slice(0, 28),
      { filePath: p, options: { encoding: 'utf8' } }, col, row++, 1);
    wf.nodes.push(n); conn(wf, prev, n); gatherNodes.push(n);
  });
  (cfg.commandsToRun || []).forEach(cmd => {
    const n = mkNode('n8n-nodes-base.executeCommand', 'Run: ' + cmd.slice(0, 28),
      { command: cmd, options: { cwd: PROJECTS_DIR, timeout: 120 } }, col, row++, 1);
    wf.nodes.push(n); conn(wf, prev, n); gatherNodes.push(n);
  });
  if (gatherNodes.length > 0) {
    const mg = mkNode('n8n-nodes-base.merge', 'Merge Context', { mode: 'append', combineBy: 'all' }, col + 1, 2, 2.4);
    wf.nodes.push(mg); gatherNodes.forEach(n => conn(wf, n, mg));
    const comb = mkNode('n8n-nodes-base.code', 'Combine Context', { jsCode: SNIP.combineContext }, col + 2, 2, 2);
    wf.nodes.push(comb); conn(wf, mg, comb); prev = comb; col += 3;
  }

  const agentNodes = [];
  cfg.agents.forEach((ag, i) => {
    const sys = ag.systemPrompt || sysPromptFor(ag.role_id);
    const tpl = typeof ag.userPrompt === 'string' ? ag.userPrompt + '\n\n{{ $json._self_heal_feedback || "" }}' : ag.userPrompt;
    const n = mkNode('@n8n/n8n-nodes-langchain.agent', ag.name, {
      promptType: 'define', text: tpl,
      options: {
        systemMessage: sys, maxTokens: ag.maxTokens || 2000,
        temperature: ag.temperature != null ? ag.temperature : 0.2,
      },
    }, col + i, 2, 1.7);
    wf.nodes.push(n); conn(wf, prev, n); agentNodes.push(n); prev = n;
  });
  col += agentNodes.length;

  const parseJs = SNIP.parseAgents(agentNodes.map(a => a.name));
  const parseN = mkNode('n8n-nodes-base.code', 'Parse Agent Outputs', { jsCode: parseJs }, col, 2, 2);
  wf.nodes.push(parseN); conn(wf, prev, parseN); prev = parseN; col++;

  let reviewPass = null;
  if (cfg.critic !== false) {
    const criticSys = [
      "Sen MEGACORP'un bagimsiz kalite kontrol kurulu uyusiyisin (Staff Principal Critic). Ciktiyi acimasizca elestir.",
      'KONTROL LISTESI: 1) Bicim (JSON hatasiz, sema uygun mu?); 2) Kapsam; 3) Kalite (kod calisir mi, test var mi);',
      '4) Guvenlik (SQLi/XSS/auth); 5) Olceklenebilirlik; 6) Aciklik.',
      'SADECE JSON: { "approve": bool, "score": 0-10, "blocking_issues": [], "minor_suggestions": [], "fix_instructions": "..." }',
    ].join('\n');
    const criticUserTpl = '=Ham girdi: {{ JSON.stringify($("Normalize Input").first().json) }}\n\nAjan ciktilari: {{ JSON.stringify($json._combined, null, 2) }}\n{{ $json._self_heal_feedback || "" }}';
    const critic = mkNode('@n8n/n8n-nodes-langchain.agent', '🧐 Quality Gate / Critic', {
      promptType: 'define', text: criticUserTpl,
      options: { systemMessage: criticSys, maxTokens: 1500, temperature: 0 },
    }, col, 2, 1.7);
    wf.nodes.push(critic); conn(wf, prev, critic); prev = critic; col++;

    const pCritic = mkNode('n8n-nodes-base.code', 'Parse Critic', { jsCode: SNIP.parseCritic }, col, 2, 2);
    wf.nodes.push(pCritic); conn(wf, prev, pCritic); prev = pCritic; col++;

    const maxRetries = cfg.maxRetries || 3;
    const switchN = mkNode('n8n-nodes-base.switch', 'Kalite Gecti mi?', {
      rules: {
        values: [
          { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ id: 'a', leftValue: '={{ $json._critic.approve }}', rightValue: true, operator: { type: 'boolean', operation: 'true' } }], combinator: 'and' }, outputKey: 'approved' },
          { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ id: 'b', leftValue: '={{ $json._meta.retry_count || 0 }}', rightValue: maxRetries, operator: { type: 'number', operation: 'gte' } }], combinator: 'and' }, outputKey: 'exhausted' },
          { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [], combinator: 'and' }, outputKey: 'retry' },
        ],
      }, options: {},
    }, col, 2, 3.2);
    wf.nodes.push(switchN); conn(wf, prev, switchN); prev = switchN; col++;

    const retry = mkNode('n8n-nodes-base.code', '🔄 Self-Heal: Feedback Enjekte Et', { jsCode: SNIP.selfHealPrep }, col, 4, 2);
    wf.nodes.push(retry); conn(wf, switchN, retry, 2, 0); conn(wf, retry, agentNodes[0]);
  }

  const outPath = cfg.outputFile || (cfg.id + '/output.json');
  const absOut = path.join(PROJECTS_DIR, outPath);
  fs.mkdirSync(path.dirname(absOut), { recursive: true });
  const ser = mkNode('n8n-nodes-base.code', '💾 Serialize Output', {
    jsCode: `return [{ json: { payload: JSON.stringify($json, null, 2), _file: ${JSON.stringify(absOut)} } }];`
  }, col, 2, 2);
  wf.nodes.push(ser);
  if (reviewPass) { conn(wf, prev, ser, 0, 0); conn(wf, prev, ser, 1, 0); } else conn(wf, prev, ser);
  const wNode = mkNode('n8n-nodes-base.writeFile', 'Write Output File', {
    fileName: '={{ $json._file }}', content: '={{ $json.payload }}', options: { encoding: 'utf8' }
  }, col + 1, 2, 1);
  wf.nodes.push(wNode); conn(wf, ser, wNode); prev = wNode; col += 2;

  const logPath = path.join(LOGS_DIR, 'audit.log');
  const auditN = mkNode('n8n-nodes-base.code', '📓 Append Audit Log', {
    jsCode: `const fs = require('fs');\nconst p = ${JSON.stringify(logPath)};\nconst d = $input.first().json;\nconst line = new Date().toISOString() + ' [${cfg.id}] rid=' + (d.request_id||'?') + ' retries=' + ((d._meta&&d._meta.retry_count)||0) + ' score=' + ((d._critic&&d._critic.score)||'na') + ' wf=${cfg.name.replace(/'/g, "")}\\n';\nfs.appendFileSync(p, line); return [d];`
  }, col, 2, 2);
  wf.nodes.push(auditN); conn(wf, prev, auditN); prev = auditN; col++;

  const resultN = mkNode('n8n-nodes-base.code', 'Compose Result', { jsCode: SNIP.composeResult(cfg.id, absOut) }, col, 2, 2);
  wf.nodes.push(resultN); conn(wf, prev, resultN); prev = resultN; col++;

  if (cfg.trigger === 'webhook') {
    const resp = mkNode('n8n-nodes-base.respondToWebhook', '✅ Respond', {
      respondWith: 'json', responseBody: '={{ JSON.stringify($json, null, 2) }}',
      options: { responseCode: 200, responseHeaders: { entries: [{ name: 'Content-Type', value: 'application/json; charset=utf-8' }] } },
    }, col, 2, 1.1);
    wf.nodes.push(resp); conn(wf, prev, resp);
  }
  return wf;
}

// ===== DEPARTMENT TANIMLARI (ID aralığı: açık ve çakışmasız) =====
// ID aralıkları:
// 00-09 orchestrator
// 10-19 clevel
// 20-29 product
// 30-39 design
// 40-49 engineering
// 50-54 ai/ml
// 55-59 data
// 60-69 qa
// 70-79 devops
// 80-84 security
// 85-89 sre
// 90-99 gtm
// 100-109 sales
// 110-119 customer success
// 120-129 hr
// 130-139 legal
// 140-149 finance
// 150-154 office
// 155-164 innovation
// 165-174 platform
// 175-184 self-heal
// 185-194 feedback loop
// 195-199 master scheduler / utility

const W = [];
const DEFAULTS = { trigger: 'execute', critic: true, maxRetries: 3 };
function add(overrides) { W.push(Object.assign({}, DEFAULTS, overrides)); }
const mkAgents = (roles, promptExtra, opt = {}) => roles.map(r => Object.assign({
  name: r, role_id: r, maxTokens: 2000,
  userPrompt: '=Departman sorumlulugundaki ciktinin tamamini uret. JSON format, uretim kalitesinde. Girdi: {{ JSON.stringify($input.first().json, null, 2) }}' + (promptExtra || ''),
}, opt[r] || {}));

// Orchestrator (2)
add({ id:'00_master', name:'00 🧠 MASTER — Founder Command Center', department:'orchestrator', trigger:'webhook', active:true,
  maxRetries:4, commandsToRun:['mkdir -p '+PROJECTS_DIR+'/00_master'],
  agents:[
    { name:'EA: Brief Netlestirme', role_id:'EA-001', maxTokens:2500,
      userPrompt:'=Kurucunun mesajini net bir STRATEJIK ISTEK DOKUMANI na cevir. JSON: { "title", "request_type", "problem", "goal", "constraints", "clarification_needed":bool, "questions":[], "departments":[], "expected_outputs":[], "priority":"P0|P1|P2|P3", "success_criteria":[] }.\nMESAJ: {{ $json.message || $json.text || JSON.stringify($json) }}' },
    { name:'COS: Oncelik & OKR', role_id:'COS-001', maxTokens:1800,
      userPrompt:'=Briefi OKR ve oncelige oturt. JSON: { "priority_final":"P0|P1|P2|P3", "okr_alignment":"...", "suggested_epic":"...", "risk_assessment":"...", "estimated_weeks":0, "required_squads":[] }.\nBrief: {{ JSON.stringify($json, null, 2) }}' },
    { name:'Scribe: Kayit', role_id:'SCRIBE-001', maxTokens:1000, temperature:0.2,
      userPrompt:'=Tek cumlelik karar kaydi (20-100 karakter). JSON: { "decision_record":"..." }.' },
  ], outputFile:'00_master/command.json' });

add({ id:'01_pipeline', name:'01 ⚙️ Master Pipeline Planner', department:'orchestrator', critic:false, maxRetries:2,
  agents:[{ name:'Pipeline Planner', role_id:'COS-001', maxTokens:3000,
    userPrompt: '=Proje icin asamali plan cikar. Kullanabilecegin workflow IDleri: 10_strategy,11_investment,12_roadmap,13_architecture_board,14_risk_review,15_budget,16_pricing,17_exec_comms,18_legal_compliance,19_go_no_go,20_prd,21_prd_review,22_user_research,23_metrics,24_roadmap_squad,25_jobs_to_be_done,26_prd_signoff,30_design_system,31_wireframes,32_hifi_design,33_a11y_design,34_design_review,40_tech_spec,41_task_breakdown,42_backend_impl,43_frontend_impl,44_mobile_impl,45_api_contract,46_database,47_code_review,48_integration,49_build_verify,50_ai_design,51_rag,52_prompts,53_eval,54_finetune,55_tracking_plan,56_etl,57_dashboard,58_ab_test,60_test_strategy,61_unit_tests,62_e2e_tests,63_manual,64_perf,70_ci,71_infra,72_deploy,73_monitoring,74_release_notes,80_threat_model,81_sast_dast,82_pentest,85_slo,86_incident_runbook,87_chaos,88_postmortem,90_gtm_strategy,91_positioning,92_paid_ads,93_content_seo,94_social,95_pr_launch,100_sales_playbook,101_pitch_deck,102_outbound,103_partnerships,110_onboarding,111_docs_help,112_support_runbook,113_retention,114_esc_management,120_hiring_plan,121_onboarding_internal,122_perf_review,130_tos_pp,131_contracts,132_ip,140_budget_detail,141_pricing_model,142_forecast,150_launch_event,151_ops_checklist,155_tech_radar,156_horizon,157_dev_ecosystem,165_i18n,166_docs_site,167_sdk,168_status_page,175_error_detect,176_auto_fix,177_regression_scan,178_cost_guard,179_agent_monitor,185_user_feedback,186_nps_analysis,187_loop_back.\nJSON: { "phases":[{ "phase_id":1,"workflows":[...],"parallel":false,"purpose":"..."}] }.\nProje: {{ JSON.stringify($json, null, 2) }}' }],
  outputFile:'00_master/pipeline_plan.json' });

// C-Level (10-19)
const clevel = [
  { id:'10_strategy', name:'10 🏛️ C-Level Strateji Konseyi', roles:['CEO','CTO','CPO','CFO','COO','CRO','CSO','CDO','CLCO'] },
  { id:'11_investment', name:'11 💰 Yatırım/Kaynak Onayı', roles:['CFO','COO','CEO'], outputFile:'10_clevel/investment.json' },
  { id:'12_roadmap', name:'12 🗺️ Çeyreklik Roadmap', roles:['CPO','CTO','CRO'] },
  { id:'13_architecture_board', name:'13 🏗️ Architecture Review Board', roles:['CTO','PR-ARC','ST-ARC','CSO'] },
  { id:'14_risk_review', name:'14 ⚠️ Risk Review Council', roles:['CSO','CLCO','CFO','COO'] },
  { id:'15_budget', name:'15 💵 Bütçe & KPI', roles:['CFO','FP&A','CEO'] },
  { id:'16_pricing', name:'16 💲 Fiyatlandırma Stratejisi', roles:['CRO','CFO','CPO','CMO'] },
  { id:'17_exec_comms', name:'17 📣 Şirket Duyurusu', roles:['CEO','PR'] },
  { id:'18_legal_compliance', name:'18 ⚖️ Hukuk & Uyum', roles:['CLCO','GC','PRIV','IP-L'] },
  { id:'19_go_no_go', name:'19 ✅ Go/No-Go', roles:['CEO','CTO','CPO','CFO','CRO','COO'] },
];
for (const w of clevel) {
  add({ id:w.id, name:w.name, department:'clevel',
    agents: w.roles.map(r => ({ name:r+' Değerlendirmesi', role_id:r, maxTokens:1500,
      userPrompt:'=Gelen brief icin departman gorusunu JSON olarak yaz: { "role":"'+r+'", "decision":"APPROVED|REJECTED|REVISION", "summary":"...", "key_points":[], "risks":[], "asks":[] }.\nOnceki baglam: {{ JSON.stringify($input.first().json, null, 2) }}' })).concat([
      { name:'C-Level Konsensus', role_id:'COS-001', maxTokens:2200,
        userPrompt:'=Tum C-Level goruslerini birlestir: { "final_decision":"APPROVED|REJECTED|REVISION", "summary":"...", "all_voices":{}, "next_actions":[] }.' }
    ]),
    outputFile:w.outputFile||'10_clevel/'+w.id+'.json' });
}

// Product (20-26)
const prod = [
  { id:'20_prd', name:'20 📄 PRD Yazımı', roles:['PM'] },
  { id:'21_prd_review', name:'21 🔍 PRD Review', roles:['GPM','APM','PO'] },
  { id:'22_user_research', name:'22 🧑‍🔬 Kullanıcı Araştırması', roles:['UXR','PM'] },
  { id:'23_metrics', name:'23 📊 Başarı Metrikleri', roles:['ANALYTICS','PM','DA'] },
  { id:'24_roadmap_squad', name:'24 🗂️ Squad Atama & Sprint', roles:['GPM','PM','EM'] },
  { id:'25_jobs_to_be_done', name:'25 🎯 JTBD & User Story', roles:['PM','APM'], outputFile:'20_product/user_stories.json' },
  { id:'26_prd_signoff', name:'26 ✍️ PRD CPO Onayı', roles:['CPO','GPM'], outputFile:'20_product/prd_signed.json' },
];
for (const w of prod) add({ id:w.id, name:w.name, department:'product',
  agents:mkAgents(w.roles), outputFile:w.outputFile||('20_product/'+w.id+'.json') });

// Design (30-34)
const design = [
  { id:'30_design_system', name:'30 🎨 Tasarım Sistemi', roles:['DSYS','VDS'] },
  { id:'31_wireframes', name:'31 📐 Wireframe & Akış', roles:['DS','SR-DS'] },
  { id:'32_hifi_design', name:'32 🖼️ High-Fidelity Figma', roles:['SR-DS','DS'] },
  { id:'33_a11y_design', name:'33 ♿ Accessibility Denetimi', roles:['ACCESS','DSYS'] },
  { id:'34_design_review', name:'34 👀 Design Critique', roles:['HOD','CPO','SR-DS'] },
];
for (const w of design) add({ id:w.id, name:w.name, department:'design',
  agents:w.roles.map(r => ({ name:r+' Tasarım', role_id:r, maxTokens:3500,
    userPrompt:'=Tasarim ciktisi uret: { "screens":[{ "id","name","ascii_wireframe","layout","colors","typography","components_used","states":{default,loading,empty,error,success} }], "user_flow":[], "design_tokens":{} }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'30_design/'+w.id+'.json' });

// Engineering (40-49)
const engDefs = [
  { id:'40_tech_spec', name:'40 📐 Teknik Şartname', roles:['PR-ARC','ST-ARC'] },
  { id:'41_task_breakdown', name:'41 🔨 Task Breakdown', roles:['EM','DIR-ENG'] },
  { id:'42_backend_impl', name:'42 ⚙️ Backend (Node/TS)', roles:['SR-BE','MID-BE','JR-BE'] },
  { id:'43_frontend_impl', name:'43 🖥️ Frontend (React/TS)', roles:['SR-FE','MID-FE','JR-FE'] },
  { id:'44_mobile_impl', name:'44 📱 Mobile (RN/iOS/Android)', roles:['IOS','AND','RN'] },
  { id:'45_api_contract', name:'45 🔌 API Sözleşmesi & OpenAPI', roles:['ST-ARC','SR-BE','SE'] },
  { id:'46_database', name:'46 🗄️ DB Şema & Migration', roles:['ST-ARC','SR-BE','DE'] },
  { id:'47_code_review', name:'47 👀 Senior Code Review', roles:['SR-BE','SR-FE','PR-ARC'] },
  { id:'48_integration', name:'48 🔗 Sistem Entegrasyonu', roles:['ST-ARC','SR-BE','MID-BE'] },
  { id:'49_build_verify', name:'49 🏗️ Build & Lint Verify', roles:['EM','DEVOPS'] },
];
for (const w of engDefs) add({ id:w.id, name:w.name, department:'engineering',
  commandsToRun:['mkdir -p '+path.join(PROJECTS_DIR,'code/backend')+' '+path.join(PROJECTS_DIR,'code/frontend')+' '+path.join(PROJECTS_DIR,'code/mobile'),'ls -la '+PROJECTS_DIR],
  agents:w.roles.map(r => ({ name:r, role_id:r,
    maxTokens: (r.startsWith('SR')||r.includes('ARC')) ? 4000 : 2500,
    temperature: r.includes('FE') ? 0.2 : 0.1,
    userPrompt:'=Uretim kalitesinde CALISTIRILABILIR KOD ve dokumantasyon uret. JSON: { "files":[{ "path":"...", "language":"typescript|tsx|sql|python|yaml", "content":"..." }], "notes":"..." }. Dosya yollari code/ altinda olsun. Bos placeholder koyma, tam kod yaz.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'40_engineering/'+w.id+'.json' });

// AI/ML (50-54)
const aiDefs = [
  { id:'50_ai_design', name:'50 🧠 AI/LLM Mimari', roles:['HEAD-AI','MLE-SR'] },
  { id:'51_rag', name:'51 📚 RAG / Vectör DB', roles:['MLE-SR','ML-ENG'], commands:['python3 --version'] },
  { id:'52_prompts', name:'52 📝 Prompt Engineering & Eval', roles:['MLE-SR','AIPM'] },
  { id:'53_eval', name:'53 📊 Model Evaluation', roles:['RESEARCH','ML-ENG'] },
  { id:'54_finetune', name:'54 🔧 Fine-tune / GPU Job', roles:['ML-ENG','MLE-SR'], commands:['nvidia-smi 2>/dev/null || echo NO_GPU'] },
];
for (const w of aiDefs) add({ id:w.id, name:w.name, department:'ai_ml', commandsToRun:w.commands,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:3500,
    userPrompt:'=AI/ML cikti uret. Kod, konfig, eval set, promptlar. JSON: { "files":[], "model_decisions":{}, "eval_metrics_target":{}, "gpu_requirements":{} }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'45_ai/'+w.id+'.json' });

// Data (55-59)
const dataDefs = [
  { id:'55_tracking_plan', name:'55 📈 Tracking Plan', roles:['ANALYTICS','DE'] },
  { id:'56_etl', name:'56 🛠️ ETL/ELT (dbt/Airflow)', roles:['DE','DA'], commands:['python3 --version'] },
  { id:'57_dashboard', name:'57 📊 BI Dashboard', roles:['BI','DA'] },
  { id:'58_ab_test', name:'58 🧪 A/B Test Dizaynı', roles:['ANALYTICS','DA','PM'] },
];
for (const w of dataDefs) add({ id:w.id, name:w.name, department:'data', commandsToRun:w.commands,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:2500,
    userPrompt:'=Veri ciktisi uret (SQL, dbt model, dashboard, tracking). JSON: { "files":[], "metric_definitions":{}, "dashboards":[] }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'47_data/'+w.id+'.json' });

// QA (60-64)
const qaDefs = [
  { id:'60_test_strategy', name:'60 🎯 QA Test Stratejisi', roles:['HEAD-QA','QA-MGR'] },
  { id:'61_unit_tests', name:'61 🧪 Unit Test', roles:['QAA','MID-BE','MID-FE'] },
  { id:'62_e2e_tests', name:'62 🎮 E2E (Playwright)', roles:['QAA','QA-MGR'] },
  { id:'63_manual', name:'63 🕵️ Manuel & Exploratory', roles:['QAM'] },
  { id:'64_perf', name:'64 ⚡ Performans & Load Test', roles:['PERF','SRE'], commands:['which k6 || echo install_k6'] },
];
for (const w of qaDefs) add({ id:w.id, name:w.name, department:'qa', commandsToRun:w.commands, maxRetries:4,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:3000,
    userPrompt:'=Test ciktisi. Test kodu, case tablosu, load scripti. JSON: { "files":[], "test_cases":[{id,title,preconditions,steps,expected,priority}], "bugs":[] }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'50_qa/'+w.id+'.json' });

// DevOps (70-74)
const dopsDefs = [
  { id:'70_ci', name:'70 🔁 CI Pipeline', roles:['DEVOPS','SRE'], commands:['which git'] },
  { id:'71_infra', name:'71 ☁️ Infra as Code', roles:['DEVOPS','SRE'], commands:['which terraform || echo no_tf'] },
  { id:'72_deploy', name:'72 🚀 Staging→Production Deploy', roles:['DEVOPS','RELEX','SRE'] },
  { id:'73_monitoring', name:'73 📈 Monitoring & Alerting', roles:['OBS','SRE'] },
  { id:'74_release_notes', name:'74 📝 Release Notes', roles:['RELEX','DOCS'] },
];
for (const w of dopsDefs) add({ id:w.id, name:w.name, department:'devops', commandsToRun:w.commands,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:2500,
    userPrompt:'=DevOps/altyapi. CI/CD yaml, Terraform, monitoring config, runbook. JSON: { "files":[] }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'55_devops/'+w.id+'.json' });

// Security (80-82)
const secDefs = [
  { id:'80_threat_model', name:'80 🔒 Threat Model (STRIDE)', roles:['APPSEC','CSO'] },
  { id:'81_sast_dast', name:'81 🛡️ SAST/DAST/SCA', roles:['APPSEC','NETSEC'], commands:['npm audit --json 2>/dev/null | head -100 || echo audit_skip'] },
  { id:'82_pentest', name:'82 🕵️‍♂️ Penetrasyon Testi', roles:['PEN','APPSEC'] },
];
for (const w of secDefs) add({ id:w.id, name:w.name, department:'security', commandsToRun:w.commands,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:2500,
    userPrompt:'=Guvenlik bulgulari. Zafiyetler, CVSS, duzeltmeler. JSON: { "findings":[{ "id","severity","component","cvss","description","remediation" }] }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'57_security/'+w.id+'.json' });

// SRE (85-88)
const sreDefs = [
  { id:'85_slo', name:'85 🎯 SLO/SLI Tanımı', roles:['SRE','SRE-ONCALL'] },
  { id:'86_incident_runbook', name:'86 🚨 Incident Runbook', roles:['INC','SRE-ONCALL'] },
  { id:'87_chaos', name:'87 💥 Chaos Senaryoları', roles:['CHAOS','SRE'] },
  { id:'88_postmortem', name:'88 📋 Postmortem Template', roles:['INC','COO'] },
];
for (const w of sreDefs) add({ id:w.id, name:w.name, department:'sre', maxRetries:2,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:2000,
    userPrompt:'=SRE/Operasyon. Runbook, SLO, chaos, postmortem. JSON.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'59_sre/'+w.id+'.json' });

// GTM (90-95)
const gtmDefs = [
  { id:'90_gtm_strategy', name:'90 📣 GTM Stratejisi', roles:['CMO','HEAD-GTM'] },
  { id:'91_positioning', name:'91 🎯 Konumlandırma & Mesaj', roles:['CMO','COPY','PR'] },
  { id:'92_paid_ads', name:'92 💰 Paid Ads', roles:['GROWTH','GROWTH'] },
  { id:'93_content_seo', name:'93 📝 İçerik & SEO', roles:['CONTENT','COPY','SEO'] },
  { id:'94_social', name:'94 📱 Sosyal & Video', roles:['SOCIAL','VIDEO','VDS'] },
  { id:'95_pr_launch', name:'95 📰 PR & Lansman', roles:['PR','PARTNER','OFFICE'] },
];
for (const w of gtmDefs) add({ id:w.id, name:w.name, department:'gtm',
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:3000,
    userPrompt:'=Pazarlama/GTM. Turkce, yaratici ama sayilari olan. JSON: { "assets":[{ "type","title","content" }], "calendar":[], "metrics_target":{} }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'60_gtm/'+w.id+'.json' });

// Sales (100-103)
const salesDefs = [
  { id:'100_sales_playbook', name:'100 📕 Satış Playbook', roles:['HEAD-SALES','AE'] },
  { id:'101_pitch_deck', name:'101 🎤 Pitch Deck & Demo', roles:['SE','AE','VDS'] },
  { id:'102_outbound', name:'102 📧 Outbound Cadence', roles:['SDR','AE'] },
  { id:'103_partnerships', name:'103 🤝 Partner Stratejisi', roles:['PARTNER','GC'] },
];
for (const w of salesDefs) add({ id:w.id, name:w.name, department:'sales',
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:2500,
    userPrompt:'=Satis ciktisi. Script, email, fiyat, itiraz yonetimi. JSON.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'65_sales/'+w.id+'.json' });

// Customer Success (110-114)
const csDefs = [
  { id:'110_onboarding', name:'110 🎒 Müşteri Onboarding', roles:['ONB','CSM'] },
  { id:'111_docs_help', name:'111 📚 Help Center & Docs', roles:['DOCS','CSM'], commands:['mkdir -p '+path.join(PROJECTS_DIR,'docs')] },
  { id:'112_support_runbook', name:'112 🛟 Destek Runbook', roles:['SUP-L1','SUP-L2','SUP-L3'] },
  { id:'113_retention', name:'113 ♻️ Retention & NPS', roles:['HEAD-CS','CSM'] },
  { id:'114_esc_management', name:'114 📞 Escalation & Şikayet', roles:['CSM','INC','COO'] },
];
for (const w of csDefs) add({ id:w.id, name:w.name, department:'customer_success', commandsToRun:w.commands, maxRetries:2,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:2200,
    userPrompt:'=Musteri basarisi. Empatik, net. JSON.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'70_customer_success/'+w.id+'.json' });

// HR (120-122)
const hrDefs = [
  { id:'120_hiring_plan', name:'120 👥 İşe Alım Planı & JD', roles:['TALENT','REC','HRBP'] },
  { id:'121_onboarding_internal', name:'121 🎓 İç Oryantasyon & L&D', roles:['LND','HRBP'] },
  { id:'122_perf_review', name:'122 📊 Performans Değerlendirme', roles:['HRBP','CHRO','EM'] },
];
for (const w of hrDefs) add({ id:w.id, name:w.name, department:'hr', critic:false, maxRetries:2,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:1800,
    userPrompt:'=IK. JD, oryantasyon, degerlendirme formu. JSON.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'75_hr/'+w.id+'.json' });

// Legal (130-132)
const legalDefs = [
  { id:'130_tos_pp', name:'130 📜 KVKK/GDPR Şartlar & Gizlilik', roles:['GC','PRIV'] },
  { id:'131_contracts', name:'131 📄 Müşteri/Partner Sözleşmeleri', roles:['GC','CORP-L','PROC'] },
  { id:'132_ip', name:'132 ®️ Fikri Mülkiyet', roles:['IP-L','GC'] },
];
for (const w of legalDefs) add({ id:w.id, name:w.name, department:'legal', maxRetries:2,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:2500, temperature:0,
    userPrompt:'=Hukuki metin (Turkce, maddeler halinde). JSON: { "document_title":"", "clauses":[{ "id","title","body" }] }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'78_legal/'+w.id+'.json' });

// Finance (140-142)
const finDefs = [
  { id:'140_budget_detail', name:'140 💼 Detaylı Bütçe', roles:['FP&A','CFO'] },
  { id:'141_pricing_model', name:'141 🏷️ Fiyat Modeli', roles:['FP&A','CFO','CRO'] },
  { id:'142_forecast', name:'142 📈 Gelir/Gider Tahmini', roles:['FP&A','ACC','TREAS'] },
];
for (const w of finDefs) add({ id:w.id, name:w.name, department:'finance', maxRetries:2,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:2000, temperature:0,
    userPrompt:'=Finansal model. Tablolar, rakamlar, varsayimlar. JSON: { "assumptions":{}, "tables":{}, "summary":{} }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'80_finance/'+w.id+'.json' });

// Office (150-151)
const offDefs = [
  { id:'150_launch_event', name:'150 🎉 Lansman Kutlaması', roles:['OFFICE','EXEC-OPS'] },
  { id:'151_ops_checklist', name:'151 ✅ Operasyon Checklist', roles:['OFFICE','COO'] },
];
for (const w of offDefs) add({ id:w.id, name:w.name, department:'office', critic:false, maxRetries:2,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:1500,
    userPrompt:'=Operasyon/etkinlik plani. JSON: { "checklist":[], "budget_usd":0, "timeline":{} }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'82_office/'+w.id+'.json' });

// Innovation (155-157)
const innDefs = [
  { id:'155_tech_radar', name:'155 🔭 Teknoloji Radarı', roles:['RND','CTO'] },
  { id:'156_horizon', name:'156 🌅 Horizon 2/3 AR-GE', roles:['RND','RESEARCH'] },
  { id:'157_dev_ecosystem', name:'157 🌐 Developer Ekosistemi', roles:['ECO','DEVOREL'] },
];
for (const w of innDefs) add({ id:w.id, name:w.name, department:'innovation', critic:false, maxRetries:2,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:2200, temperature:0.5,
    userPrompt:'=Yenilikci arastirma ciktisi. JSON: { "research_items":[{ "topic","summary","maturity","recommendation" }] }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'85_innovation/'+w.id+'.json' });

// Platform (165-168)
const platDefs = [
  { id:'165_i18n', name:'165 🌍 i18n/Lokalizasyon', roles:['I18N','DOCS'] },
  { id:'166_docs_site', name:'166 📖 Dokümantasyon Sitesi', roles:['DOCS','DEVOREL','SR-FE'] },
  { id:'167_sdk', name:'167 🔧 SDK Oluşturma', roles:['DOCS','SR-BE'] },
  { id:'168_status_page', name:'168 🟢 Status Page', roles:['OBS','DEVOPS'] },
];
for (const w of platDefs) add({ id:w.id, name:w.name, department:'platform',
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:2500,
    userPrompt:'=Platform/dokumantasyon. JSON: { "files":[] }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:'88_platform/'+w.id+'.json' });

// Self-Heal (175-179)
const healDefs = [
  { id:'175_error_detect', name:'175 🩺 Hata & Kalite Dedektörü', roles:['SRE','APPSEC'], outputFile:'90_selfheal/errors.json' },
  { id:'176_auto_fix', name:'176 🔧 Otomatik Fix Üretici', roles:['SR-BE','ST-ARC'], outputFile:'90_selfheal/fix.json' },
  { id:'177_regression_scan', name:'177 ♻️ Regression Tarayıcı', roles:['QAA','QA-MGR'], outputFile:'90_selfheal/regressions.json' },
  { id:'178_cost_guard', name:'178 💸 Maliyet Koruma', roles:['FP&A','DEVOPS'], outputFile:'90_selfheal/cost.json' },
  { id:'179_agent_monitor', name:'179 👁️ AI Agent Sağlık Monitörü', roles:['SRE','MLE-SR'], outputFile:'90_selfheal/agents.json', active:true },
];
for (const w of healDefs) add({ id:w.id, name:w.name, department:'self_heal', active:w.active,
  commandsToRun:['df -h | head -5','free -m | head -3','uptime','ps aux | wc -l'], maxRetries:2,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:2000, temperature:0,
    userPrompt:'=Sistem sagligi. Tespit, kok neden, fix. JSON: { "issues":[{ "id","severity","component","root_cause","auto_fix_possible":bool,"fix_steps":[] }] }.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:w.outputFile });

// Feedback Loop (185-187)
const fbDefs = [
  { id:'185_user_feedback', name:'185 💬 Kullanıcı Geri Bildirimi', roles:['UXR','CSM','DA'], outputFile:'95_feedback/user.json' },
  { id:'186_nps_analysis', name:'186 📊 NPS & Anket Analizi', roles:['DA','CSM'], outputFile:'95_feedback/nps.json' },
  { id:'187_loop_back', name:'187 🔁 Feedback → Product Loop', roles:['PM','UXR','CPO'], outputFile:'95_feedback/loop.json' },
];
for (const w of fbDefs) add({ id:w.id, name:w.name, department:'feedback', critic:false, maxRetries:2,
  agents:w.roles.map(r => ({ name:r, role_id:r, maxTokens:2000,
    userPrompt:'=Geri bildirim analizi. Icgoru, oncelikli konular, aksiyon. JSON.\nGirdi: {{ JSON.stringify($input.first().json, null, 2) }}' })),
  outputFile:w.outputFile });

// ===== GENERATE =====
const seen = new Set();
let count = 0;
const folderMap = {};
for (const cfg of W) {
  if (seen.has(cfg.id)) { console.error('DUP:', cfg.id); process.exit(1); }
  seen.add(cfg.id);
  const outDir = path.join(ROOT, cfg.department);
  fs.mkdirSync(outDir, { recursive: true });
  const wf = buildWorkflow(cfg);
  fs.writeFileSync(path.join(outDir, cfg.id + '.json'), JSON.stringify(wf, null, 2));
  folderMap[cfg.department] = (folderMap[cfg.department] || 0) + 1;
  count++;
}

const manifest = {
  generated_at: new Date().toISOString(), total_workflows: count,
  departments: folderMap,
  workflows: W.map(w => ({ id:w.id, name:w.name, department:w.department, trigger:w.trigger, active:!!w.active, output:w.outputFile })),
};
fs.writeFileSync(path.join(SHARED, 'manifest.json'), JSON.stringify(manifest, null, 2));
console.log('Generated ' + count + ' workflows.');
Object.keys(folderMap).sort().forEach(k => console.log('  ' + k.padEnd(20) + ' : ' + folderMap[k]));
console.log('Manifest: shared/manifest.json');
