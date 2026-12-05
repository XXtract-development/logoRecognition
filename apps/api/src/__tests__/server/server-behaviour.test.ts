/**
 * Boots the real server (src/main.ts) and pins its externally visible HTTP, WebSocket and
 * Socket.IO behaviour, so a framework upgrade cannot change it unnoticed.
 */
import { existsSync, mkdirSync, rmSync, writeFileSync } from 'fs';
import http from 'http';
import net, { AddressInfo } from 'net';
import path from 'path';
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import WebSocket from 'ws';

// The global test setup mocks these; here the real wiring is the subject.
vi.unmock('../../services/websocket-manager');
vi.unmock('../../services/socket-io-manager');
vi.unmock('../../middleware/auth');

// Only the user store and token check are faked; routes, cookies and serialisation are real.
vi.mock('../../services/auth', async (importOriginal) => {
  const user = { id: 'u1', userId: 'u1', email: 'a@example.com', role: 'ADMIN', name: 'A', company: null, isActive: true };
  return {
    ...(await importOriginal<typeof import('../../services/auth')>()),
    login: async () => ({
      success: true,
      user: { ...user, notInSchema: 'must be stripped' },
      tokens: { accessToken: 'access.token', refreshToken: 'refresh.token', expiresIn: 900 },
    }),
    verifyToken: (token: string) => (token === 'access.token' ? user : null),
    getUserById: async () => user,
  };
});

const publicDir = path.resolve(__dirname, '../../../public');
const createdPublicDir = !existsSync(publicDir);
const TEST_KEY = 'server-behaviour-test-key';
let port = 0;
let ipCounter = 0;

function freePort(): Promise<number> {
  return new Promise((resolve) => {
    const server = net.createServer().listen(0, '127.0.0.1', () => {
      const { port: p } = server.address() as AddressInfo;
      server.close(() => resolve(p));
    });
  });
}

interface Reply {
  status: number;
  headers: http.IncomingHttpHeaders;
  body: string;
}

/** Raw request (no URL normalisation). Each call is its own client address unless one is given. */
function request(
  method: string,
  url: string,
  options: { headers?: Record<string, string>; body?: string | Buffer } = {}
): Promise<Reply> {
  ipCounter += 1;
  const headers: Record<string, string> = {
    'x-forwarded-for': `10.1.${Math.floor(ipCounter / 250)}.${(ipCounter % 250) + 1}`,
    ...options.headers,
  };
  if (options.body !== undefined) headers['content-length'] = String(Buffer.byteLength(options.body));
  return new Promise((resolve, reject) => {
    const req = http.request({ host: '127.0.0.1', port, method, path: url, headers, agent: false }, (res) => {
      const chunks: Buffer[] = [];
      res.on('data', (c) => chunks.push(c));
      res.on('end', () =>
        resolve({ status: res.statusCode!, headers: res.headers, body: Buffer.concat(chunks).toString() })
      );
    });
    req.on('error', reject);
    req.end(options.body);
  });
}

const json = (body: unknown) => ({
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify(body),
});

/** Status plus error body without the per-request fields. */
function errorShape(reply: Reply) {
  const parsed = JSON.parse(reply.body);
  if (parsed.error) {
    delete parsed.error.timestamp;
    delete parsed.error.requestId;
  }
  return { status: reply.status, body: parsed };
}

function stableHeaders(headers: http.IncomingHttpHeaders) {
  const volatile = ['date', 'etag', 'last-modified', 'content-length', 'x-request-id', 'x-ratelimit-reset', 'x-trace-id', 'x-span-id', 'traceparent', 'x-response-time'];
  return Object.fromEntries(
    Object.entries(headers)
      .filter(([k]) => !volatile.includes(k))
      .sort(([a], [b]) => a.localeCompare(b))
  );
}

