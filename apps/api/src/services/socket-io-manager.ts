/**
 * Live update hooks. No endpoint serves live updates any more, so every send is a no-op.
 * The methods stay so that their callers keep the same signatures.
 */

interface TrainingUpdate {
  jobId: string;
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled';
  progress: number;
  currentEpoch?: number;
  totalEpochs?: number;
  currentAccuracy?: number;
  currentLoss?: number;
  eta?: number;
  message?: string;
}

class SocketIOManager {
  sendTrainingUpdate(_update: TrainingUpdate): void {}

  notifyTrainingStarted(_jobId: string, _batchId: string, _config: unknown): void {}

  notifyFeedbackReceived(_logId: string, _isCorrect: boolean): void {}

  notifyRetrainingTriggered(_batchId: string, _reason: string): void {}

  broadcastAll(_event: string, _data: unknown): void {}
}

export const socketIOManager = new SocketIOManager();
export default socketIOManager;
