/**
 * T3777 declaration provider tests — Story 8-3D.
 *
 * Covers (AC5):
 *   - namespace-agnostic XML parse on local-name against a REAL-shaped ACC XML
 *     fixture (multiple codes/layers, union, dedup, trim, uppercase)
 *   - all FOUR distinct fail-safe paths (api-key / gln / 404 / api-fout) plus
 *     the lege-declaratie path — asserted on the returned reason
 *   - Redis cache: hit prevents a second fetch, negative caching of empties,
 *     Redis fault → still fetches without crashing
 *   - key-from-env: no CATALOG_API_KEY → empty, no DB call, no fetch
 *
 * fetch is mocked via vi.stubGlobal; ioredis + prisma are mocked in setup.ts.
 * The Redis singleton (getRedisConnection) is backed by a fresh Map per test so
 * the cache behaviour is deterministic and isolated.
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { readFileSync } from 'fs';
import path from 'path';
import prisma from '../../core/db';
import { getRedisConnection } from '../../services/pipeline/queue';
import {
  resolveDeclarations,
  catalogDeclarationProvider,
  parseT3777Codes,
  parseDeclaredMarks,
  resolveDeclaredMarks,
} from '../../services/t3777-declarations';

const ACC_XML = readFileSync(
  path.join(__dirname, '../fixtures/tradeitem-acc.xml'),
  'utf8'
);

const GTIN = '08718989912451';

/** A 200 OK Response-like object for the mocked fetch. */
function okXml(body: string) {
  return {
    status: 200,
    headers: { get: () => null },
    text: async () => body,
  };
}

function status(code: number) {
  return {
    status: code,
    headers: { get: () => null },
    text: async () => '',
  };
}

/** Install a fresh Map-backed get/setex on the memoized Redis singleton. */
function installFreshRedisCache(): Map<string, string> {
  const store = new Map<string, string>();
  const redis = getRedisConnection() as unknown as {
    get: ReturnType<typeof vi.fn>;
    setex: ReturnType<typeof vi.fn>;
  };
  redis.get = vi.fn(async (key: string) => store.get(key) ?? null);
  redis.setex = vi.fn(async (key: string, _ttl: number, value: string) => {
    store.set(key, value);
    return 'OK';
  });
  return store;
}

