import '@testing-library/jest-dom';
import { act, cleanup } from '@testing-library/react';
import { message, Modal } from 'antd';
import { afterEach } from 'vitest';

// antd's static message and Modal render outside the tree that testing-library
// unmounts, so they survive the test. Clear them after every test.
// The real setTimeout is captured at load: a test may use fake timers.
const realSetTimeout = globalThis.setTimeout;

const flush = () => act(() => new Promise<void>((resolve) => realSetTimeout(resolve, 0)));

afterEach(async () => {
  // Unmount first (this hook runs before testing-library's own cleanup), so a mounted
  // component cannot raise a new message after the destroy below.
  cleanup();
  await flush();
  // message.destroy() creates a holder when none exists, so only call it when one is there.
  if (document.querySelector('.ant-message')) {
    act(() => message.destroy());
  }
  act(() => Modal.destroyAll());
  // In jsdom the confirm dialog leaves the DOM only after its close timer, so flush once more.
  await flush();
});

// Mock matchMedia for Ant Design components
// Use a non-mock function to avoid being reset by vitest's mockReset
const matchMediaMock = (query: string) => ({
  matches: false,
  media: query,
  onchange: null,
  addListener: () => {},
  removeListener: () => {},
  addEventListener: () => {},
  removeEventListener: () => {},
  dispatchEvent: () => true,
});

Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: matchMediaMock,
});

// Mock IntersectionObserver
class MockIntersectionObserver {
  observe() {}
  disconnect() {}
  unobserve() {}
}
Object.defineProperty(window, 'IntersectionObserver', {
  writable: true,
  value: MockIntersectionObserver,
});

// Mock ResizeObserver
class MockResizeObserver {
  observe() {}
  disconnect() {}
  unobserve() {}
}
Object.defineProperty(window, 'ResizeObserver', {
  writable: true,
  value: MockResizeObserver,
});

// jsdom doesn't implement URL object-URL helpers; the review deck creates/revokes
// object URLs for crop/source blobs. Provide no-op stubs so components that cache
// and revoke them don't throw during render/unmount.
if (typeof URL.createObjectURL !== 'function') {
  URL.createObjectURL = () => 'blob:mock';
}
if (typeof URL.revokeObjectURL !== 'function') {
  URL.revokeObjectURL = () => {};
}

// Mock getComputedStyle to handle Ant Design style calculations
const originalGetComputedStyle = window.getComputedStyle;
window.getComputedStyle = (elt: Element, pseudoElt?: string | null) => {
  try {
    return originalGetComputedStyle(elt, pseudoElt);
  } catch {
    return {} as CSSStyleDeclaration;
  }
};

// Suppress noisy console errors in tests
const originalError = console.error;
console.error = (...args: unknown[]) => {
  const msg = String(args[0]);
  if (
    msg.includes('Warning:') ||
    msg.includes('act(') ||
    msg.includes('Not implemented: HTMLCanvasElement') ||
    msg.includes('Error: Uncaught') ||
    msg.includes('Consider adding an error boundary')
  ) {
    return;
  }
  originalError.call(console, ...args);
};
