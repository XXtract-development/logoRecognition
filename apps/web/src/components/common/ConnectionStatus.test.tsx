/**
 * The web app derives its connection state from the API alone.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { BackendStatusProvider } from '@/contexts/BackendStatusContext';
import { performHealthCheck } from '@/services/healthCheck';
import { ConnectionStatus, OfflineBanner } from './ConnectionStatus';

const urls: string[] = [];

beforeEach(() => {
  urls.length = 0;
  // /health answers; every other path gets the single-page-app HTML, like the real server.
  vi.stubGlobal('fetch', async (input: string) => {
    urls.push(String(input));
    return String(input).endsWith('/health')
      ? new Response('{"status":"healthy"}', { status: 200 })
      : new Response('<!doctype html>', { status: 200 });
  });
});

afterEach(() => vi.unstubAllGlobals());

describe('connection state without live updates', () => {
  it('checks /health only and is healthy when the API is', async () => {
    const result = await performHealthCheck();
    expect(urls).toHaveLength(1);
    expect(urls[0]).toMatch(/\/health$/);
    expect(result).toMatchObject({ healthy: true, api: true });
    expect(result).not.toHaveProperty('websocket');
  });

  it('shows Connected, no offline banner and no WebSocket row', async () => {
    const user = userEvent.setup();
    render(
      <BackendStatusProvider>
        <OfflineBanner />
        <ConnectionStatus />
      </BackendStatusProvider>
    );
    await user.click(await screen.findByText('Connected'));
    expect(await screen.findByText('API:')).toBeInTheDocument();
    expect(screen.queryByText('WebSocket:')).not.toBeInTheDocument();
    expect(screen.queryByText(/Backend services are currently unavailable/)).not.toBeInTheDocument();
    expect(urls.filter((u) => u.includes('socket.io'))).toEqual([]);
  });
});
