/**
 * MLClient.reviewGhs error mapping, against real axios and a local HTTP server.
 *
 * The setup file mocks the ML client globally; this file opts back into the real module.
 * Timeout: reviewGhs hard-codes a 105 s timeout, so the timeout case overrides only that
 * value on the axios.post call (300 ms). Everything else runs as shipped.
 */
import { describe, it, expect, vi, beforeAll, afterAll, afterEach } from 'vitest';
import http from 'node:http';
import type { AddressInfo } from 'node:net';
import axios from 'axios';

vi.unmock('../../services/ml-client');
import { MLClient } from '../../services/ml-client';

const request = { image: 'aGk=', mimeType: 'image/png' as const };
const servers: http.Server[] = [];

function serve(handler: http.RequestListener): Promise<string> {
  const server = http.createServer(handler);
  servers.push(server);
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => {
      resolve(`http://127.0.0.1:${(server.address() as AddressInfo).port}`);
    });
  });
}

beforeAll(() => {
  // Test-only value; reviewGhs refuses keys shorter than 32 characters.
  process.env.GHS_REVIEW_INTERNAL_KEY = 'ghs-review-test-key-0123456789abcdef';
});

afterAll(() => {
  delete process.env.GHS_REVIEW_INTERNAL_KEY;
});

afterEach(async () => {
  vi.restoreAllMocks();
  await Promise.all(
    servers.splice(0).map(
      (server) =>
        new Promise<void>((resolve) => {
          server.closeAllConnections();
          server.close(() => resolve());
        })
    )
  );
});

describe('MLClient.reviewGhs', () => {
  it('returns the service body when the call succeeds', async () => {
    const baseUrl = await serve((_req, res) => {
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ ok: true }));
    });

    await expect(new MLClient(baseUrl).reviewGhs(request)).resolves.toEqual({ ok: true });
  });

  it('maps a refused connection to 503', async () => {
    // Bind a port, release it, then connect to it: nothing listens there.
    const probe = http.createServer();
    const port = await new Promise<number>((resolve) => {
      probe.listen(0, '127.0.0.1', () => resolve((probe.address() as AddressInfo).port));
    });
    await new Promise<void>((resolve) => probe.close(() => resolve()));

    await expect(new MLClient(`http://127.0.0.1:${port}`).reviewGhs(request)).rejects.toMatchObject({
      statusCode: 503,
      message: 'GHS review is unavailable',
    });
  });

  it('maps a request that never gets an answer to 504', async () => {
    const baseUrl = await serve(() => {
      // Accept the request and never respond.
    });
    const realPost = axios.post.bind(axios);
    vi.spyOn(axios, 'post').mockImplementation((url, data, config) =>
      realPost(url, data, { ...config, timeout: 300 })
    );

    await expect(new MLClient(baseUrl).reviewGhs(request)).rejects.toMatchObject({
      statusCode: 504,
      message: 'GHS review is unavailable',
    });
  });

  it('maps a response over the size limit to 502', async () => {
    const oversized = JSON.stringify({ pad: 'x'.repeat(600 * 1024) });
    const baseUrl = await serve((_req, res) => {
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(oversized);
    });

    await expect(new MLClient(baseUrl).reviewGhs(request)).rejects.toMatchObject({
      statusCode: 502,
      message: 'GHS review is unavailable',
    });
  });
});
