/**
 * Signing in to the user database keeps working with the client library in use.
 * Checked on the real library: creating a pool opens no connection.
 */
import { afterAll, describe, it, expect, vi } from 'vitest';
import { closeAuthPool, getAuthPool } from '../../core/auth-db';

vi.mock('../../core/logger', () => ({ logger: { info: vi.fn() } }));

type PoolInternals = { pool: { config: { connectionConfig: { allowPublicKeyRetrieval?: boolean } } } };

describe('user database pool', () => {
  afterAll(async () => {
    await closeAuthPool();
    vi.unstubAllEnvs();
  });

  it('keeps the sign-in setting of mysql2 3.20', () => {
    vi.stubEnv('AUTH_DATABASE_URL', 'mysql://user:pw@db.invalid:3306/auth');
    const { pool } = getAuthPool() as unknown as PoolInternals;
    expect(pool.config.connectionConfig.allowPublicKeyRetrieval).toBe(true);
  });
});