async function multipart(file: Buffer, headers: Record<string, string>) {
  const form = new FormData();
  form.append('file', new Blob([file]), 'x.png');
  const encoded = new Response(form);
  return request('POST', '/api/v1/pipeline/logo-scans', {
    headers: { 'content-type': encoded.headers.get('content-type')!, ...headers },
    body: Buffer.from(await encoded.arrayBuffer()),
  });
}

beforeAll(async () => {
  mkdirSync(publicDir, { recursive: true });
  writeFileSync(path.join(publicDir, 'index.html'), '<!doctype html><title>spa</title>');
  writeFileSync(path.join(publicDir, 'asset-520.txt'), 'static asset');
  port = await freePort();
  Object.assign(process.env, {
    PORT: String(port),
    HOST: '127.0.0.1',
    RATE_LIMIT_MAX: '40',
    LOGO_PIPELINE_KEYS_EXTRA: `behaviour:${TEST_KEY}`,
    LEGACY_DETECTION_API_KEY: TEST_KEY,
  });
  delete process.env.REDIS_URL;
  delete process.env.CORS_ORIGIN;
  await import('../../main');
  for (let i = 0; i < 100; i++) {
    try {
      await request('GET', '/api');
      // Socket.IO is attached right after listen resolves.
      await new Promise((r) => setTimeout(r, 200));
      return;
    } catch {
      await new Promise((r) => setTimeout(r, 100));
    }
  }
  throw new Error('server did not start');
}, 60000);

afterAll(() => {
  if (createdPublicDir) rmSync(publicDir, { recursive: true, force: true });
});

