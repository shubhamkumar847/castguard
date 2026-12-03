import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import handler from '../../api/proxy.mjs';

function createMockRes() {
  const headers = {};
  let statusCode = 200;
  let body = null;
  const res = {
    setHeader(name, value) {
      headers[name.toLowerCase()] = value;
    },
    status(code) {
      statusCode = code;
      return res;
    },
    json(payload) {
      body = payload;
      return res;
    },
    get statusCode() {
      return statusCode;
    },
    get body() {
      return body;
    },
    get headers() {
      return headers;
    },
  };
  return res;
}

describe('Vercel server-side API proxy (api/proxy.mjs)', () => {
  const origUrl = process.env.CASTGUARD_BACKEND_URL;
  const origKey = process.env.CASTGUARD_API_KEY;

  beforeEach(() => {
    process.env.CASTGUARD_BACKEND_URL = 'https://castguard-api.onrender.com';
    process.env.CASTGUARD_API_KEY = 'server-only-demo-secret-key';
  });

  afterEach(() => {
    if (origUrl === undefined) delete process.env.CASTGUARD_BACKEND_URL;
    else process.env.CASTGUARD_BACKEND_URL = origUrl;
    if (origKey === undefined) delete process.env.CASTGUARD_API_KEY;
    else process.env.CASTGUARD_API_KEY = origKey;
    vi.restoreAllMocks();
  });

  it('rejects unknown or traversal paths with 404 without calling upstream', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch');
    const res = createMockRes();
    await handler({ method: 'GET', query: { path: '../etc/passwd' }, headers: {} }, res);
    expect(res.statusCode).toBe(404);
    expect(res.body.code).toBe('HTTP_404');
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it('rejects disallowed HTTP methods with 405', async () => {
    const res = createMockRes();
    await handler({ method: 'POST', query: { path: 'v1/health' }, headers: {} }, res);
    expect(res.statusCode).toBe(405);
    expect(res.body.code).toBe('HTTP_405');
  });

  it('returns 503 when CASTGUARD_BACKEND_URL is missing', async () => {
    delete process.env.CASTGUARD_BACKEND_URL;
    const res = createMockRes();
    await handler({ method: 'GET', query: { path: 'v1/cases' }, headers: {} }, res);
    expect(res.statusCode).toBe(503);
    expect(res.body.code).toBe('BACKEND_NOT_CONFIGURED');
  });

  it('injects server-side Authorization header and never leaks key in response', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ state: 'ABSTAIN', p_bust: null, abstained: true }), {
        status: 200,
        headers: { 'x-correlation-id': 'cid-proxy-1' },
      }),
    );

    const res = createMockRes();
    await handler(
      {
        method: 'POST',
        query: { path: 'v1/reliability/score' },
        headers: {
          'x-correlation-id': 'cid-proxy-1',
          authorization: 'Bearer browser-attacker-token',
          cookie: 'session=secret',
        },
        body: { case_id: 'CASE-TEESTA-DEMO-001' },
      },
      res,
    );

    expect(res.statusCode).toBe(200);
    expect(res.headers['x-correlation-id']).toBe('cid-proxy-1');
    expect(res.headers['cache-control']).toBe('no-store');
    expect(fetchMock).toHaveBeenCalledTimes(1);

    const [targetUrl, init] = fetchMock.mock.calls[0];
    expect(targetUrl).toBe('https://castguard-api.onrender.com/api/v1/reliability/score');
    const sentHeaders = init.headers;
    expect(sentHeaders.Authorization).toBe('Bearer server-only-demo-secret-key');
    expect(sentHeaders.cookie).toBeUndefined();
    expect(JSON.stringify(res.body)).not.toContain('server-only-demo-secret-key');
  });

  it('sanitizes upstream network errors as 502 without leaking backend URL', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('connect ECONNREFUSED'));
    const res = createMockRes();
    await handler({ method: 'GET', query: { path: 'v1/health' }, headers: {} }, res);
    expect(res.statusCode).toBe(502);
    expect(res.body.code).toBe('BAD_GATEWAY');
    expect(JSON.stringify(res.body)).not.toContain('onrender.com');
    expect(JSON.stringify(res.body)).not.toContain('server-only-demo-secret-key');
  });
});
