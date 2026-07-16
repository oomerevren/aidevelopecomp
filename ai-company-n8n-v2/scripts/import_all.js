#!/usr/bin/env node
/**
 * 101 workflow'u n8n REST API uzerinden tek seferde import eder.
 * Once npm run start ile n8n'i calistirin, sahibi hesap olusturun,
 * Settings > API > Create API Key ile anahtar alin, sonra:
 *   N8N_API_KEY=xxx node scripts/import_all.js
 */
const fs = require('fs');
const path = require('path');
const http = require('http');
const ROOT = path.join(__dirname, '..');
const N8N_URL = process.env.N8N_URL || 'http://127.0.0.1:5678';
const API_KEY = process.env.N8N_API_KEY;

async function request(method, p, body) {
  return new Promise((resolve, reject) => {
    const url = new URL(N8N_URL + p);
    const data = body ? JSON.stringify(body) : null;
    const req = http.request(url, {
      method,
      headers: Object.assign(
        { 'Content-Type': 'application/json' },
        API_KEY ? { 'X-N8N-API-KEY': API_KEY } : {}
      )
    }, res => {
      let ch = '';
      res.on('data', c => ch += c);
      res.on('end', () => {
        try { resolve({ status: res.statusCode, body: JSON.parse(ch || '{}') }); }
        catch { resolve({ status: res.statusCode, body: ch }); }
      });
    });
    req.on('error', reject);
    if (data) req.write(data);
    req.end();
  });
}

(async () => {
  if (!API_KEY) { console.log('Set N8N_API_KEY env var. UI\'dan Settings > API > Create.'); process.exit(1); }
  const dirs = fs.readdirSync(ROOT).filter(f => fs.statSync(path.join(ROOT,f)).isDirectory() && !f.startsWith('.') && !['node_modules','projects','logs','scripts','shared','mcp_local'].includes(f));
  let ok = 0, fail = 0;
  for (const d of dirs) {
    const files = fs.readdirSync(path.join(ROOT,d)).filter(f=>f.endsWith('.json'));
    for (const f of files) {
      const wf = JSON.parse(fs.readFileSync(path.join(ROOT,d,f),'utf8'));
      const res = await request('POST', '/api/v1/workflows', wf);
      if (res.status >= 200 && res.status < 300) {
        console.log('✅', wf.name);
        ok++;
      } else {
        console.log('❌', wf.name, 'HTTP', res.status, JSON.stringify(res.body).slice(0,200));
        fail++;
      }
    }
  }
  console.log(`\nDone. success=${ok} fail=${fail}`);
})();
