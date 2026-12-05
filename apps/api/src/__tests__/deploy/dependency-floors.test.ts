/**
 * Minimum major versions of a few packages, checked against every copy in the lockfile.
 */
import { readFileSync } from 'fs';
import { createRequire } from 'module';
import path from 'path';
import { describe, expect, it } from 'vitest';

const lock = readFileSync(path.resolve(__dirname, '../../../../../pnpm-lock.yaml'), 'utf8');

function resolved(name: string): string[] {
  const escaped = name.replace(/[/\\^$*+?.()|[\]{}]/g, '\\$&');
  const matches = lock.matchAll(new RegExp(`^  '?${escaped}@(\\d+\\.\\d+\\.\\d+)[^\\n]*:`, 'gm'));
  return [...new Set([...matches].map((m) => m[1]))];
}

function atLeast(version: string, floor: string): boolean {
  return version.localeCompare(floor, undefined, { numeric: true }) >= 0;
}

const FLOORS: Array<[string, string]> = [
  ['fastify', '5.12.5'],
  ['@fastify/static', '10.1.2'],
  ['vitest', '4.1.12'],
  ['@vitest/mocker', '4.1.12'],
  ['@vitest/coverage-v8', '4.1.12'],
  ['@vitest/ui', '4.1.12'],
  ['i18next', '26.3.4'],
  ['uuid', '11.1.1'],
];

describe('dependency floors', () => {
  it.each(FLOORS)('every copy of %s is at least %s', (name, floor) => {
    const versions = resolved(name);
    expect(versions.length).toBeGreaterThan(0);
    expect(versions.filter((v) => !atLeast(v, floor))).toEqual([]);
  });

  it('does not install the unused @fastify/jwt plugin', () => {
    expect(resolved('@fastify/jwt')).toEqual([]);
  });

  // The production image runs Node 20; these majors require Node 22.
  it.each([
    ['cookie', '2.0.0'],
    ['content-disposition', '3.0.0'],
  ])('keeps every copy of %s below %s', (name, ceiling) => {
    const versions = resolved(name);
    expect(versions.length).toBeGreaterThan(0);
    expect(versions.filter((v) => atLeast(v, ceiling))).toEqual([]);
  });

  it('keeps the overridden light-my-request inside the range fastify declares', () => {
    const range: string = createRequire(__filename)('fastify/package.json').dependencies['light-my-request'];
    expect(range).toMatch(/^\^\d+\.\d+\.\d+$/);
    const floor = range.slice(1);
    for (const version of resolved('light-my-request')) {
      expect(version.split('.')[0]).toBe(floor.split('.')[0]);
      expect(atLeast(version, floor)).toBe(true);
    }
  });

  // bullmq (a direct API dependency) declares uuid 11 and loads it with require() from its CommonJS build.
  it('lets a CommonJS dependent load the overridden uuid', () => {
    const fromBullmq = createRequire(createRequire(__filename).resolve('bullmq/package.json'));
    expect(fromBullmq('uuid/package.json').version).toMatch(/^11\./);
    expect(fromBullmq('uuid').v4()).toMatch(/^[0-9a-f-]{36}$/);
  });
});