describe('HTTP behaviour', () => {
  it('answers /api with service info', async () => {
    const reply = await request('GET', '/api');
    expect(reply.status).toBe(200);
    expect(JSON.parse(reply.body)).toMatchObject({ service: 'Logo Recognition API Gateway', health: '/health' });
  });

  it('answers /health', async () => {
    const reply = await request('GET', '/health');
    expect(reply.status).toBe(200);
    expect(Object.keys(JSON.parse(reply.body)).sort()).toMatchInlineSnapshot(`
      [
        "status",
        "timestamp",
      ]
    `);
  });

  it('sends the same response headers', async () => {
    expect(stableHeaders((await request('GET', '/api')).headers)).toMatchInlineSnapshot(`
      {
        "access-control-allow-credentials": "true",
        "connection": "close",
        "content-security-policy": "default-src 'self';img-src 'self' data: https: blob:;script-src 'self' 'unsafe-inline';style-src 'self' 'unsafe-inline';connect-src 'self' ws: wss: http://localhost:3000;font-src 'self' data:;worker-src 'self' blob:;base-uri 'self';form-action 'self';frame-ancestors 'self';object-src 'none';script-src-attr 'none';upgrade-insecure-requests",
        "content-type": "application/json; charset=utf-8",
        "cross-origin-opener-policy": "same-origin",
        "cross-origin-resource-policy": "same-origin",
        "origin-agent-cluster": "?1",
        "referrer-policy": "no-referrer",
        "strict-transport-security": "max-age=15552000; includeSubDomains",
        "vary": "Origin",
        "x-content-type-options": "nosniff",
        "x-dns-prefetch-control": "off",
        "x-download-options": "noopen",
        "x-frame-options": "SAMEORIGIN",
        "x-permitted-cross-domain-policies": "none",
        "x-ratelimit-limit": "40",
        "x-ratelimit-remaining": "39",
        "x-xss-protection": "0",
      }
    `);
  });

  it('answers a CORS preflight for the allowed origin', async () => {
    const reply = await request('OPTIONS', '/api/v1/pipeline/logo-scans', {
      headers: { origin: 'http://localhost:3000', 'access-control-request-method': 'DELETE' },
    });
    expect(reply.status).toBe(204);
    expect(reply.headers['access-control-allow-origin']).toBe('http://localhost:3000');
    expect(reply.headers['access-control-allow-methods']).toMatchInlineSnapshot(`"GET, POST, PUT, DELETE, PATCH, OPTIONS"`);
    expect(reply.headers['access-control-allow-credentials']).toBe('true');
  });

  it('does not allow an unknown origin', async () => {
    const reply = await request('GET', '/api', { headers: { origin: 'http://elsewhere.example' } });
    expect(reply.headers['access-control-allow-origin']).toBeUndefined();
  });

  it('limits per forwarded client address', async () => {
    const one = { headers: { 'x-forwarded-for': '10.9.9.9' } };
    let last = await request('GET', '/api', one);
    expect(last.headers['x-ratelimit-limit']).toBe('40');
    for (let i = 0; i < 40; i++) last = await request('GET', '/api', one);
    expect(last.headers['retry-after']).toBeDefined();
    expect(errorShape(last)).toMatchInlineSnapshot(`
      {
        "body": {
          "error": {
            "code": "RATE_LIMIT_EXCEEDED",
            "message": "Too many requests, please slow down",
          },
        },
        "status": 429,
      }
    `);
    expect((await request('GET', '/api')).status).toBe(200);
  });

  it('lets a DELETE with JSON content type and no body reach its route', async () => {
    const reply = await request('DELETE', '/api/v1/training/categories/abc', {
      headers: { 'content-type': 'application/json' },
    });
    expect(reply.status).toBe(401);
  });

  it('refuses a DELETE that announces an empty JSON body', async () => {
    const reply = await request('DELETE', '/api/v1/training/categories/abc', {
      headers: { 'content-type': 'application/json', 'content-length': '0' },
    });
    expect(reply.status).toBe(400);
  });

  it('reads a semicolon as the start of the query string', async () => {
    expect((await request('GET', '/api;x=1')).body).toBe((await request('GET', '/api')).body);
  });

  it('parses a suffixed JSON content type', async () => {
    const reply = await request('POST', '/api/v1/auth/logout', {
      headers: { 'content-type': 'application/json-patch+json' },
      body: '{}',
    });
    expect(reply.status).toBe(200);
  });

  it('takes over a supplied request id', async () => {
    const reply = await request('POST', '/api/v1/pipeline/logo-scans', { headers: { 'x-request-id': 'req-520' } });
    expect(reply.status).toBe(401);
    expect(JSON.parse(reply.body).error.requestId).toBe('req-520');
  });

  it.each([
    ['missing body fields', 'POST', '/api/v1/auth/login', json({})],
    ['wrong body type', 'POST', '/api/v1/auth/login', json('text')],
    ['malformed JSON', 'POST', '/api/v1/auth/login', { headers: { 'content-type': 'application/json' }, body: '{' }],
    ['empty JSON body', 'POST', '/api/v1/auth/login', { headers: { 'content-type': 'application/json' }, body: '' }],
    ['unknown media type', 'POST', '/api/v1/auth/login', { headers: { 'content-type': 'application/x-nope' }, body: 'x' }],
    ['JSON content type with charset', 'POST', '/api/v1/auth/login', { headers: { 'content-type': 'application/json; charset=utf-8' }, body: '{}' }],
    ['DELETE with JSON content type and no body', 'DELETE', '/api/v1/categories/abc', { headers: { 'content-type': 'application/json' } }],
    ['unknown API route', 'GET', '/api/v1/nothing-here', {}],
    ['legacy detect without key', 'POST', '/detect', json({})],
    ['legacy detect with bad body', 'POST', '/detect', { headers: { 'content-type': 'application/json', 'x-api-key': TEST_KEY }, body: '{}' }],
  ] as const)('keeps the error response for %s', async (_name, method, url, options) => {
    expect(errorShape(await request(method, url, options))).toMatchSnapshot();
  });

  it('parses a multipart upload and rejects a file that is no image', async () => {
    const reply = await multipart(Buffer.from('not an image'), { 'x-api-key': TEST_KEY });
    expect(errorShape(reply)).toMatchInlineSnapshot(`
      {
        "body": {
          "error": {
            "code": "INVALID_IMAGE",
            "message": "Only png and jpeg images are accepted",
          },
        },
        "status": 400,
      }
    `);
  });

  it('rejects a multipart file above the size limit', async () => {
    const reply = await multipart(Buffer.alloc(11 * 1024 * 1024), { 'x-api-key': TEST_KEY });
    expect(errorShape(reply)).toMatchInlineSnapshot(`
      {
        "body": {
          "error": {
            "code": "IMAGE_TOO_LARGE",
            "message": "Image exceeds 10485760 bytes",
          },
        },
        "status": 413,
      }
    `);
  });
});

