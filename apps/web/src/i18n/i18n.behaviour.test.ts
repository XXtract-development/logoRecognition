/**
 * Pins how translations render, so an i18next upgrade cannot change the text unnoticed.
 */
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import i18n from './index';

let before: string;

beforeAll(async () => {
  before = i18n.language;
  await i18n.changeLanguage('nl');
});

afterAll(async () => {
  await i18n.changeLanguage(before);
});

describe('translations', () => {
  it.each([
    [0, 'Geen batch wacht op jouw beoordeling.'],
    [1, '1 batch wacht op jouw beoordeling.'],
    [2, '2 batches wachten op jouw beoordeling.'],
  ])('picks the Dutch plural for %i', (count, text) => {
    expect(i18n.t('flywheel.emptyQuarantine', { count })).toBe(text);
  });

  it('inserts values without escaping them', () => {
    expect(i18n.t('missing.key', { defaultValue: 'Naam: {{name}}', name: '<a&b>' })).toBe('Naam: <a&b>');
  });

  it('returns the key when no language has it', () => {
    expect(i18n.t('missing.key')).toBe('missing.key');
  });

  it('falls back to English for an unsupported language', async () => {
    await i18n.changeLanguage('pt');
    const [section, key, english] = Object.entries(i18n.getResourceBundle('en', 'translation') as Record<string, unknown>)
      .filter(([, node]) => typeof node === 'object' && node !== null)
      .flatMap(([name, node]) => Object.entries(node as Record<string, unknown>).map(([k, v]) => [name, k, v] as const))
      .find(([, , v]) => typeof v === 'string' && !v.includes('{{'))!;
    expect(i18n.t(`${section}.${key}`)).toBe(english);
    await i18n.changeLanguage('nl');
  });

  it('keeps the recognition namespace and a region variant working', async () => {
    expect(i18n.t('flywheel.badgeTitle', { ns: 'recognition', count: 1 })).toBe('1 batch wacht op jouw beoordeling');
    await i18n.changeLanguage('nl-NL');
    expect(i18n.t('flywheel.badgeTitle', { count: 1 })).toBe('1 batch wacht op jouw beoordeling');
    await i18n.changeLanguage('nl');
  });

  it('resolves every key of every language to the same text', async () => {
    const rendered: Record<string, number> = {};
    for (const language of ['en', 'es', 'fr', 'de', 'ja', 'zh', 'nl']) {
      const bundle = i18n.getResourceBundle(language, 'translation');
      const leaves: Array<[string, string]> = [];
      const walk = (node: Record<string, unknown>, prefix: string) => {
        for (const [key, value] of Object.entries(node)) {
          if (typeof value === 'string') leaves.push([prefix + key, value]);
          else if (value && typeof value === 'object') walk(value as Record<string, unknown>, `${prefix}${key}.`);
        }
      };
      walk(bundle, '');
      const t = i18n.getFixedT(language);
      const different = leaves.filter(([key, value]) => !value.includes('{{') && !value.includes('$t(') && t(key) !== value);
      expect(different).toEqual([]);
      rendered[language] = leaves.length;
    }
    expect(rendered).toMatchInlineSnapshot(`
      {
        "de": 16,
        "en": 365,
        "es": 16,
        "fr": 16,
        "ja": 16,
        "nl": 508,
        "zh": 16,
      }
    `);
  });
});

describe('language detection', () => {
  const detect = async (browser: string[], stored?: string) => {
    localStorage.clear();
    if (stored) localStorage.setItem('i18nextLng', stored);
    vi.spyOn(navigator, 'languages', 'get').mockReturnValue(browser);
    // Without an argument the configured detector decides, as on page load.
    await i18n.changeLanguage();
    return `${i18n.language} -> ${i18n.resolvedLanguage}`;
  };

  it('lands on Dutch for a browser set to nl-NL', async () => {
    expect(await detect(['nl-NL'])).toMatchInlineSnapshot(`"nl-NL -> nl"`);
  });

  it('respects a stored language over the browser', async () => {
    expect(await detect(['nl-NL'], 'de')).toMatchInlineSnapshot(`"de -> de"`);
  });

  it('takes the first usable browser language', async () => {
    expect(await detect(['pt-BR', 'fr-CH'])).toMatchInlineSnapshot(`"pt-BR -> en"`);
  });

  it('handles a script variant', async () => {
    expect(await detect(['zh-Hant-TW'])).toMatchInlineSnapshot(`"zh-Hant-TW -> zh"`);
  });
});
