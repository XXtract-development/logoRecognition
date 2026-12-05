/** The media base defaults to an unresolvable host. */
import { describe, it, expect, afterEach, vi } from 'vitest';

// The shared setup mocks this module; this test needs the real constructor.
const { MediaServerClient } = await vi.importActual<
  typeof import('../../services/mediaserver-client')
>('../../services/mediaserver-client');

const base = () => (new MediaServerClient() as unknown as { baseUrl: string }).baseUrl;

describe('MediaServerClient base URL', () => {
  afterEach(() => vi.unstubAllEnvs());

  it('defaults to an unresolvable host without configuration', () => {
    vi.stubEnv('MEDIASERVER_DOMAIN', '');
    expect(base()).toBe('https://media.unset.invalid');
  });

  it('lets a configured domain win', () => {
    vi.stubEnv('MEDIASERVER_DOMAIN', 'https://media.example.com');
    expect(base()).toBe('https://media.example.com');
  });
});