describe('cookie sign-in', () => {
  const cookie = { headers: { cookie: 'access_token=access.token' } };
  // @fastify/cookie 11 adds Max-Age=0 when clearing; Expires in 1970 already removes the cookie.
  const cleared = (reply: Reply) =>
    ([] as string[]).concat(reply.headers['set-cookie'] ?? []).map((c) => c.replace('Max-Age=0; ', ''));

  it('sets the login cookies and serialises the response by schema', async () => {
    const reply = await request('POST', '/api/v1/auth/login', json({ email: 'a@example.com', password: 'x' }));
    expect(reply.status).toBe(200);
    expect(reply.body).toMatchInlineSnapshot(`"{"success":true,"user":{"id":"u1","email":"a@example.com","role":"ADMIN","name":"A","company":null},"expiresIn":900}"`);
    expect(String(reply.headers['set-cookie']).replace(/Expires=[^;,]+,[^;]+/g, 'Expires=*')).toMatchInlineSnapshot(`"access_token=access.token; Max-Age=86400; Path=/; HttpOnly; SameSite=Lax,refresh_token=refresh.token; Max-Age=604800; Path=/; HttpOnly; SameSite=Lax"`);
  });

  it('clears the cookies on logout', async () => {
    expect(cleared(await request('POST', '/api/v1/auth/logout'))).toMatchInlineSnapshot(`
      [
        "access_token=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 GMT",
        "refresh_token=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 GMT",
      ]
    `);
  });

  it('clears a bad cookie from /auth/me without adding SameSite', async () => {
    const reply = await request('GET', '/api/v1/auth/me', { headers: { cookie: 'access_token=bad' } });
    expect(reply.status).toBe(401);
    expect(cleared(reply)).toEqual(['access_token=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 GMT']);
  });

  it('accepts the cookie as sign-in', async () => {
    const me = await request('GET', '/api/v1/auth/me', cookie);
    expect(me.status).toBe(200);
    expect(me.body).toMatchInlineSnapshot(`"{"success":true,"user":{"id":"u1","email":"a@example.com","name":"A","role":"ADMIN","company":null}}"`);
    expect((await request('GET', '/api/v1/auth/me')).status).toBe(401);
  });

  it('refuses a bad cookie on a protected route and clears it', async () => {
    const reply = await request('GET', '/api/v1/annotations', { headers: { cookie: 'access_token=bad' } });
    expect(errorShape(reply)).toMatchInlineSnapshot(`
      {
        "body": {
          "error": {
            "code": "INVALID_TOKEN",
            "message": "Invalid or expired authentication token",
          },
        },
        "status": 401,
      }
    `);
    expect(cleared(reply)).toMatchInlineSnapshot(`
      [
        "access_token=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 GMT",
      ]
    `);
  });
});

