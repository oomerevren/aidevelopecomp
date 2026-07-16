/**
 * MEGACORP-AI OS — Express 5.2.1 API Gateway
 *
 * Sorumluluklar:
 *  - Global asenkron hata yakalama (async routes dahil)
 *  - n8n / LangGraph state'lerine uygun hata kodlari:
 *      400 → invalid input (agent retry ETMEZ)
 *      408 → LLM timeout      (agent retry EDEBILIR)
 *      422 → model/content    (failover'a yol acar)
 *      429 → rate limit       (backoff + retry)
 *      502 → LLM/upstream     (failover)
 *      503 → engine busy      (queue)
 *      500 → beklenmeyen      (escalate)
 *  - Structured JSON hata formati: { error, code, retryable, details, traceId, ts }
 *  - Request-ID (traceId) uret → log → n8n node'larına ilet
 *  - Python engine (port 5679) ile dogrudan HTTP uzerinden konus — boylece
 *    hem Python engine'i tekil source of truth olarak korur, hem Express'i
 *    public-facing gateway olarak konumlandirir.
 *  - Opsiyonel: X-Request-Dedupe ile duplicate request onleme (idempotency)
 *
 * Express 5 onemli not: Express 5, async route'lardaki promise rejection'lari
 * otomatik olarak next(err)'e iletir. Ancak 3rd-party middleware'ler (body-parser,
 * proxy, n8n webhook cagrilari) icin yine de wrapper kullanıyoruz.
 */

const express = require('express');
const http = require('http');
const crypto = require('crypto');
const path = require('path');
const fs = require('fs');

const PORT = parseInt(process.env.MEGACORP_GW_PORT || '5680', 10);
const PY_API = process.env.MEGACORP_PY_API || 'http://127.0.0.1:5679';

const app = express();

// ---------------------------------------------------------------------------
// Basit loglama
// ---------------------------------------------------------------------------
const LOG_DIR = path.join(__dirname, '..', 'logs');
fs.mkdirSync(LOG_DIR, { recursive: true });
const logStream = fs.createWriteStream(path.join(LOG_DIR, 'gateway.log'), { flags: 'a' });
function log(level, msg, meta = {}) {
  const line = JSON.stringify({ ts: new Date().toISOString(), level, msg, ...meta });
  process.stdout.write(line + '\n');
  logStream.write(line + '\n');
}

// ---------------------------------------------------------------------------
// Global middleware
// ---------------------------------------------------------------------------
app.use(express.json({ limit: '8mb' }));
app.use(express.urlencoded({ extended: true, limit: '8mb' }));
app.use((req, res, next) => {
  const traceId = req.headers['x-trace-id'] || crypto.randomUUID();
  req.traceId = traceId;
  res.setHeader('X-Trace-Id', traceId);
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type,X-Trace-Id,Idempotency-Key');
  res.setHeader('Access-Control-Allow-Methods', 'GET,POST,PUT,DELETE,OPTIONS');
  const started = Date.now();
  res.on('finish', () => {
    log('info', 'request', {
      traceId, method: req.method, path: req.path,
      status: res.statusCode, ms: Date.now() - started,
    });
  });
  next();
});
// Express 5 wildcard sözdizimi: /* yerine (.*) kullan
app.options(/.*/, (_req, res) => res.status(204).end());

// Basit rate-limit (in-memory, tek instance icin yeterli)
const rl = new Map();
app.use((req, res, next) => {
  const ip = req.ip || 'unknown';
  const now = Date.now();
  const win = 60_000;  // 1 dk
  const max = 300;
  const key = ip;
  const bucket = rl.get(key) || { count: 0, reset: now + win };
  if (now > bucket.reset) { bucket.count = 0; bucket.reset = now + win; }
  bucket.count++;
  rl.set(key, bucket);
  if (bucket.count > max) {
    return next(new HttpError(429, 'RATE_LIMITED', 'Too many requests', { retryAfterMs: bucket.reset - now }));
  }
  next();
});

