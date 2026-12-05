/**
 * Story 12.12 — Nutri-Score vorm-oogst: de mens moet de exacte letter
 * (NUTRISCORE_A..E) kunnen kiezen/bevestigen via de bestaande relabel-picker
 * (Story 12.7) wanneer een vorm-geharveste kandidaat in de wachtrij staat
 * (AC2). Dit dekt de "verifieer/borg" van Task 2/3: de picker bevat al de
 * volledige KEURMERK_CODES-universe (incl. de 5 Nutri-Score-codes,
 * keurmerk-codes.ts), dus dit bewijst dat gedrag met een echte render + klik
 * i.p.v. het alleen op de databron te vertrouwen.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

vi.mock('@/services/artworkReviewService', () => ({
  acceptReviewItem: vi.fn(),
  rejectReviewItem: vi.fn(),
  reopenReviewItem: vi.fn(),
  annotateReviewItem: vi.fn(),
  fetchReviewItemCropBlob: vi.fn(),
  fetchReviewItemArtworkBlob: vi.fn(),
  fetchReviewItemSourceBlob: vi.fn(),
  fetchDeclaredMarks: vi.fn(),
  fetchNominationEnabled: vi.fn(),
}));

const { stableT, stableI18n } = vi.hoisted(() => ({
  stableT: (key: string, opts?: unknown) => {
    if (typeof opts === 'string') return opts;
    if (opts && typeof opts === 'object' && 'defaultValue' in opts) {
      let s = (opts as { defaultValue: string }).defaultValue;
      for (const [k, v] of Object.entries(opts as Record<string, unknown>)) {
        if (k !== 'defaultValue') s = s.replace(`{{${k}}}`, String(v));
      }
      return s;
    }
    return key;
  },
  stableI18n: { language: 'nl', changeLanguage: () => {} },
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: stableT, i18n: stableI18n }),
}));

import MobileReviewDeck from './MobileReviewDeck';
import {
  acceptReviewItem,
  fetchReviewItemCropBlob,
  fetchReviewItemArtworkBlob,
  fetchReviewItemSourceBlob,
  fetchDeclaredMarks,
  fetchNominationEnabled,
  type ArtworkReviewItem,
} from '@/services/artworkReviewService';

// A vorm-geharveste kandidaat (Story 12.12): provisionele code, geen letter
// nog bevestigd. De t3777Code hier is bewust de NUTRISCORE-placeholder (grove
// kleur-gok onduidelijk) — precies het geval waarin de mens de letter MOET
// kiezen via de picker.
const harvestedItem: ArtworkReviewItem = {
  id: 'ri-nutriscore-1',
  gtin: '08718989912451',
  t3777Code: 'NUTRISCORE',
  cropPath: 'artwork-crops/08718989912451/12_12_a.png',
  bbox: { x: 0, y: 0, width: 40, height: 40 },
  confidence: 0.62,
  method: 'embedding-shape',
  reason: '12.12 nutriscore-vorm-oogst (letter-onafhankelijk)',
  sourceFile: 'a.jpg',
  status: 'open',
  createdAt: '2026-07-13T00:00:00Z',
  updatedAt: '2026-07-13T00:00:00Z',
};

// One paste instead of a keystroke per character: every keystroke redraws the
// whole code list, which made this the slowest file in the suite.
async function search(user: ReturnType<typeof userEvent.setup>, term: string) {
  await user.click(await screen.findByTestId('deck-relabel-open'));
  await user.click(await screen.findByPlaceholderText('Zoek keurmerk…'));
  await user.paste(term);
}

async function pick(user: ReturnType<typeof userEvent.setup>, code: string) {
  await search(user, code);
  await user.click(await screen.findByText(code));
}

const itemFor = (letter: string): ArtworkReviewItem => ({
  ...harvestedItem,
  id: `ri-nutriscore-${letter}`,
});

describe('Story 12.12 — relabel-picker biedt de 5 Nutri-Score-letters', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    (acceptReviewItem as ReturnType<typeof vi.fn>).mockResolvedValue({ status: 'registered' });
    (fetchReviewItemCropBlob as ReturnType<typeof vi.fn>).mockResolvedValue(null);
    (fetchReviewItemArtworkBlob as ReturnType<typeof vi.fn>).mockResolvedValue(null);
    (fetchReviewItemSourceBlob as ReturnType<typeof vi.fn>).mockResolvedValue(null);
    (fetchDeclaredMarks as ReturnType<typeof vi.fn>).mockResolvedValue({ gtin: 'g', marks: [], reason: 'ok' });
    (fetchNominationEnabled as ReturnType<typeof vi.fn>).mockResolvedValue(false);
  });

  it('zoeken op "nutriscore" toont alle 5 letters (A t/m E)', async () => {
    const user = userEvent.setup();
    render(<MobileReviewDeck items={[harvestedItem]} canMutate />);

    await search(user, 'NUTRISCORE_');

    for (const letter of ['A', 'B', 'C', 'D', 'E']) {
      expect(await screen.findByText(`NUTRISCORE_${letter}`)).toBeInTheDocument();
    }
  });

  it('kiezen van NUTRISCORE_C stuurt de accept met exact die letter mee', async () => {
    const user = userEvent.setup();
    render(<MobileReviewDeck items={[harvestedItem]} canMutate />);

    await pick(user, 'NUTRISCORE_C');

    await waitFor(() =>
      expect(acceptReviewItem).toHaveBeenCalledWith('ri-nutriscore-1', 'NUTRISCORE_C')
    );
  });

  it.each(['A', 'B', 'D', 'E'])('kiezen van letter %s werkt evengoed', async (letter) => {
    const user = userEvent.setup();
    render(<MobileReviewDeck items={[itemFor(letter)]} canMutate />);

    await pick(user, `NUTRISCORE_${letter}`);

    await waitFor(() => expect(acceptReviewItem).toHaveBeenCalled());
    expect(acceptReviewItem).toHaveBeenCalledTimes(1);
    expect(acceptReviewItem).toHaveBeenCalledWith(`ri-nutriscore-${letter}`, `NUTRISCORE_${letter}`);
  });

  it('na een keuze schuift de deck door en werkt de picker op de volgende kaart', async () => {
    const user = userEvent.setup();
    render(<MobileReviewDeck items={[itemFor('A'), itemFor('B')]} canMutate />);

    await pick(user, 'NUTRISCORE_A');
    // The picker closes when the accept has been handled and the deck has moved on.
    await waitFor(() =>
      expect(screen.getByTestId('deck-relabel')).toHaveClass('ant-drawer-content-wrapper-hidden')
    );
    await pick(user, 'NUTRISCORE_B');

    await waitFor(() => expect(acceptReviewItem).toHaveBeenCalledTimes(2));
    expect((acceptReviewItem as ReturnType<typeof vi.fn>).mock.calls).toEqual([
      ['ri-nutriscore-A', 'NUTRISCORE_A'],
      ['ri-nutriscore-B', 'NUTRISCORE_B'],
    ]);
  });
});
