import { describe, it, expect, vi } from 'vitest';
import { exportToCSV } from './export';

describe('exportToCSV', () => {
  it('writes the header row (SPEC-dependabot-critical-high CAP-1: unchanged)', async () => {
    let blob: Blob | undefined;
    // spyOn, so restoreMocks puts the globals back
    vi.spyOn(window.URL, 'createObjectURL').mockImplementation((b) => {
      blob = b as Blob;
      return 'blob:x';
    });
    vi.spyOn(window.URL, 'revokeObjectURL').mockImplementation(() => {});
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});

    exportToCSV([
      {
        id: 'r1',
        imageUrl: 'u',
        processedAt: new Date(0),
        processingTime: 1,
        status: 'completed',
        detections: [{ brandName: 'b', confidence: 0.5, boundingBox: { x: 1, y: 2, width: 3, height: 4 } }],
      } as never,
    ]);

    const text = await new Promise<string>((resolve) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result as string);
      reader.readAsText(blob!);
    });
    expect(text.split(/\r?\n/)[0]).toBe(
      'Result ID,Image URL,Brand Name,Confidence,Bounding Box X,Bounding Box Y,Bounding Box Width,Bounding Box Height,Processed At,Processing Time,Status'
    );
  });
});