// Idempotency key cache (in-memory)
const idem = new Map();
function checkIdempotency(req, res, next) {
  const key = req.headers['idempotency-key'];
  if (!key || req.method !== 'POST') return next();
  if (idem.has(key)) {
    const cached = idem.get(key);
    if (cached.status === 'pending') {
      return next(new HttpError(409, 'DUPLICATE_INFLIGHT', 'Request is already being processed', { key }));
    }
    return res.status(cached.code).set('X-Idempotent-Replay', 'true').json(cached.body);
  }
  idem.set(key, { status: 'pending' });
  req.idemKey = key;
  next();
}

// ---------------------------------------------------------------------------
// Custom Error sinifi + helper
// ---------------------------------------------------------------------------
class HttpError extends Error {
  constructor(status = 500, code = 'INTERNAL_ERROR', message = 'Internal error', details = null, retryable = null) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
    this.retryable = retryable !== null ? retryable : (status >= 500 || status === 408 || status === 429);
  }
}

// Async route wrapper — Express 5 otomatik yapiyor ama guvenlik amacli tutuyoruz
function asyncHandler(fn) {
  return (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);
}

// ---------------------------------------------------------------------------
// Python engine proxy helper — LLM/network hatalarini siniflandir
// ---------------------------------------------------------------------------
function proxy(path, opts = {}) {
  return asyncHandler(async (req, res) => {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), opts.timeout || 120_000);
    const url = PY_API + path;
    try {
      const headers = {
        'Content-Type': 'application/json',
        'X-Trace-Id': req.traceId,
      };
      if (req.headers['idempotency-key']) headers['Idempotency-Key'] = req.headers['idempotency-key'];
      const pyRes = await fetch(url, {
        method: req.method,
        headers,
        body: ['GET','HEAD'].includes(req.method) ? undefined : JSON.stringify(req.body || {}),
        signal: controller.signal,
      });
      const text = await pyRes.text();
      let body;
      try { body = JSON.parse(text); }
      catch { body = { raw: text }; }
      if (req.idemKey) idem.set(req.idemKey, { status: 'done', code: pyRes.status, body });
      res.status(pyRes.status).json(body);
    } catch (err) {
      clearTimeout(timeout);
      if (err.name === 'AbortError') {
        throw new HttpError(504, 'PY_ENGINE_TIMEOUT', 'Python engine timed out', { path }, true);
      }
      if (err.code === 'ECONNREFUSED') {
        throw new HttpError(503, 'PY_ENGINE_DOWN', 'Python engine (port 5679) not reachable', { url }, true);
      }
      throw new HttpError(502, 'PY_ENGINE_ERROR', 'Upstream Python engine error', { message: err.message }, true);
    } finally {
      clearTimeout(timeout);
    }
  });
}

// ---------------------------------------------------------------------------
// Routes
// ---------------------------------------------------------------------------
app.get('/api/health/gateway', (req, res) => {
  res.json({ ok: true, ts: Date.now(), traceId: req.traceId, gw: 'express-5.2.1' });
});

app.post('/api/founder', checkIdempotency, proxy('/api/founder', { timeout: 300_000 }));
app.post('/api/task/:tid/run', checkIdempotency, proxy('/api/task/:tid/run'));
app.get('/api/projects', proxy('/api/projects'));
app.get('/api/projects/:pid', proxy('/api/projects/:pid'));
app.get('/api/events', proxy('/api/events'));
app.get('/api/models/usage', proxy('/api/models/usage'));
app.get('/api/memory', proxy('/api/memory'));
app.get('/api/health', proxy('/api/health'));

// Vector DB / memory health endpoint
app.get('/api/health/vectors', asyncHandler(async (req, res) => {
  // Python engine vector modülünü bir subprocess ile sorgula (dogrudan Python API'ye istek at)
  const pyRes = await fetch(PY_API + '/api/health/vectors');
  const body = await pyRes.json().catch(() => ({ ok: false }));
  res.json(body);
}));

