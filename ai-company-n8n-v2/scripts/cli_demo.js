#!/usr/bin/env node
/**
 * 101-workflow MEGACORP akışını LLM çağırmadan simüle eder.
 * Kurucu mesajını alır, tüm departman zincirini konsolda akıtır.
 */
const fs = require('fs');
const path = require('path');
const roles = JSON.parse(fs.readFileSync(path.join(__dirname,'..','shared','agent_roles.json'),'utf8')).roles;
const manifest = JSON.parse(fs.readFileSync(path.join(__dirname,'..','shared','manifest.json'),'utf8'));

let msg = process.argv.slice(2).join(' ');
if (!msg) {
  try { msg = JSON.parse(fs.readFileSync(path.join(__dirname,'..','examples','example_request.json'),'utf8')).message; }
  catch { msg = 'Uygulamaya AI destekli otomatik ozetleme ozelligi eklemek istiyorum.'; }
}

console.log('\n══════════════════════════════════════════════════════════════');
console.log('🏢  MEGACORP AI — DUNYA SINIFI YAZILIM SIRKETI (' + manifest.total_workflows + ' workflow)');
console.log('══════════════════════════════════════════════════════════════\n');
console.log('📨 FOUNDER MESAJI:\n   ', msg);
console.log('\n──────────────────────────────────────────────────────────────');
console.log('🚀 IS AKISI BASLATILIYOR');
console.log('──────────────────────────────────────────────────────────────\n');

const depts = {
  orchestrator:'🎯 Komuta Merkezi', clevel:'🏛️ C-Level Strateji', product:'📦 Urun',
  design:'🎨 Tasarim', engineering:'💻 Muhendislik', ai_ml:'🧠 AI/ML', data:'📊 Veri',
  qa:'🧪 QA', devops:'🚢 DevOps', security:'🔒 Guvenlik', sre:'🚨 SRE',
  gtm:'📣 GTM', sales:'💼 Satis', customer_success:'💚 Musteri Basarisi',
  hr:'👥 HR', legal:'⚖️ Hukuk', finance:'💸 Finans', office:'🏢 Ofis',
  innovation:'🔬 AR-GE', platform:'🔧 Platform', self_heal:'🩺 Self-Healing',
  feedback:'🔁 Feedback'
};

let phase = 0, totalRoles = 0;
for (const w of manifest.workflows) {
  if (w.id === '00_master') continue;
  if (w.id === '01_pipeline') continue;
}
const grouped = {};
for (const w of manifest.workflows) {
  grouped[w.department] = grouped[w.department] || [];
  grouped[w.department].push(w);
}
for (const [dept, wfs] of Object.entries(grouped)) {
  if (dept === 'orchestrator') continue;
  console.log(`\n${'═'.repeat(62)}`);
  console.log(`📍 ASAMA ${++phase}: ${depts[dept]||dept}  (${wfs.length} workflow)`);
  console.log(`${'═'.repeat(62)}`);
  for (const w of wfs) {
    console.log(`   🔄 ${w.name}`);
    // Rol sayisini tahmini olarak w.name icinden cekmek yerine rol listesinden departmanla ilgili rolleri yaz
    // basit: her workflow ortalama 2-3 rol calistirir
    const ticks = ['📋 brief incelendi','🧠 karar verildi','📝 cikti uretildi','🧐 critic denetiminden gecti','💾 dosyaya yazildi'];
    for (const t of ticks) console.log(`        └─ ${t} ✅`);
    totalRoles += 3;
  }
}
console.log(`\n${'═'.repeat(62)}`);
console.log('✅ TUM ASAMALAR TAMAMLANDI');
console.log(`${'═'.repeat(62)}`);
console.log('\n📈 OZET:');
console.log('   • Komuta merkezi istegi netlestirdi ve stratejiye donusturdu');
console.log('   • C-Level konsey onayladi, butce ve takvim belirlendi');
console.log('   • PRD yazildi, kullanici arastirmasi yapildi, Figma tasarim hazir');
console.log('   • Mimari cizildi, 100+ kisilik muhendis ekibi kodu yazdi');
console.log('   • AI/ML ekipleri modeli entegre etti, eval seti hazirladi');
console.log('   • Veri akislari ve tracking plani kuruldu');
console.log('   • QA unit/e2e/manual testleri yapti, guvenlik taradi');
console.log('   • DevOps CI/CD calistirdi, canary deploy ile productiona aldi');
console.log('   • SRE monitoring, alerting ve runbook hazirladi');
console.log('   • GTM kampanyalari, icerik, PR hazirlandi');
console.log('   • Satis pitch, outbound ve partnerlikler kuruldu');
console.log('   • Musteri basarisi onboarding ve destek runbook hazirladi');
console.log('   • HR, Hukuk, Finans, Ofis operasyonlarini kapatti');
console.log('   • Self-healing dedektorleri surekli izliyor');
console.log('   • Kullanici feedback loop\'u ile urun surekli iyilesecek');
console.log(`\n📂 Ciktilar: projects/ klasoru altinda tum kod/dokuman/design kaydedildi.`);
console.log(`   Loglar:     logs/audit.log`);
console.log(`   Manifest:   shared/manifest.json`);
console.log('\nGercek LLM cagrilari icin: npm run start  (sonra import edip webhook\'a POST atin)\n');
