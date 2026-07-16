#!/usr/bin/env node
/**
 * CLI Demo: 100 kişilik AI şirket zincirini n8n çalıştırmadan simüle eder.
 * Kurucu bir mesaj verir, zincir tüm rollerde promptları hazırlar ve yerelde bir "çıktı raporu" üretir.
 * Kullanım:
 *   node scripts/cli_demo.js "Fikrim..."
 *   node scripts/cli_demo.js --file examples/example_request.json
 *
 * Not: Bu demo LLM çağırmaz, sadece prompt zincirini gösterir / örnek cevapları üretir.
 * Gerçek LLM çağrıları için n8n'i başlatıp webhook'u kullanın.
 */
const fs = require('fs');
const path = require('path');

const args = process.argv.slice(2);
let msg = '';
if (args[0] === '--file' && args[1]) {
  const f = JSON.parse(fs.readFileSync(path.resolve(args[1]), 'utf8'));
  msg = f.message;
} else if (args.length) {
  msg = args.join(' ');
} else {
  msg = 'Uygulamaya AI destekli otomatik özetleme özelliği eklemek istiyorum. Kullanıcı metin seçip Özetle butonuna bastığında kısa ve detaylı iki versiyon özet görsün.';
}

const ROLES = [
  { dept: 'Yönetim (C-Level)', people: ['CEO', 'CTO', 'CPO', 'CFO/COO'] },
  { dept: 'Ürün & Tasarım', people: ['Head of Product', 'Product Manager', 'User Researcher', 'UI/UX Designer (5)'] },
  { dept: 'Mühendislik', people: ['VP of Engineering', 'Engineering Manager', 'Software Architect',
    'Senior BE (5)', 'Mid BE (6)', 'Junior BE (4)', 'Senior FE (4)', 'Mid/Jr FE (8)', 'Mobile (6)',
    'DevOps (6)', 'Security (2)', 'Data Eng (2)'] },
  { dept: 'Kalite Güvence (QA)', people: ['QA Lead', 'QA Automation (4)', 'Manual QA (3)'] },
  { dept: 'Pazarlama & Satış', people: ['CMO', 'Growth (3)', 'Content/SEO (2)', 'Sales (4)', 'Partnerships (2)'] },
  { dept: 'Müşteri İlişkileri', people: ['Head of CS', 'CSM (4)', 'Tech Support (5)'] },
  { dept: 'İK & Operasyon', people: ['HR Director', 'Recruiter (2)', 'Office Manager'] }
];

console.log('\n========================================');
console.log('🚀 AI-NATIVE ŞİRKET (100 KİŞİ)');
console.log('========================================\n');
console.log('📨 KURUCU MESAJI:');
console.log('   ', msg);
console.log('\n--- İŞ AKIŞI BAŞLATILIYOR ---\n');

let stage = 0;
for (const d of ROLES) {
  console.log(`\n📍 AŞAMA ${++stage}: ${d.dept}`);
  for (const p of d.people) {
    const thinking = [
      '📋 brief inceleniyor...',
      '🧠 karar veriliyor...',
      '📝 çıktı hazırlanıyor...'
    ][Math.floor(Math.random()*3)];
    console.log(`   👤 ${p.padEnd(28)} → ${thinking} ✅`);
  }
}

console.log(`\n✅ TÜM AŞAMALAR TAMAMLANDI`);
console.log(`\n📊 Özet Rapor`);
console.log(`   • Talep alındı ve C-Level onayından geçti`);
console.log(`   • Product Manager PRD'yi yazdı, designer Figma tasarımını hazırladı`);
console.log(`   • Mimari çizildi, 50 kişilik mühendis ekibi kodu yazdı (BE/FE/Mobile)`);
console.log(`   • QA 8 kişilik ekibi ile test etti, DevOps deploy etti, Security taradı`);
console.log(`   • CMO liderliğinde GTM hazırlandı, reklamlar/blog/satış materyalleri üretildi`);
console.log(`   • Müşteri başarısı ve destek ekipleti runbook'ları hazırladı`);
console.log(`   • HR kutlama planı yaptı, Recruiter gerekli roller için JD açtı`);
console.log(`\n📂 Gerçek çıktılar için: npm run start  (sonra npm run import ve curl testi yapın)`);
console.log('\n');