// ---------------------------------------------------------------------------
// 404
// ---------------------------------------------------------------------------
app.use((req, _res, next) => {
  next(new HttpError(404, 'NOT_FOUND', `Route ${req.method} ${req.path} not found`, { path: req.path }, false));
});

// ---------------------------------------------------------------------------
// GLOBAL ASYNC ERROR HANDLER (Express 5 imzasi: err, req, res, next)
// TUM async/sync hatalar buraya duser (LLM timeout, Fetch failed, n8n webhook
// parse hatalari, unhandled rejection, rate-limit vb.)
// ---------------------------------------------------------------------------
app.use((err, req, res, _next) => {
  const traceId = req.traceId || 'unknown';
  // SyntaxError (body-parser JSON parse)
  if (err instanceof SyntaxError && err.status === 400 && 'body' in err) {
    return sendError(res, 400, 'INVALID_JSON', 'Malformed JSON body', { detail: err.message }, false, traceId);
  }
  // Payload too large
  if (err.type === 'entity.too.large') {
    return sendError(res, 413, 'PAYLOAD_TOO_LARGE', 'Request body exceeds 8MB limit', null, false, traceId);
  }
  // Zaten HttpError ise dogrudan kullan
  if (err instanceof HttpError) {
    return sendError(res, err.status, err.code, err.message, err.details, err.retryable, traceId);
  }
  // Abort / fetch / network hatalari
  if (err.name === 'AbortError' || /timeout|fetch failed|network|econnreset|enotfound|eai_/i.test(err.message || '')) {
    return sendError(res, 502, 'UPSTREAM_NETWORK_ERROR', 'Network error talking to upstream service',
      { name: err.name, message: err.message }, true, traceId);
  }
  // Genel fallback
  const is500 = !err.status || err.status >= 500;
  log('error', 'unhandled', { traceId, err: err.message, stack: err.stack });
  return sendError(res, err.status || 500, err.code || 'INTERNAL_ERROR', err.message || 'Internal error',
    process.env.NODE_ENV === 'production' ? null : { stack: err.stack }, is500, traceId);
});

function sendError(res, status, code, message, details, retryable, traceId) {
  const body = {
    error: {
      code,
      message,
      retryable: !!retryable,
      status,
      traceId,
      ts: new Date().toISOString(),
    },
  };
  if (details) body.error.details = details;
  // n8n Code node / LangGraph state icin: status code'u her zaman 200 yapma —
  // hatanin HTTP kodunu koru, ama govdeyi her zaman JSON yap. Agent'lar status
  // koduna bakarak retry/failover/escalate karar verecek.
  if (!res.headersSent) res.status(status);
  res.json(body);
}

// ---------------------------------------------------------------------------
// Process-level hata yakalama (sunucu cokmesin)
// ---------------------------------------------------------------------------
process.on('unhandledRejection', (reason) => {
  log('error', 'unhandledRejection', { reason: String(reason && reason.stack || reason) });
});
process.on('uncaughtException', (err) => {
  log('error', 'uncaughtException', { message: err.message, stack: err.stack });
  // Kritik hata — 300ms sonra duzgun cik
  setTimeout(() => process.exit(1), 300).unref();
});

// ---------------------------------------------------------------------------
// Server baslat
// ---------------------------------------------------------------------------
const server = http.createServer(app);
server.listen(PORT, '127.0.0.1', () => {
  log('info', `MEGACORP-AI OS Express gateway listening on http://127.0.0.1:${PORT} -> Python engine ${PY_API}`);
});

// Graceful shutdown
function shutdown(sig) {
  log('info', `received ${sig}, shutting down...`);
  server.close(() => process.exit(0));
  setTimeout(() => process.exit(1), 5000).unref();
}
process.on('SIGINT', () => shutdown('SIGINT'));
process.on('SIGTERM', () => shutdown('SIGTERM'));

module.exports = { app, HttpError, asyncHandler };
