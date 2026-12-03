/**
 * Server-side Vercel API proxy for CASTGUARD.
 *
 * Keeps CASTGUARD_API_KEY strictly on the server (never shipped to the browser
 * bundle) and enforces an explicit endpoint + method allowlist to prevent SSRF.
 */

const ALLOWED_ROUTES = new Map([
  ['v1/health', ['GET']],
  ['v1/cases', ['GET']],
  ['v1/reliability/readiness', ['GET']],
  ['v1/metadata/contract', ['GET']],
  ['v1/metadata/data-ml-status', ['GET']],
  ['v1/reliability/score', ['POST']],
  ['v1/ml/area-error-v21', ['POST']],
  ['v1/ml/synthetic-preview', ['POST']],
]);

const SAFE_CID_RE = /^[A-Za-z0-9._-]{1,64}$/;

function resolveBackendOrigin(rawUrl) {
  const trimmed = String(rawUrl ?? '').trim().replace(/\/+$/, '');
  if (!trimmed) {
    return null;
  }
  try {
    const parsed = new URL(trimmed);
    if (
      (parsed.protocol === 'http:' || parsed.protocol === 'https:') &&
      !parsed.username &&
      !parsed.password
    ) {
      return `${parsed.origin}${parsed.pathname.replace(/\/+$/, '')}`;
    }
  } catch {
    return null;
  }
  return null;
}

function normalizeProxyPath(rawPath) {
  const value = Array.isArray(rawPath) ? rawPath[0] : rawPath;
  const cleaned = String(value ?? '')
    .trim()
    .replace(/^\/+/, '')
    .replace(/\/+$/, '');
  if (!cleaned || cleaned.includes('..') || cleaned.includes('?') || cleaned.includes('#')) {
    return null;
  }
  return cleaned;
}

function sendJsonError(res, status, code, message, correlationId = 'proxy') {
  res.status(status).json({
    status: 'error',
    code,
    message,
    correlation_id: correlationId,
    details: [],
  });
}

export default async function handler(req, res) {
  const rawCid = req.headers?.['x-correlation-id'];
  const correlationId =
    typeof rawCid === 'string' && SAFE_CID_RE.test(rawCid.trim()) ? rawCid.trim() : 'proxy';

  const routePath = normalizeProxyPath(req.query?.path);
  if (!routePath || !ALLOWED_ROUTES.has(routePath)) {
    return sendJsonError(res, 404, 'HTTP_404', 'Endpoint not found.', correlationId);
  }

  const method = String(req.method ?? 'GET').toUpperCase();
  const allowedMethods = ALLOWED_ROUTES.get(routePath);
  if (!allowedMethods.includes(method)) {
    return sendJsonError(res, 405, 'HTTP_405', 'Method not allowed.', correlationId);
  }

  const backendOrigin = resolveBackendOrigin(process.env.CASTGUARD_BACKEND_URL);
  if (!backendOrigin) {
    return sendJsonError(
      res,
      503,
      'BACKEND_NOT_CONFIGURED',
      'CASTGUARD backend proxy URL is not configured.',
      correlationId,
    );
  }

  const upstreamHeaders = {
    Accept: 'application/json',
    'X-Correlation-ID': correlationId,
  };
  const apiKey = String(process.env.CASTGUARD_API_KEY ?? '').trim();
  if (apiKey) {
    upstreamHeaders.Authorization = `Bearer ${apiKey}`;
  }

  let body;
  if (method === 'POST') {
    upstreamHeaders['Content-Type'] = 'application/json';
    if (req.body === undefined || req.body === null) {
      body = '{}';
    } else if (typeof req.body === 'string') {
      body = req.body;
    } else {
      body = JSON.stringify(req.body);
    }
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);

  try {
    const upstreamRes = await fetch(`${backendOrigin}/api/${routePath}`, {
      method,
      headers: upstreamHeaders,
      body,
      signal: controller.signal,
    });

    const upstreamCid = upstreamRes.headers?.get?.('x-correlation-id');
    if (upstreamCid) {
      res.setHeader('X-Correlation-ID', upstreamCid);
    }
    res.setHeader('Cache-Control', 'no-store');

    const rawText = await upstreamRes.text();
    let parsed;
    try {
      parsed = rawText ? JSON.parse(rawText) : {};
    } catch {
      return sendJsonError(
        res,
        502,
        'BAD_GATEWAY',
        'Upstream backend returned a non-JSON response.',
        upstreamCid || correlationId,
      );
    }
    return res.status(upstreamRes.status).json(parsed);
  } catch (err) {
    const isTimeout = err && typeof err === 'object' && err.name === 'AbortError';
    return sendJsonError(
      res,
      isTimeout ? 504 : 502,
      isTimeout ? 'GATEWAY_TIMEOUT' : 'BAD_GATEWAY',
      isTimeout ? 'Upstream backend request timed out.' : 'Unable to reach upstream backend.',
      correlationId,
    );
  } finally {
    clearTimeout(timer);
  }
}
