// SPEC-deferred-cleanup CAP-1 (crashed job stored as failed) and CAP-2 (reference set in the reuse key). ATDD.
// Prisma and Redis are mocked; no database, no network.
vi.unmock('../../middleware/auth');
import Fastify from 'fastify';
import multipart from '@fastify/multipart';
import sharp from 'sharp';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const h = vi.hoisted(() => {
  const store = new Map<string, Buffer | string>();
  const terminal = ['done', 'failed', 'superseded'];
  const redis = {
    store,
    async get(k: string) { const v = store.get(k); return v === undefined ? null : v.toString(); },
    async getBuffer(k: string) { const v = store.get(k); return v === undefined ? null : Buffer.from(v); },
    async setex(k: string, _ttl: number, v: Buffer | string) { store.set(k, v); return 'OK'; },
    async eval(_s: string, _n: number, k: string, v: string) {
      const cur = store.get(k); if (cur && terminal.includes(JSON.parse(cur.toString()).status)) return 0;
      store.set(k, v); return 1;
    },
    async del(k: string) { store.delete(k); return 1; },
  };
  const queue = { jobs: [] as Array<{ name: string; data: any; opts: any }>, waiting: 0, active: 0, failAdd: false };
  const pool = { count: 5, max: new Date('2026-09-01T00:00:00Z') as Date | null, fail: false };
  const fake = { db: null as any };
  const rows = { list: [] as Array<{ id: string; storagePath: string }>, fail: false, hang: false };
  const worker = { failed: null as null | ((job: any, err: Error) => void) };
  const log = { warn: vi.fn(), error: vi.fn(), info: vi.fn(), debug: vi.fn() };
  return { redis, queue, pool, rows, worker, fake, log };
});

vi.mock('bullmq', () => ({
  Queue: class {
    async add(name: string, data: unknown, opts: unknown) { if (h.queue.failAdd) throw new Error('redis down'); h.queue.jobs.push({ name, data, opts }); h.queue.waiting += 1; return {}; }
    async getWaitingCount() { return h.queue.waiting; }
    async getActiveCount() { return h.queue.active; }
    async close() {}
  },
  Worker: class { on(ev: string, fn: any) { if (ev === 'failed') h.worker.failed = fn; return this; } async close() {} },
}));
vi.mock('../../services/pipeline/queue', async (orig) => ({
  ...(await orig<typeof import('../../services/pipeline/queue')>()),
  getRedisConnection: () => h.redis,
}));
vi.mock('../../services/ml-client', () => ({ mlClient: { localizeArtwork: vi.fn(), classifyArtwork: vi.fn() } }));
vi.mock('../../core/logger', () => ({ logger: h.log, createLogger: () => h.log, default: h.log }));
vi.mock('../../core/db', async () => {
  const { makeFakeLogoDb } = await import('../helpers/fake-logo-db');
  h.fake.db = makeFakeLogoDb();
  return {
    default: {
      referenceLogo: {
        findMany: vi.fn(async (args?: any) => {
          if (!args?.select?.storagePath) return [{ t3777Code: 'RECYCLABLE', fieldType: 'PackagingMarkedLabelAccreditationCode' }];
          if (h.rows.fail) throw new Error('db down');
          if (h.rows.hang) return new Promise(() => {});
          return h.rows.list;
        }),
        aggregate: vi.fn(async () => { if (h.pool.fail) throw new Error('db down'); return { _count: h.pool.count, _max: { createdAt: h.pool.max } }; }),
      },
      logoScan: h.fake.db.logoScan,
      logoCurrentImage: h.fake.db.logoCurrentImage,
    },
  };
});

import { logoScanRoutes } from '../../api/v1/logo-scans';
import { runLogoScanJob, registerLogoScanWorker } from '../../services/pipeline/logo-scan-flow';
import { mlClient } from '../../services/ml-client';

const URL = '/api/v1/pipeline/logo-scans';
const KEY = { 'x-api-key': 'test-key-1' };
const KEY2 = { 'x-api-key': 'test-key-2' };
const originalEnv = { ...process.env };
const SHA_A = 'a'.repeat(40);
const SHA_B = 'b'.repeat(40);
const db = () => h.fake.db;
const A = () => [{ id: 'r1', storagePath: 'ref/a.png' }, { id: 'r2', storagePath: 'ref/b.png' }];