describe('T3777 declaration provider (8-3D)', () => {
  let fetchMock: ReturnType<typeof vi.fn>;
  let cacheStore: Map<string, string>;

  beforeEach(() => {
    vi.clearAllMocks();

    process.env.CATALOG_API_KEY = 'test-catalog-key';
    process.env.CATALOG_API_BASE = 'https://catalog.acc.xxtract.com';
    process.env.T3777_TARGET_MARKET = '528';
    process.env.T3777_CACHE_TTL_S = '86400';

    // Default: a gln exists for the GTIN.
    (prisma.artworkImport.findFirst as ReturnType<typeof vi.fn>).mockResolvedValue({
      gln: '8718989000000',
    });

    cacheStore = installFreshRedisCache();

    fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  // -------------------------------------------------------------------------
  // XML parse on local-name (AC5)
  // -------------------------------------------------------------------------
  describe('namespace-agnostic XML parse', () => {
    it('parses codes across layers/prefixes with union, dedup, trim, uppercase', () => {
      const codes = parseT3777Codes(ACC_XML);
      // gs1: NUTRISCORE_A + KEURMERK_BIO, market: beter_leven_1ster (lc→uc) +
      // KEURMERK_BIO (dup), no-prefix FAIRTRADE → 4 distinct after dedup.
      expect(codes.sort()).toEqual(
        ['BETER_LEVEN_1STER', 'FAIRTRADE', 'KEURMERK_BIO', 'NUTRISCORE_A'].sort()
      );
      // dedup: KEURMERK_BIO appears twice in the fixture but once in the result.
      expect(codes.filter((c) => c === 'KEURMERK_BIO')).toHaveLength(1);
    });

    it('resolveDeclarations returns the parsed set with reason ok', async () => {
      fetchMock.mockResolvedValue(okXml(ACC_XML));
      const result = await resolveDeclarations(GTIN);
      expect(result.reason).toBe('ok');
      expect(result.codes.sort()).toEqual(
        ['BETER_LEVEN_1STER', 'FAIRTRADE', 'KEURMERK_BIO', 'NUTRISCORE_A'].sort()
      );
      // the URL is gln-gtin-tm against the configured base
      expect(fetchMock).toHaveBeenCalledOnce();
      const calledUrl = fetchMock.mock.calls[0][0] as string;
      expect(calledUrl).toBe(
        'https://catalog.acc.xxtract.com/api/tradeitemxml/8718989000000-08718989912451-528'
      );
      // the API key travels in the header, never in the URL
      const init = fetchMock.mock.calls[0][1] as { headers: Record<string, string> };
      expect(init.headers['X-API-Key']).toBe('test-catalog-key');
    });

    it('catalogDeclarationProvider exposes only the codes', async () => {
      fetchMock.mockResolvedValue(okXml(ACC_XML));
      const codes = await catalogDeclarationProvider(GTIN);
      expect(codes).toContain('KEURMERK_BIO');
      expect(Array.isArray(codes)).toBe(true);
    });
  });

  // -------------------------------------------------------------------------
  // Four distinct fail-safe paths (+ lege-declaratie) — AC2 / AC5
  // -------------------------------------------------------------------------
  describe('fail-safe paths (distinct reasons, never throws)', () => {
    it('api-key-ontbreekt: no key → [] without DB or fetch', async () => {
      delete process.env.CATALOG_API_KEY;
      const result = await resolveDeclarations(GTIN);
      expect(result).toEqual({ codes: [], reason: 'api-key-ontbreekt' });
      expect(prisma.artworkImport.findFirst).not.toHaveBeenCalled();
      expect(fetchMock).not.toHaveBeenCalled();
    });

    it('gln-ontbreekt: no gln row → [] before forming a cache key or fetching', async () => {
      (prisma.artworkImport.findFirst as ReturnType<typeof vi.fn>).mockResolvedValue(null);
      const result = await resolveDeclarations(GTIN);
      expect(result).toEqual({ codes: [], reason: 'gln-ontbreekt' });
      expect(fetchMock).not.toHaveBeenCalled();
    });

    it('404-mogelijk-TM-mismatch: catalog 404 → distinct reason', async () => {
      fetchMock.mockResolvedValue(status(404));
      const result = await resolveDeclarations(GTIN);
      expect(result).toEqual({ codes: [], reason: '404-mogelijk-TM-mismatch' });
    });

    it('api-fout: status >= 400 (non-404) → api-fout', async () => {
      fetchMock.mockResolvedValue(status(500));
      const result = await resolveDeclarations(GTIN);
      expect(result).toEqual({ codes: [], reason: 'api-fout' });
    });

    it('api-fout: network/fetch error → api-fout, never throws', async () => {
      fetchMock.mockRejectedValue(new Error('ECONNREFUSED'));
      await expect(resolveDeclarations(GTIN)).resolves.toEqual({
        codes: [],
        reason: 'api-fout',
      });
    });

    it('lege-declaratie: 200 but no T3777 codes → distinct reason', async () => {
      fetchMock.mockResolvedValue(okXml('<tradeItem><gtin>x</gtin></tradeItem>'));
      const result = await resolveDeclarations(GTIN);
      expect(result).toEqual({ codes: [], reason: 'lege-declaratie' });
    });
  });

  // -------------------------------------------------------------------------
  // Redis cache behaviour (AC3 / AC5)
  // -------------------------------------------------------------------------
  describe('Redis cache', () => {
    it('catalog provider contributes canonical GHS-only XML on fetch and cache hit', async () => {
      fetchMock.mockResolvedValue(okXml('<tradeItem><gs1:gHSSymbolDescriptionCode> ghs02 </gs1:gHSSymbolDescriptionCode></tradeItem>'));
      expect(await catalogDeclarationProvider(GTIN)).toEqual(['FLAME']);
      expect(await catalogDeclarationProvider(GTIN)).toEqual(['FLAME']);
      expect(fetchMock).toHaveBeenCalledTimes(1);
      expect(cacheStore.size).toBe(1);
    });
    it('cache hit prevents a second fetch', async () => {
      fetchMock.mockResolvedValue(okXml(ACC_XML));

      const first = await resolveDeclarations(GTIN);
      expect(first.reason).toBe('ok');
      expect(fetchMock).toHaveBeenCalledTimes(1);

      const second = await resolveDeclarations(GTIN);
      expect(second.codes.sort()).toEqual(first.codes.sort());
      // still 1 — the second call was served from the cache
      expect(fetchMock).toHaveBeenCalledTimes(1);
    });

    it('negative caching: an empty result is cached and not re-fetched', async () => {
      fetchMock.mockResolvedValue(status(404));

      const first = await resolveDeclarations(GTIN);
      expect(first).toEqual({ codes: [], reason: '404-mogelijk-TM-mismatch' });
      expect(fetchMock).toHaveBeenCalledTimes(1);

      const second = await resolveDeclarations(GTIN);
      expect(second).toEqual({ codes: [], reason: '404-mogelijk-TM-mismatch' });
      expect(fetchMock).toHaveBeenCalledTimes(1); // negatively cached
    });

    it('writes the cache entry with the configured TTL', async () => {
      fetchMock.mockResolvedValue(okXml(ACC_XML));
      await resolveDeclarations(GTIN);
      const redis = getRedisConnection() as unknown as { setex: ReturnType<typeof vi.fn> };
      expect(redis.setex).toHaveBeenCalledWith(
        't3777:8718989000000:08718989912451:528',
        86400,
        expect.any(String)
      );
    });

    it('Redis fault on read → still fetches, no crash', async () => {
      const redis = getRedisConnection() as unknown as { get: ReturnType<typeof vi.fn> };
      redis.get = vi.fn().mockRejectedValue(new Error('redis down'));
      fetchMock.mockResolvedValue(okXml(ACC_XML));

      const result = await resolveDeclarations(GTIN);
      expect(result.reason).toBe('ok');
      expect(fetchMock).toHaveBeenCalledOnce();
    });

    it('Redis fault on write → result still returned, no crash', async () => {
      const redis = getRedisConnection() as unknown as { setex: ReturnType<typeof vi.fn> };
      redis.setex = vi.fn().mockRejectedValue(new Error('redis down'));
      fetchMock.mockResolvedValue(okXml(ACC_XML));

      const result = await resolveDeclarations(GTIN);
      expect(result.reason).toBe('ok');
      expect(result.codes.length).toBeGreaterThan(0);
    });
  });

  // -------------------------------------------------------------------------
  // key-from-env target market (AC5)
  // -------------------------------------------------------------------------
  describe('env-driven URL', () => {
    it.each([undefined, ''])(
      'without a catalog base (%s) calls an unresolvable host, never a real environment',
      async (value) => {
        if (value === undefined) delete process.env.CATALOG_API_BASE;
        else process.env.CATALOG_API_BASE = value;
        fetchMock.mockResolvedValue(okXml(ACC_XML));

        await resolveDeclarations(GTIN);
        expect(fetchMock.mock.calls[0][0]).toBe(
          'https://catalog.unset.invalid/api/tradeitemxml/8718989000000-08718989912451-528'
        );
      }
    );

    it('uses T3777_TARGET_MARKET and CATALOG_API_BASE from env', async () => {
      process.env.T3777_TARGET_MARKET = '276';
      process.env.CATALOG_API_BASE = 'https://catalog.staging.example.com/';
      fetchMock.mockResolvedValue(okXml(ACC_XML));

      await resolveDeclarations(GTIN);
      const calledUrl = fetchMock.mock.calls[0][0] as string;
      // trailing slash on the base is stripped; tm comes from env
      expect(calledUrl).toBe(
        'https://catalog.staging.example.com/api/tradeitemxml/8718989000000-08718989912451-276'
      );
    });
  });

  // -------------------------------------------------------------------------
  // Story 12.7 — declared GS1 marks (all sporen) as a label-prior
  // -------------------------------------------------------------------------
  describe('declared marks (12.7)', () => {
    const MARKS_XML = `
      <tradeItem xmlns:gs1="urn:gs1">
        <gs1:packagingMarkedLabelAccreditationCode>GREEN_DOT</gs1:packagingMarkedLabelAccreditationCode>
        <packagingMarkedLabelAccreditationCode> certified_b_corporation </packagingMarkedLabelAccreditationCode>
        <gs1:localPackagingMarkedLabelAccreditationCodeReference>SEPARATE_COLLECTION</gs1:localPackagingMarkedLabelAccreditationCodeReference>
        <dietTypeCode>VEGAN</dietTypeCode>
        <dietTypeCode>lactose_free</dietTypeCode>
        <isDietTypeMarkedOnPackage>TRUE</isDietTypeMarkedOnPackage>
        <nutritionalScore>A</nutritionalScore>
        <consumerUsageLabelCode>
          <enumerationValueInformation>
            <enumerationValue>NIX18</enumerationValue>
          </enumerationValueInformation>
        </consumerUsageLabelCode>
      </tradeItem>`;

    it('parses every spoor (5/5 velden) with the right fieldType, trim/uppercase/dedup', () => {
      const marks = parseDeclaredMarks(MARKS_XML);
      expect(marks).toEqual(
        expect.arrayContaining([
          { code: 'GREEN_DOT', fieldType: 'PackagingMarkedLabelAccreditationCode' },
          { code: 'CERTIFIED_B_CORPORATION', fieldType: 'PackagingMarkedLabelAccreditationCode' },
          { code: 'SEPARATE_COLLECTION', fieldType: 'AdditionalPackagingMarkingsCode' },
          { code: 'VEGAN', fieldType: 'DietTypeCode' },
          { code: 'LACTOSE_FREE', fieldType: 'DietTypeCode' },
          { code: 'A', fieldType: 'NutritionalScore' },
          { code: 'NIX18', fieldType: 'EU_consumerUsageLabelCodeList' },
        ])
      );
      expect(marks).toHaveLength(7);
    });

    it('19.2: enumerationValue wordt gescopet binnen consumerUsageLabelCode (negeert strays + *Information)', () => {
      const xml = `
        <tradeItem xmlns:gs1="urn:gs1">
          <gs1:consumerUsageLabelCode>
            <enumerationValueInformation>
              <enumerationValue>PREGNANCY_WARNING</enumerationValue>
            </enumerationValueInformation>
          </gs1:consumerUsageLabelCode>
          <someUnrelatedModule>
            <enumerationValue>SHOULD_NOT_MATCH</enumerationValue>
          </someUnrelatedModule>
        </tradeItem>`;
      const marks = parseDeclaredMarks(xml);
      expect(marks).toContainEqual({ code: 'PREGNANCY_WARNING', fieldType: 'EU_consumerUsageLabelCodeList' });
      expect(marks.some((m) => m.code === 'SHOULD_NOT_MATCH')).toBe(false);
      // de wrapper-tag enumerationValueInformation levert nooit een eigen (lege) code op
      expect(marks.every((m) => m.code.length > 0)).toBe(true);
    });

    it('19.2: XML met alleen de oude 3 velden geeft byte-gelijke output (geen regressie)', () => {
      const xml = `
        <tradeItem>
          <packagingMarkedLabelAccreditationCode>MSC</packagingMarkedLabelAccreditationCode>
          <dietTypeCode>HALAL</dietTypeCode>
          <nutritionalScore>B</nutritionalScore>
        </tradeItem>`;
      expect(parseDeclaredMarks(xml)).toEqual([
        { code: 'MSC', fieldType: 'PackagingMarkedLabelAccreditationCode' },
        { code: 'HALAL', fieldType: 'DietTypeCode' },
        { code: 'B', fieldType: 'NutritionalScore' },
      ]);
    });

    it('resolveDeclaredMarks returns marks + reason ok and caches under marks:', async () => {
      fetchMock.mockResolvedValue(okXml(MARKS_XML));
      const result = await resolveDeclaredMarks(GTIN);
      expect(result.reason).toBe('ok');
      expect(result.marks.some((m) => m.code === 'LACTOSE_FREE' && m.fieldType === 'DietTypeCode')).toBe(true);
      // second call hits the cache (no second fetch) under a marks-namespaced key
      await resolveDeclaredMarks(GTIN);
      expect(fetchMock).toHaveBeenCalledTimes(1);
      expect([...cacheStore.keys()].some((k) => k.startsWith('marks:'))).toBe(true);
    });

    it('empty declaration → marks=[] with reason lege-declaratie (never throws)', async () => {
      fetchMock.mockResolvedValue(okXml('<tradeItem></tradeItem>'));
      const result = await resolveDeclaredMarks(GTIN);
      expect(result.marks).toEqual([]);
      expect(result.reason).toBe('lege-declaratie');
    });

    it('missing API key → api-key-ontbreekt, no fetch', async () => {
      delete process.env.CATALOG_API_KEY;
      const result = await resolveDeclaredMarks(GTIN);
      expect(result).toEqual({ marks: [], reason: 'api-key-ontbreekt' });
      expect(fetchMock).not.toHaveBeenCalled();
    });

    it('catalog 404 → marks=[] with reason 404-mogelijk-TM-mismatch', async () => {
      fetchMock.mockResolvedValue(status(404));
      const result = await resolveDeclaredMarks(GTIN);
      expect(result.marks).toEqual([]);
      expect(result.reason).toBe('404-mogelijk-TM-mismatch');
    });
  });
});

describe('12.16 — tag-grens in de declared-marks/T3777-parse (prefix-collisie)', () => {
  it('nutritionalScoreProductCategoryCode lekt NIET als NutritionalScore-mark', () => {
    const xml =
      '<ns:nutritionalScoreProductCategoryCode>FRDR2023_1</ns:nutritionalScoreProductCategoryCode>' +
      '<ns:nutritionalScore>d</ns:nutritionalScore>';
    expect(parseDeclaredMarks(xml)).toEqual([
      { code: 'D', fieldType: 'NutritionalScore' },
    ]);
  });

  it('langere tags met een MARK_FIELDS-tag als prefix lekken voor géén enkel veld', () => {
    const xml =
      '<a:dietTypeCodeSubdivision>HALAL_SUB</a:dietTypeCodeSubdivision>' +
      '<a:packagingMarkedLabelAccreditationCodeExtra>FAKE_CODE</a:packagingMarkedLabelAccreditationCodeExtra>' +
      '<a:dietTypeCode>VEGAN</a:dietTypeCode>';
    expect(parseDeclaredMarks(xml)).toEqual([
      { code: 'VEGAN', fieldType: 'DietTypeCode' },
    ]);
  });

  it('parseT3777Codes negeert langere tags met de T3777-tag als prefix', () => {
    const xml =
      '<x:packagingMarkedLabelAccreditationCodeReference>NOT_A_CODE</x:packagingMarkedLabelAccreditationCodeReference>' +
      '<x:packagingMarkedLabelAccreditationCode>FSC_MIX</x:packagingMarkedLabelAccreditationCode>';
    expect(parseT3777Codes(xml)).toEqual(['FSC_MIX']);
  });

  it('tags mét attributen en self-contained whitespace blijven gewoon matchen', () => {
    const xml =
      '<gs1:nutritionalScore languageCode="nl">B</gs1:nutritionalScore>' +
      '<gs1:packagingMarkedLabelAccreditationCode codeListVersion="T3777">EU_ORGANIC</gs1:packagingMarkedLabelAccreditationCode>';
    expect(parseDeclaredMarks(xml)).toEqual(
      expect.arrayContaining([
        { code: 'B', fieldType: 'NutritionalScore' },
        { code: 'EU_ORGANIC', fieldType: 'PackagingMarkedLabelAccreditationCode' },
      ])
    );
    expect(parseT3777Codes(xml)).toEqual(['EU_ORGANIC']);
  });
});
