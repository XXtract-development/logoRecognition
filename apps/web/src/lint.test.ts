import { spawnSync } from 'node:child_process';
import path from 'node:path';

// Runs the ESLint that the package's `lint` script runs, on a source passed over
// stdin, so no probe file is written into the tree.
const lint = (code: string) =>
  spawnSync('pnpm', ['exec', 'eslint', '--stdin', '--stdin-filename', 'src/probe.ts'], {
    cwd: path.resolve(__dirname, '..'),
    input: code,
    encoding: 'utf8',
  });

describe('web lint', () => {
  it('passes clean source', () => {
    const run = lint('export const ok = 1;\n');
    expect(run.status).toBe(0);
  }, 30_000);

  it('fails on a lint error', () => {
    const run = lint('export const bad = new Array(1, 2);\n');
    expect(run.status).toBe(1);
    expect(run.stdout).toContain('no-array-constructor');
  }, 30_000);
});
