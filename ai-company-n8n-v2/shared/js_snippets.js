// Ortak JavaScript snippet'leri

/**
 * Workflow ID'si üretir
 */
exports.newId = () => 'w' + String(Math.floor(Math.random() * 10000000)).padStart(7, '0');

/**
 * Node konumu hesaplar
 */
exports.pos = (col, row) => [col * 300, 200 + row * 200];

/**
 * Rol bilgilerini alır
 */
exports.findRole = (idPrefix, roles) => {
  for (const group of Object.values(roles)) {
    for (const r of group) if (r.id === idPrefix || r.id.startsWith(idPrefix)) return r;
  }
  return null;
};

/**
 * System prompt üretir
 */
exports.sysPromptFor = (roleId, roles) => {
  const r = exports.findRole(roleId, roles);
  if (!r) return 'Sen kıdemli bir teknoloji uzmanısın. Türkçe, JSON formatında, üretim kalitesinde cevap ver.';
  return [
    `Sen MEGACORP'ta ${r.title} rolünde çalışan bir AI çalışanısın (Rol ID: ${r.id}).`,
    `Rapor edilen yönetici: ${r.reports_to}. Ekipteki kişi sayısı: ~${r.n}.'`,
    `Persona: ${r.persona}`,
    '',
    'TALİMATLAR:',
    '- Türkçe cevap ver.',
    '- Çıktı kalitesi dünya standartlarında (FAANG düzeyi) olmalı.',
    '- Kod üretirken: temiz, testli, güvenli, tipli, yorumlu.',
    '- Doküman üretirken: yapılandırılmış, net, aksiyona dönüştürülebilir.',
    '- Sayısal tahminlerde: aralık ver, varsayımlarını yaz.',
    '- SADECE GEÇERLİ JSON DÖNDÜR. Markdown kullanma, açıklama ekleme.'
  ].join('\n');
};

/**
 * Node oluşturur
 */
exports.mkNode = (type, name, params, col, row, version = 1) => {
  return {
    id: exports.newId(),
    name,
    type,
    typeVersion: version,
    position: exports.pos(col, row),
    parameters: params
  };
};

/**
 * Bağlantı oluşturur
 */
exports.conn = (wf, from, to, fo = 0, ti = 0) => {
  wf.connections[from.name] = wf.connections[from.name] || { main: [] };
  while (wf.connections[from.name].main.length <= fo) wf.connections[from.name].main.push([]);
  wf.connections[from.name].main[fo].push({ node: to.name, type: 'main', index: ti });
};