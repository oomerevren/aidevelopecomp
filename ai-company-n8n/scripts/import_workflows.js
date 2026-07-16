#!/usr/bin/env node
/**
 * Tüm workflow JSON dosyalarını n8n REST API üzerinden import eder.
 * Önce n8n'i başlatın: npm run start
 * Sonra: node scripts/import_workflows.js
 *
 * İsteğe bağlı N8N_API_KEY ile çalışır (Owner olarak Settings > API > Create API Key).
 * API key yoksa ilk kullanıcı oluşturma akışında manuel login ile UI'dan da import edilebilir.
 */
const fs = require('fs');
const path = require('path');
const http = require('http');

const N8N_URL = process.env.N8N_URL || 'http://127.0.0.1:5678';
const API_KEY = process.env.N8N_API_KEY || '';
const WORKFLOWS_DIR = path.join(__dirname, '..', 'workflows');

async function request(method, p, body) {
  return new Promise((resolve, reject) => {
    const url = new URL(N8N_URL + p);
    const data = body ? JSON.stringify(body) : null;
    const req = http.request(url, {
      method,
      headers: {
        'Content-Type': 'application/json',
        ...(API_KEY ? { 'X-N8N-API-KEY': API_KEY } : {})
      }
    }, res => {
      let chunks = '';
      res.on('data', c => chunks += c);
      res.on('end', () => {
        try { resolve({ status: res.statusCode, body: JSON.parse(chunks || '{}') }); }
        catch (e) { resolve({ status: res.statusCode, body: chunks }); }
      });
    });
    req.on('error', reject);
    if (data) req.write(data);
    req.end();
  });
}

(async () => {
  const files = fs.readdirSync(WORKFLOWS_DIR).filter(f => f.endsWith('.json')).sort();
  console.log(`Bulunan workflow dosyaları: ${files.length}`);
  for (const f of files) {
    const wf = JSON.parse(fs.readFileSync(path.join(WORKFLOWS_DIR, f), 'utf8'));
    console.log(`  ⬆️  ${wf.name} (${f}) ...`);
    const res = await request('POST', '/api/v1/workflows', wf);
    if (res.status >= 200 && res.status < 300) {
      console.log(`      ✅ Import edildi (id=${res.body.id || '?'} , active=${wf.active})`);
    } else {
      console.log(`      ⚠️  HTTP ${res.status}: ${JSON.stringify(res.body).slice(0, 400)}`);
    }
  }
  console.log('Tamam.');
})();