describe('schema-backed responses', () => {
  it('serialises /health', async () => {
    const reply = await request('GET', '/health');
    expect(reply.body.replace(/\d{4}-\d\d-\d\dT[\d:.]+Z/g, '*')).toMatchInlineSnapshot(`"{"status":"ok","timestamp":"*"}"`);
  });

  it('serialises the dashboard statistics', async () => {
    await request('POST', '/api/v1/stats/demo');
    const reply = await request('GET', '/api/v1/stats');
    const body = JSON.parse(reply.body);
    expect(Object.keys(body)).toMatchInlineSnapshot(`
      [
        "stats",
        "recentActivity",
        "timestamp",
      ]
    `);
    expect(body.stats).toMatchInlineSnapshot(`
      {
        "averageTime": 1.11,
        "successRate": 100,
        "todayCount": 5,
        "totalRecognitions": 5,
      }
    `);
    expect(Object.keys(body.recentActivity[0])).toMatchInlineSnapshot(`
      [
        "key",
        "image",
        "logos",
        "confidence",
        "time",
        "timestamp",
      ]
    `);
  });
});

describe('static files', () => {
  it('serves an asset with the same headers', async () => {
    const reply = await request('GET', '/asset-520.txt');
    expect(reply.status).toBe(200);
    expect(reply.body).toBe('static asset');
    expect(stableHeaders(reply.headers)).toMatchInlineSnapshot(`
      {
        "accept-ranges": "bytes",
        "access-control-allow-credentials": "true",
        "cache-control": "public, max-age=0",
        "connection": "close",
        "content-security-policy": "default-src 'self';img-src 'self' data: https: blob:;script-src 'self' 'unsafe-inline';style-src 'self' 'unsafe-inline';connect-src 'self' ws: wss: http://localhost:3000;font-src 'self' data:;worker-src 'self' blob:;base-uri 'self';form-action 'self';frame-ancestors 'self';object-src 'none';script-src-attr 'none';upgrade-insecure-requests",
        "content-type": "text/plain; charset=utf-8",
        "cross-origin-opener-policy": "same-origin",
        "cross-origin-resource-policy": "same-origin",
        "origin-agent-cluster": "?1",
        "referrer-policy": "no-referrer",
        "strict-transport-security": "max-age=15552000; includeSubDomains",
        "vary": "Origin",
        "x-content-type-options": "nosniff",
        "x-dns-prefetch-control": "off",
        "x-download-options": "noopen",
        "x-frame-options": "SAMEORIGIN",
        "x-permitted-cross-domain-policies": "none",
        "x-ratelimit-limit": "40",
        "x-ratelimit-remaining": "39",
        "x-xss-protection": "0",
      }
    `);
  });

  it('answers HEAD without a body', async () => {
    const reply = await request('HEAD', '/asset-520.txt');
    expect([reply.status, reply.body, reply.headers['content-length']]).toEqual([200, '', '12']);
  });

  it('answers 304 for a matching etag', async () => {
    const first = await request('GET', '/asset-520.txt');
    const reply = await request('GET', '/asset-520.txt', { headers: { 'if-none-match': first.headers.etag! } });
    expect(reply.status).toBe(304);
  });

  it.each(['/', '/index.html', '/dashboard/training', '/missing.js'])('serves the web page for %s', async (url) => {
    const reply = await request('GET', url);
    expect(reply.status).toBe(200);
    expect(reply.body).toContain('<title>spa</title>');
  });

  it.each(['/..%2fpackage.json', '/%2e%2e/package.json', '/..%5cpackage.json'])(
    'never serves a file outside the web folder (%s)',
    async (url) => {
      expect((await request('GET', url)).body).not.toContain('@logo-recognition/api');
    }
  );
});

