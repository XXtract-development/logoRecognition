/**
 * antd's static message and Modal render outside the tree that testing-library
 * unmounts. The shared setup removes them, so none outlives its test and redraws
 * after the test environment is gone.
 */
import { screen } from '@testing-library/react';
import { message, Modal } from 'antd';
import { afterAll, describe, expect, it, vi, type MockInstance } from 'vitest';

const leftovers = () => document.querySelectorAll('.ant-message-notice, .ant-modal-confirm');

describe('static antd overlays', () => {
  describe('a test that raises nothing', () => {
    let destroy: MockInstance;
    // destroy() would create a message holder when there is none.
    afterAll(() => expect(destroy).not.toHaveBeenCalled());

    it('leaves antd message alone', () => {
      destroy = vi.spyOn(message, 'destroy');
    });
  });

  it('shows a message and a confirm dialog', async () => {
    message.success('first message');
    Modal.confirm({ title: 'first dialog' });

    expect(await screen.findByText('first message')).toBeInTheDocument();
    expect((await screen.findAllByText('first dialog')).length).toBeGreaterThan(0);
  });

  it('are gone in the next test', () => {
    expect(leftovers()).toHaveLength(0);
  });

  describe('raised on the last line of a test', () => {
    afterAll(async () => {
      await new Promise((resolve) => setTimeout(resolve, 100));
      expect(document.querySelectorAll('.ant-message-notice')).toHaveLength(0);
    });

    it('does not wait for the message', () => {
      message.success('never awaited');
    });
  });

  it('a test may leave fake timers on', () => {
    vi.useFakeTimers();
    message.success('raised under fake timers');
  });

  it('and the cleanup still ran', () => {
    vi.useRealTimers();
    expect(document.querySelectorAll('.ant-message-notice')).toHaveLength(0);
  });
});
