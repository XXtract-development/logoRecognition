/**
 * The live updates are gone: the send methods stay callable and the packages are not installed.
 */
import { readFileSync } from 'fs';
import path from 'path';
import { describe, expect, it, vi } from 'vitest';

// The global test setup mocks this module; here the real one is the subject.
vi.unmock('../../services/socket-io-manager');

const root = path.resolve(__dirname, '../../../../..');
const read = (file: string) => readFileSync(path.join(root, file), 'utf8');

describe('send methods', () => {
  it('accept every update the code sends and do nothing', async () => {
    const { socketIOManager } = await import('../../services/socket-io-manager');
    expect(socketIOManager.sendTrainingUpdate({ jobId: 'j', status: 'running', progress: 1 })).toBeUndefined();
    expect(socketIOManager.notifyTrainingStarted('j', 'b', {})).toBeUndefined();
    expect(socketIOManager.notifyFeedbackReceived('l', true)).toBeUndefined();
    expect(socketIOManager.notifyRetrainingTriggered('b', 'reason')).toBeUndefined();
    expect(socketIOManager.broadcastAll('event', { a: 1 })).toBeUndefined();
    expect(vi.isMockFunction(socketIOManager.broadcastAll)).toBe(false);
  });

  it('have no server to start', async () => {
    const { socketIOManager } = await import('../../services/socket-io-manager');
    expect('initialize' in socketIOManager).toBe(false);
  });
});

describe('Socket.IO packages', () => {
  it.each(['apps/api/package.json', 'apps/web/package.json'])('%s does not depend on them', (file) => {
    const { dependencies = {}, devDependencies = {} } = JSON.parse(read(file));
    const names = Object.keys({ ...dependencies, ...devDependencies });
    expect(names.filter((n) => n === 'socket.io' || n === 'socket.io-client')).toEqual([]);
  });

  it.each(['socket.io', 'socket.io-client', 'socket.io-adapter', 'socket.io-parser', 'engine.io', 'engine.io-client'])(
    'the lockfile has no %s',
    (name) => {
      expect(read('pnpm-lock.yaml')).not.toMatch(new RegExp(`^  '?${name.replace(/\./g, '\\.')}@`, 'm'));
    }
  );
});
