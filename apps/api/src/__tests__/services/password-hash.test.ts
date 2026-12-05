/**
 * Stored password hashes keep working: real bcrypt, fixtures made with bcrypt 5.1.1.
 */
import { describe, it, expect, vi } from 'vitest';
import { verifyPassword } from '../../services/auth';

vi.mock('../../core/auth-db', () => ({ authQuery: vi.fn() }));

const fixtures: Array<[string, string, string]> = [
  ['$2b$', 'correct horse', '$2b$04$EjdTBE4OEm3rELX6Sv/2yOmwNPo1h0TIHfrAxATheKMvP1FCua3tO'],
  ['$2a$', 'correct horse', '$2a$04$1JBAzvYl1DJWA3txL16QLeN1OAQmzqHLxE8W8QFd6IahMEpbiqLke'],
  ['$2y$ (PHP prefix, rewritten to $2b$ by the app before compare)', 'correct horse', '$2y$04$EjdTBE4OEm3rELX6Sv/2yOmwNPo1h0TIHfrAxATheKMvP1FCua3tO'],
  ['non-ASCII', 'wàchtwoord-€-✓', '$2b$04$KLmgDNySZjoZsFemHcIuFOez/olLGgulXavltEYNVKfxtHfup/Qmi'],
  ['80 bytes', `${'x'.repeat(72)}tailtail`, '$2b$04$yd.vcYbAF27CXRAxSvGXj.JPQQ.21aI3FZRbx6gyPDv7GNhTvaMrO'],
];

describe('stored password hashes', () => {
  it.each(fixtures)('%s verifies, and a wrong password does not', async (_name, password, hash) => {
    await expect(verifyPassword(password, hash)).resolves.toBe(true);
    await expect(verifyPassword(`wrong ${password}`, hash)).resolves.toBe(false);
  });
});
