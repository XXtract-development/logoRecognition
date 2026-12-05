/**
 * /recognize stays usable without the live connection.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { act, render, screen, waitFor } from '@testing-library/react';
import { message } from 'antd';
import { BackendStatusProvider } from '@/contexts/BackendStatusContext';
import { useRecognitionStore } from '@stores/recognitionStore';
import type { UploadedImage } from '@/types/recognition';
import { RecognitionInterface } from './RecognitionInterface';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));
vi.mock('react-intersection-observer', () => ({
  useInView: () => ({ ref: () => {}, inView: true }),
}));
// Canvas and file reading are not available in jsdom: keep their props, not their drawing.
const uploader: { onUpload?: (image: UploadedImage) => void; disabled?: boolean } = {};
vi.mock('./ImageUploader', () => ({
  ImageUploader: (props: { onUpload: (image: UploadedImage) => void; disabled?: boolean }) => {
    Object.assign(uploader, props);
    return null;
  },
}));
vi.mock('./BoundingBoxCanvas', () => ({
  BoundingBoxCanvas: ({ image }: { image: UploadedImage }) => <div>preview {image.name}</div>,
}));

const image = { id: 'img-1', name: 'a.png', dataUrl: 'data:image/png;base64,AA==' } as UploadedImage;
let apiStatus = 200;

beforeEach(() => {
  apiStatus = 200;
  useRecognitionStore.setState({ currentImage: null, results: [], isProcessing: false, progress: 0 });
  vi.stubGlobal('fetch', async (input: string) =>
    String(input).endsWith('/health')
      ? new Response('{}', { status: apiStatus })
      : new Response('<!doctype html>', { status: 200 })
  );
});

afterEach(() => vi.unstubAllGlobals());

async function open() {
  const warning = vi.spyOn(message, 'warning').mockImplementation((() => {}) as never);
  const errors = vi.spyOn(console, 'error').mockImplementation(() => {});
  const view = render(
    <BackendStatusProvider>
      <RecognitionInterface />
    </BackendStatusProvider>
  );
  await waitFor(() => expect(screen.queryByText('Checking...')).not.toBeInTheDocument());
  return { ...view, warning, errors };
}

describe('recognition screen without live updates', () => {
  it('shows a green "API Online" badge and no real-time alert', async () => {
    const { errors } = await open();
    expect(screen.getByText('API Online')).toHaveStyle({ backgroundColor: 'rgb(82, 196, 26)' });
    expect(screen.queryByText('Real-time Updates Unavailable')).not.toBeInTheDocument();
    expect(errors).not.toHaveBeenCalled();
  });

  it('previews a chosen image, warns and starts no processing', async () => {
    const { warning, errors } = await open();
    const processing = vi.fn();
    const unsubscribe = useRecognitionStore.subscribe((s) => s.isProcessing && processing());
    await act(async () => uploader.onUpload!(image));
    unsubscribe();
    expect(screen.getByText('preview a.png')).toBeInTheDocument();
    expect(warning).toHaveBeenCalledWith('connection.websocketUnavailable');
    expect(processing).not.toHaveBeenCalled();
    expect(uploader.disabled).toBe(false);
    expect(errors).not.toHaveBeenCalled();
  });

  it('keeps the existing behaviour when the API is unhealthy', async () => {
    apiStatus = 503;
    const { warning } = await open();
    expect(screen.getByText('Backend Offline')).toBeInTheDocument();
    expect(screen.getByText('Backend Unavailable')).toBeInTheDocument();
    await act(async () => uploader.onUpload!(image));
    expect(warning).toHaveBeenCalledWith('connection.backendUnavailable');
  });

  it('ignores a file that finishes reading after the user left', async () => {
    const { warning, unmount } = await open();
    const late = uploader.onUpload!;
    unmount();
    const before = useRecognitionStore.getState();
    await act(async () => late(image));
    expect(useRecognitionStore.getState()).toBe(before);
    expect(warning).not.toHaveBeenCalled();
  });
});
