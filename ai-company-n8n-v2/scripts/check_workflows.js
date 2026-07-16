#!/usr/bin/env node
// JSON validasyon + baglanti tutarlilik kontrolu
const fs = require('fs');
const path = require('path');
const ROOT = __dirname + '/..';
let total = 0, errs = 0, nodes = 0, conns = 0;
const dirs = fs.readdirSync(ROOT).filter(d => {
  const p = path.join(ROOT,d);
  return fs.statSync(p).isDirectory() && !d.startsWith('.') && !['node_modules','projects','logs','scripts','shared','mcp_local','examples','credentials'].includes(d);
});
for (const d of dirs) {
  for (const f of fs.readdirSync(path.join(ROOT,d)).filter(x=>x.endsWith('.json'))) {
    total++;
    try {
      const wf = JSON.parse(fs.readFileSync(path.join(ROOT,d,f),'utf8'));
      const nodeNames = new Set(wf.nodes.map(n => n.name));
      nodes += wf.nodes.length;
      for (const [from, targets] of Object.entries(wf.connections)) {
        if (!nodeNames.has(from)) { console.error('❌', f, 'missing source node:', from); errs++; }
        for (const out of targets.main || []) {
          for (const t of out || []) {
            if (!nodeNames.has(t.node)) { console.error('❌', f, 'missing target node:', t.node); errs++; }
            conns++;
          }
        }
      }
      if (!wf.nodes.find(n => n.name === 'Normalize Input')) { console.error('⚠️', f, 'no Normalize node'); }
    } catch(e) { console.error('❌ parse error:',f,e.message); errs++; }
  }
}
console.log('Total workflows:', total);
console.log('Total nodes:', nodes);
console.log('Total connections:', conns);
console.log('Errors:', errs);
process.exit(errs ? 1 : 0);