async function app() {
  const server = Fastify();
  await server.register(multipart, { limits: { fileSize: 10 * 1024 * 1024, files: 10 } });
  await server.register(logoScanRoutes, { prefix: '/api/v1' });
  return server;
}
const png = (color = '#fff') => sharp({ create: { width: 64, height: 64, channels: 3, background: color } }).png().toBuffer();
type Server = Awaited<ReturnType<typeof app>>;
function post(server: Server, image: Buffer, extra: Array<{ name: string; value: string }> = [], headers = KEY) {
  const boundary = '----t' + Math.random().toString(16).slice(2);
  const chunks: Buffer[] = [];
  for (const p of [...extra, { name: 'file', value: image as any, filename: 'a.png', type: 'image/png' } as any]) {
    chunks.push(Buffer.from(`--${boundary}\r\nContent-Disposition: form-data; name="${p.name}"${p.filename ? `; filename="${p.filename}"` : ''}\r\n${p.type ? `Content-Type: ${p.type}\r\n` : ''}\r\n`));
    chunks.push(Buffer.isBuffer(p.value) ? p.value : Buffer.from(p.value));
    chunks.push(Buffer.from('\r\n'));
  }
  chunks.push(Buffer.from(`--${boundary}--\r\n`));
  return server.inject({ method: 'POST', url: URL, headers: { ...headers, 'content-type': `multipart/form-data; boundary=${boundary}` }, payload: Buffer.concat(chunks) });
}
const get = (server: Server, id: string, headers: Record<string, string> = KEY) => server.inject({ method: 'GET', url: `${URL}/${id}`, headers });
const P = (v = 'P1') => [{ name: 'productId', value: v }];
const field = (name: string, value: string) => ({ name, value });
const classified = () => ({ results: [{ bbox: { x: 0, y: 0, width: 32, height: 32 }, t3777_code: 'RECYCLABLE', confidence: 0.97, method: 'embedding', evidence: {}, reference_version: 'v1' }] });

/** POST + run the worker so the scan ends `done` (or failed when ML is broken). */
async function scan(server: Server, image: Buffer, extra = P(), headers = KEY) {
  const res = await post(server, image, extra, headers);
  const { scanId } = res.json();
  await runLogoScanJob({ scanId });
  return scanId as string;
}

beforeEach(() => {
  process.env.LOGO_PIPELINE_KEYS = 'n8n:test-key-1,other:test-key-2';
  process.env.LOGO_MODEL_VERSION = 'model-1';
  process.env.LOGO_IMAGE_TAG = SHA_A; // spec-scan-reuse-code-version: reuse needs a known code version
  delete process.env.SOURCE_COMMIT;
  h.redis.store.clear(); h.queue.jobs.length = 0; h.queue.waiting = 0; h.queue.active = 0; h.queue.failAdd = false;
  h.pool.count = 5; h.pool.max = new Date('2026-09-01T00:00:00Z'); h.pool.fail = false;
  h.rows.list = A(); h.rows.fail = false; h.rows.hang = false;
  db().scans.length = 0; db().current.length = 0; db().state.missingTable = false; db().state.calls.length = 0;
  Object.values(h.log).forEach(f => f.mockClear());
  vi.mocked(mlClient.localizeArtwork).mockReset().mockResolvedValue({ detections: [{ bbox: { x: 0, y: 0, width: 32, height: 32 } }], truncated: false } as any);
  vi.mocked(mlClient.classifyArtwork).mockReset().mockResolvedValue(classified() as any);
});
afterEach(() => { vi.useRealTimers(); process.env = { ...originalEnv }; });

registerLogoScanWorker();
const row = (id: string) => db().scans.find((r: any) => r.scanId === id)!;
const stateKeyOf = () => [...h.redis.store.keys()].find(k => h.redis.store.get(k)!.toString().startsWith('{'))!;
const redisState = () => JSON.parse(h.redis.store.get(stateKeyOf())!.toString());
async function submit(server: Server) { return (await post(server, await png(), P())).json().scanId as string; }
async function crash(scanId: string, message = 'job stalled more than allowable limit') {
  h.worker.failed!({ id: scanId, data: { scanId } }, new Error(message));
  await new Promise(r => setTimeout(r, 30));
}
// The handler is fire-and-forget: poll instead of trusting a fixed pause on a busy machine.
const eventually = (check: () => void) => vi.waitFor(check, { timeout: 2000 });

