/**
 * Export Utilities
 * Functions for exporting data to various formats
 */

import Papa from 'papaparse';
import type { RecognitionResult } from '@/types';
import { formatDate, formatConfidence } from './format';

export const exportToJSON = (results: RecognitionResult[]): void => {
  const dataStr = JSON.stringify(results, null, 2);
  const dataBlob = new Blob([dataStr], { type: 'application/json' });
  downloadBlob(dataBlob, `logo-recognition-results-${Date.now()}.json`);
};

export const exportToCSV = (results: RecognitionResult[]): void => {
  const flatData = results.flatMap((result) =>
    result.detections.map((detection) => ({
      'Result ID': result.id,
      'Image URL': result.imageUrl,
      'Brand Name': detection.brandName,
      'Confidence': formatConfidence(detection.confidence),
      'Bounding Box X': detection.boundingBox.x,
      'Bounding Box Y': detection.boundingBox.y,
      'Bounding Box Width': detection.boundingBox.width,
      'Bounding Box Height': detection.boundingBox.height,
      'Processed At': formatDate(result.processedAt),
      'Processing Time': `${result.processingTime}ms`,
      'Status': result.status,
    }))
  );

  const csv = Papa.unparse(flatData);
  const csvBlob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  downloadBlob(csvBlob, `logo-recognition-results-${Date.now()}.csv`);
};

export const downloadBlob = (blob: Blob, filename: string): void => {
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.URL.revokeObjectURL(url);
};