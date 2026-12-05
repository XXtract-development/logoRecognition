/**
 * Sign-in through the real login route against a real MySQL server that uses
 * caching_sha2_password without TLS. The throwaway server comes from
 * scripts/run-pg-integration-tests.sh.
 *
 * Order matters: the server caches a password after the first successful sign-in
 * and then accepts clients that could not complete a fresh one. The login test
 * must be the first successful connection of the application user.
 */
import { randomBytes } from 'node:crypto';
import cookie from '@fastify/cookie';
import bcrypt from 'bcrypt';
import Fastify, { type FastifyInstance } from 'fastify';
import mysql, { type RowDataPacket } from 'mysql2/promise';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { authRoutes } from '../../api/v1/auth';
import { closeAuthPool, getAuthPool } from '../../core/auth-db';

function throwawayUrl(name: string): string {
  const value = process.env[name];
  if (!value) throw new Error(`${name} is required: run through test:integration`);
  // The test drops and recreates a table. A forwarded port also looks local, so the
  // database must additionally carry the throwaway name the runner creates.
  const { hostname, pathname } = new URL(value);
  if (!['localhost', '127.0.0.1'].includes(hostname) || pathname !== '/signin_throwaway') {
    throw new Error('Disposable local database required');
  }
  return value;
}

const email = 'sign-in-check@example.test';
const password = randomBytes(18).toString('base64url');

let app: FastifyInstance;
let admin: mysql.Connection;
let appUrl: string;

beforeAll(async () => {
  appUrl = throwawayUrl('AUTH_DATABASE_URL');
  admin = await mysql.createConnection({
    uri: throwawayUrl('AUTH_TEST_ADMIN_URL'),
    allowPublicKeyRetrieval: true,
  });
  await admin.query('DROP TABLE IF EXISTS users');
  await admin.query(`CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(190) NOT NULL UNIQUE,
    password VARCHAR(100) NOT NULL,
    name VARCHAR(100),
    role INT NOT NULL,
    active TINYINT NOT NULL,
    company VARCHAR(100)
  )`);
  // The stored form is PHP's $2y$.
  const hash = (await bcrypt.hash(password, 4)).replace(/^\$2b\$/, '$2y$');
  await admin.execute(
    'INSERT INTO users (email, password, name, role, active, company) VALUES (?, ?, ?, 3, 1, ?)',
    [email, hash, 'Sign-in check', 'CI']
  );
  app = Fastify();
  await app.register(cookie);
  await app.register(authRoutes, { prefix: '/api/v1' });
  await app.ready();
});

afterAll(async () => {
  await app?.close();
  await closeAuthPool();
  await admin?.end();
});

// The server remembers a password after one successful sign-in; this forgets it.
const forgetSignIns = () => admin.query('FLUSH PRIVILEGES');

function signIn(secret: string) {
  return app.inject({
    method: 'POST',
    url: '/api/v1/auth/login',
    payload: { email, password: secret },
  });
}

describe('sign-in against a real MySQL server', () => {
  it('needs the public key: a client that may not fetch it is rejected', async () => {
    await forgetSignIns();
    const pool = mysql.createPool({ uri: appUrl });
    try {
      await expect(pool.query('SELECT 1')).rejects.toMatchObject({
        code: 'PUBLIC_KEY_RETRIEVAL_NOT_ALLOWED',
      });
    } finally {
      await pool.end();
    }
  });

  it('creates the application user with caching_sha2_password', async () => {
    const [rows] = await admin.execute<RowDataPacket[]>(
      'SELECT plugin FROM mysql.user WHERE user = ?',
      [new URL(appUrl).username]
    );
    expect(rows.map((row) => row.plugin)).toEqual(['caching_sha2_password']);
  });

  let sessionCookie = '';

  it('signs in with the correct password', async () => {
    await forgetSignIns();
    const response = await signIn(password);

    expect(response.json()).toMatchObject({ success: true, user: { email } });
    expect(response.statusCode).toBe(200);
    sessionCookie = response.cookies.find((c) => c.name === 'access_token')?.value ?? '';
    expect(sessionCookie).not.toBe('');
  });

  it('refuses a wrong password as wrong credentials, not as a failure', async () => {
    const response = await signIn(`${password}x`);

    expect(response.statusCode).toBe(401);
    expect(response.json()).toMatchObject({ success: false, error: 'Invalid email or password' });
  });

  it('returns the signed-in user for the session cookie', async () => {
    const response = await app.inject({
      method: 'GET',
      url: '/api/v1/auth/me',
      cookies: { access_token: sessionCookie },
    });

    expect(response.statusCode).toBe(200);
    expect(response.json()).toMatchObject({ success: true, user: { email } });
  });

  it('ran without TLS', async () => {
    const [rows] = await getAuthPool().query<RowDataPacket[]>("SHOW SESSION STATUS LIKE 'Ssl_cipher'");
    expect(rows[0]?.Value).toBe('');
  });
});