describe('CAP-1 — a crashed job is stored as failed', () => {
  it('1.1 open row becomes failed with reason, logoResults and stap1; GET has no stap1', async () => {
    const server = await app(); const id = await submit(server);
    await crash(id, 'x'.repeat(300));
    await eventually(() => expect(redisState().status).toBe('failed'));
    expect(row(id)).toMatchObject({ status: 'failed', reason: 'recognition_unavailable' });
    expect(row(id).logoResults).toMatchObject({ status: 'failed', stap1: { fase: 'wachtrij', fout: 'x'.repeat(100) } });
    const out = (await get(server, id)).json();
    expect(out.status).toBe('failed');
    expect(out.logoResults.stap1).toBeUndefined();
  });
  it('1.1 a running k4aa scan: stap1 carries the route and fase lokalisatie', async () => {
    const server = await app(); const id = await submit(server);
    h.redis.store.set(stateKeyOf(), JSON.stringify({ ...redisState(), status: 'running', route: 'k4aa' }));
    row(id).status = 'running';
    await crash(id, 'boom');
    expect(row(id).logoResults.stap1).toEqual({ route: 'k4aa', fase: 'lokalisatie', fout: 'boom' });
  });
  it('1.2 terminal Redis state: row not touched', async () => {
    const server = await app(); const id = await submit(server);
    h.redis.store.set(stateKeyOf(), JSON.stringify({ ...redisState(), status: 'done' }));
    await crash(id);
    expect(row(id).status).toBe('pending');
    expect(redisState().status).toBe('done');
  });
  it('1.3 superseded row stays superseded, Redis follows', async () => {
    const server = await app(); const id = await submit(server);
    row(id).status = 'superseded';
    await crash(id);
    expect(row(id).status).toBe('superseded');
    expect(redisState().status).toBe('superseded');
  });
  it('1.3 done row is not changed', async () => {
    const server = await app(); const id = await submit(server);
    row(id).status = 'done';
    await crash(id);
    expect(row(id).status).toBe('done');
    expect(row(id).reason).toBeUndefined();
    await eventually(() => expect(redisState().status).toBe('done'));
  });
  it('1.5 Redis unreadable: the row is still marked failed', async () => {
    const server = await app(); const id = await submit(server);
    const spy = vi.spyOn(h.redis, 'get').mockRejectedValueOnce(new Error('redis down'));
    await crash(id);
    await eventually(() => expect(row(id).status).toBe('failed'));
    spy.mockRestore();
  });
  it('1.4 Redis state gone: the open row is still marked failed', async () => {
    const server = await app(); const id = await submit(server);
    h.redis.store.clear();
    await crash(id);
    expect(row(id)).toMatchObject({ status: 'failed', reason: 'recognition_unavailable' });
    expect(row(id).logoResults.status).toBe('failed');
  });
  it('1.5 database failure: Redis still becomes failed', async () => {
    const server = await app(); const id = await submit(server);
    db().state.missingTable = true;
    await crash(id);
    expect(redisState().status).toBe('failed');
  });
});

describe('CAP-2 — reuse only while the reference set is the same', () => {
  const again = async (server: Server) => (await post(server, await png(), P())).json();
  it.each([
    ['another id', [{ id: 'r1', storagePath: 'ref/a.png' }, { id: 'r3', storagePath: 'ref/b.png' }]],
    ['another path', [{ id: 'r1', storagePath: 'ref/a.png' }, { id: 'r2', storagePath: 'ref/c.png' }]],
  ])('2.1 same count and newest createdAt, %s: not deduplicated', async (_n, changed) => {
    const server = await app(); await scan(server, await png());
    h.rows.list = changed;
    expect((await again(server)).deduplicated).toBeUndefined();
  });
  it('2.2 same set in another order: deduplicated, public versions unchanged', async () => {
    const server = await app(); const id = await scan(server, await png());
    h.rows.list = A().reverse();
    expect(await again(server)).toMatchObject({ scanId: id, deduplicated: true });
    expect(row(id).policyVersion).toMatch(/^[0-9a-f]{64}\+[0-9a-f]{64}$/);
    expect((await get(server, id)).json().logoResults.policyVersion).toMatch(/^[0-9a-f]{64}$/);
  });
  it('2.3 hash unavailable: admitted, never reused, row stores +none', async () => {
    const server = await app(); h.rows.fail = true;
    const id = await scan(server, await png());
    expect(row(id).policyVersion).toMatch(/^[0-9a-f]{64}\+none$/);
    expect(row(id).referenceVersion).toBe('5:2026-09-01T00:00:00.000Z');
    expect((await get(server, id)).json().logoResults.referenceVersion).toContain('5:2026-09-01T00:00:00.000Z');
    expect((await again(server)).deduplicated).toBeUndefined();
  });
  it('2.3 a hash read that never answers: the row is still stored, with +none', async () => {
    const server = await app(); h.rows.hang = true;
    const id = await submit(server);
    expect(row(id).policyVersion).toMatch(/\+none$/);
  });
  it('2.4 an older matching row is found behind a newer row of another set', async () => {
    const server = await app(); const first = await scan(server, await png());
    h.rows.list = [{ id: 'r9', storagePath: 'ref/z.png' }];
    await scan(server, await png());
    h.rows.list = A();
    expect(await again(server)).toMatchObject({ scanId: first, deduplicated: true });
  });
});