/** Opens a socket, sends the frames and collects `count` incoming messages. */
function converse(url: string, frames: string[], count: number): Promise<string[]> {
  return new Promise((resolve, reject) => {
    const socket = new WebSocket(`ws://127.0.0.1:${port}${url}`);
    const received: string[] = [];
    const timer = setTimeout(() => {
      socket.terminate();
      reject(new Error(`got ${received.length}/${count}: ${received.join(' | ')}`));
    }, 5000);
    socket.on('open', () => frames.forEach((f) => socket.send(f)));
    socket.on('message', (data) => {
      // Client ids and timestamps differ per run; everything else must stay identical.
      received.push(data.toString().replace(/("(?:clientId|timestamp)":)"[^"]*"/g, '$1"*"'));
      if (received.length === count) {
        clearTimeout(timer);
        socket.close();
        resolve(received);
      }
    });
    socket.on('error', reject);
  });
}

describe('WebSocket /api/v1/ws', () => {
  it('answers subscribe, unknown and unreadable messages', async () => {
    const received = await converse(
      '/api/v1/ws',
      [
        JSON.stringify({ type: 'subscribe_recognition' }),
        JSON.stringify({ type: 'subscribe_training', job_id: 'j1' }),
        JSON.stringify({ type: 'subscribe_feedback' }),
        JSON.stringify({ type: 'nope' }),
        'not json',
      ],
      10 // welcome message, 7 replies to the subscriptions, 2 errors
    );
    expect(received).toMatchInlineSnapshot(`
      [
        "{"type":"system","event":"connected","data":{"clientId":"*","message":"Connected to real-time updates"},"timestamp":"*"}",
        "{"type":"system","event":"subscribed","data":{"topic":"recognition:*"},"timestamp":"*"}",
        "{"type":"subscribed","topic":"recognition:*"}",
        "{"type":"system","event":"subscribed","data":{"topic":"training:j1"},"timestamp":"*"}",
        "{"type":"system","event":"subscribed","data":{"topic":"training:*"},"timestamp":"*"}",
        "{"type":"subscribed","topic":"training:j1"}",
        "{"type":"system","event":"subscribed","data":{"topic":"feedback:*"},"timestamp":"*"}",
        "{"type":"subscribed","topic":"feedback:*"}",
        "{"type":"error","message":"Unknown message type"}",
        "{"type":"error","message":"Invalid message format"}",
      ]
    `);
  });

  it('answers ping', async () => {
    const [, pong] = await converse('/api/v1/ws', [JSON.stringify({ type: 'ping' })], 2);
    expect(JSON.parse(pong)).toMatchObject({ type: 'system', event: 'pong' });
  });
});

describe('Socket.IO', () => {
  const eio = '/socket.io/?EIO=4&transport=';

  /** A websocket that keeps every frame it saw, so a test can wait for one. */
  function open(query: string, origin?: string) {
    const socket = new WebSocket(`ws://127.0.0.1:${port}${eio}websocket${query}`, origin ? { origin } : {});
    const frames: string[] = [];
    let failure = '';
    socket.on('message', (data) => frames.push(data.toString()));
    socket.on('error', (error) => (failure = error.message));
    socket.on('close', () => (failure ||= 'closed'));
    return {
      socket,
      state: () => failure || (socket.readyState === WebSocket.OPEN ? 'open' : 'connecting'),
      async frame(prefix: string) {
        await vi.waitFor(() => {
          expect(failure).toBe('');
          expect(frames.map((f) => f.slice(0, prefix.length))).toContain(prefix);
        }, 3000);
        return frames.find((f) => f.startsWith(prefix))!;
      },
    };
  }

  /** Subscribes, lets the real manager broadcast and waits for it on this websocket. */
  async function receivesBroadcast(client: ReturnType<typeof open>) {
    const { socketIOManager } = await import('../../services/socket-io-manager');
    client.socket.send('42["subscribe_training"]');
    await client.frame('42["subscribed"');
    socketIOManager.sendTrainingUpdate({ jobId: 'job-1', status: 'running', progress: 50 });
    expect(await client.frame('42["training_progress"')).toContain('"jobId":"job-1"');
    // The HTTP page that used to follow the 101 arrives a moment later.
    await new Promise((r) => setTimeout(r, 500));
    expect(client.state()).toBe('open');
  }

  it('completes the polling handshake', async () => {
    const reply = await request('GET', `${eio}polling`);
    expect(reply.status).toBe(200);
    expect(reply.body.startsWith('0{')).toBe(true);
  });

  it('serves a direct websocket connection that receives broadcasts', async () => {
    const client = open('');
    await client.frame('0{');
    client.socket.send('40');
    await client.frame('42["connected"');
    await receivesBroadcast(client);
    client.socket.terminate();
  });

  it('upgrades a polling session to websocket and receives broadcasts there', async () => {
    const { sid } = JSON.parse((await request('GET', `${eio}polling`)).body.slice(1));
    await request('POST', `${eio}polling&sid=${sid}`, { body: '40' });
    const client = open(`&sid=${sid}`);
    await vi.waitFor(() => expect(client.state()).toBe('open'));
    client.socket.send('2probe');
    await client.frame('3probe');
    client.socket.send('5');
    await receivesBroadcast(client);
    client.socket.terminate();
  });

  it('accepts a websocket handshake without origin, from its own host or from a listed origin', async () => {
    for (const origin of [undefined, `http://127.0.0.1:${port}`, 'http://localhost:5173']) {
      const client = open('', origin);
      await client.frame('0{');
      await new Promise((r) => setTimeout(r, 300));
      expect([origin, client.state()]).toEqual([origin, 'open']);
      client.socket.terminate();
    }
  });

  it('refuses a websocket handshake from a foreign or unreadable origin and keeps serving', async () => {
    for (const origin of ['https://elsewhere.example', 'null']) {
      const client = open('', origin);
      await vi.waitFor(() => expect(client.state()).not.toBe('connecting'));
      expect([origin, client.state()]).toEqual([origin, 'Unexpected server response: 400']);
    }
    expect((await request('GET', '/api')).status).toBe(200);
  });

  it('gives a foreign origin no CORS access to the polling handshake', async () => {
    const reply = await request('GET', `${eio}polling`, { headers: { origin: 'https://elsewhere.example' } });
    expect(reply.status).toBe(200);
    expect(reply.body.startsWith('0{')).toBe(true);
    expect(reply.headers['access-control-allow-origin']).toBeUndefined();
  });

  it('leaves upgrades on other paths to Fastify', async () => {
    const socket = new WebSocket(`ws://127.0.0.1:${port}/not-a-socket`);
    const error = await new Promise<string>((resolve) => socket.on('error', (e) => resolve(e.message)));
    expect(error).toBe('Unexpected server response: 200');
  });

  it('compares origins by host and by the listed origins', async () => {
    const { isAllowedOrigin, parseOriginList } = await import('../../services/socket-io-manager');
    const listed = parseOriginList('https://a.example, https://b.example');
    expect(listed).toEqual(['https://a.example', 'https://b.example']);
    expect(parseOriginList(undefined)).toEqual(['http://localhost:5173', 'http://localhost:3000']);
    expect(parseOriginList('')).toEqual([]);
    const allowed: [string | undefined, string | undefined][] = [
      [undefined, 'app.example'],
      ['https://b.example', 'app.example'],
      ['http://app.example', 'App.Example:80'],
      ['https://app.example', 'app.example:443'],
      ['https://app.example:8443', 'app.example:8443'],
    ];
    const refused: [string | undefined, string | undefined][] = [
      ['null', 'app.example'],
      ['', 'app.example'],
      ['https://app.example:8443', 'app.example'],
      ['https://app.example.elsewhere.example', 'app.example'],
      ['https://elsewhere.example', undefined],
      ['https://app.example', 'elsewhere@app.example'],
    ];
    for (const [origin, host] of allowed) expect([origin, host, isAllowedOrigin(origin, host, listed)]).toEqual([origin, host, true]);
    for (const [origin, host] of refused) expect([origin, host, isAllowedOrigin(origin, host, listed)]).toEqual([origin, host, false]);
  });
});
