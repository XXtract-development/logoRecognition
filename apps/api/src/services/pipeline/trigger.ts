/**
 * Retraining Trigger Service (Epic 9, Story 9.2)
 *
 * Evaluates retraining conditions with configurable thresholds (AC1).
 * Stores concrete reason text with each notification (AC2); no live update is sent.
 * Persists notifications to RetrainingNotification table so offline managers
 * do not miss triggers (AC3).
 * Redis-based dedup prevents duplicate notifications within the dedup window (AC4).
 *
 * Cron schedule: RETRAINING_CRON env (default: '0 6 * * *' — daily 06:00)
 * Dedup window: RETRAINING_DEDUP_HOURS env (default: 24)
 */

import crypto from 'crypto';
import { Queue } from 'bullmq';
import { getRedisConnection } from './queue';
import { submitTrainingFlow, getActiveTrainingFlowJobId } from './training-flow';
import prisma from '../../core/db';
import { socketIOManager } from '../socket-io-manager';
import { createLogger } from '../../core/logger';

const logger = createLogger('pipeline-trigger');

// ============================================
// Types
// ============================================

export interface RetrainingThresholds {
  minFeedbackCount: number;
  minUnincorporatedRatio: number;
  lowAccuracyThreshold: number;
}

export interface TriggerResult {
  shouldRetrain: boolean;
  reasons: string[];
}

export interface EmitContext {
  emit: (event: string, data: unknown) => void;
}

// ============================================
// Dedup helpers
// ============================================

const DEDUP_HOURS = parseInt(process.env.RETRAINING_DEDUP_HOURS || '24', 10);

/**
 * Compute a deterministic triggerId from the reason list + current time window.
 * Two identical reason lists within the same dedup window produce the same ID.
 *
 * Exported so the auto-start path can reuse the exact same dedup identity as the
 * notification path (one trigger → one notification → at most one auto-start).
 */
export function computeTriggerId(reasons: string[]): string {
  const windowStart = Math.floor(Date.now() / (DEDUP_HOURS * 3600 * 1000));
  const raw = [...reasons].sort().join('|') + ':' + windowStart;
  return crypto.createHash('sha256').update(raw).digest('hex').slice(0, 64);
}

/**
 * In-process dedup cache (augments Redis dedup).
 * Prevents duplicate notifications within the same API process lifecycle,
 * even when Redis is mocked in tests.
 * Key: triggerId → expiry timestamp (ms)
 */
const inProcessDedupCache = new Map<string, number>();

function isInProcessDupliciate(triggerId: string): boolean {
  const expiry = inProcessDedupCache.get(triggerId);
  if (expiry === undefined) return false;
  if (Date.now() > expiry) {
    inProcessDedupCache.delete(triggerId);
    return false;
  }
  return true;
}

function markInProcessDedup(triggerId: string): void {
  inProcessDedupCache.set(triggerId, Date.now() + DEDUP_HOURS * 3600 * 1000);
}

// ============================================
// Core business logic
// ============================================

/**
 * Evaluate whether retraining is needed against configurable thresholds.
 * Reads current counts from the database.
 *
 * AC1: thresholds come from the passed config object, not hardcoded constants.
 */
export async function evaluateRetrainingTrigger(
  thresholds: RetrainingThresholds
): Promise<TriggerResult> {
  const { minFeedbackCount, minUnincorporatedRatio, lowAccuracyThreshold } = thresholds;

  const [totalFeedback, unincorporated] = await Promise.all([
    prisma.feedbackEntry.count(),
    prisma.feedbackEntry.count({ where: { incorporated: false } }),
  ]);

  const reasons: string[] = [];

  // Condition 1: enough unincorporated feedback
  const unincorporatedRatio = totalFeedback > 0 ? unincorporated / totalFeedback : 0;
  if (totalFeedback >= minFeedbackCount && unincorporatedRatio >= minUnincorporatedRatio) {
    reasons.push(
      `${unincorporated} nieuwe gevalideerde annotaties sinds laatste training`
    );
  }

  // Condition 2: model accuracy dropped below threshold
  const activeModel = await prisma.modelVersion.findFirst({
    where: { isActive: true },
    orderBy: { createdAt: 'desc' },
  });

  if (activeModel && activeModel.accuracy !== null && activeModel.accuracy !== undefined) {
    if (activeModel.accuracy < lowAccuracyThreshold) {
      reasons.push(
        `Modelnauwkeurigheid (${(activeModel.accuracy * 100).toFixed(1)}%) is gedaald onder de drempel (${(lowAccuracyThreshold * 100).toFixed(1)}%)`
      );
    }
  }

  return {
    shouldRetrain: reasons.length > 0,
    reasons,
  };
}

/**
 * Persist a trigger notification. The emit that follows is a no-op.
 *
 * AC2: concrete reason text stored with the persisted notification.
 * AC3: persisted to RetrainingNotification before emit.
 * AC4: Redis-based dedup — second call within the window is a no-op.
 */
export async function notifyRetrainingRecommended(
  trigger: TriggerResult,
  ctx: EmitContext
): Promise<void> {
  if (!trigger.shouldRetrain || trigger.reasons.length === 0) {
    return;
  }

  const triggerId = computeTriggerId(trigger.reasons);
  const dedupKey = `retraining:dedup:${triggerId}`;
  const ttlSeconds = DEDUP_HOURS * 3600;

  // 1. In-process dedup (fast path, also works in tests without real Redis)
  if (isInProcessDupliciate(triggerId)) {
    logger.info('Retraining trigger dedup (in-process) — skipping duplicate notification', { triggerId });
    return;
  }

  // Mark dedup in-process immediately (before async Redis to prevent races)
  markInProcessDedup(triggerId);

  // 2. Redis dedup (crash-resistant, survives API restarts — AC4)
  const redis = getRedisConnection();
  const existing = await redis.get(dedupKey);

  if (existing) {
    logger.info('Retraining trigger dedup (Redis) — skipping duplicate notification', { triggerId });
    return;
  }

  // Set dedup key in Redis BEFORE persisting / emitting (prevents race conditions on restart)
  await redis.setex(dedupKey, ttlSeconds, '1');

  // Persist to DB (AC3: offline managers can see it on page load)
  try {
    await prisma.retrainingNotification.create({
      data: {
        triggerId,
        reasons: trigger.reasons,
        status: 'unread',
      },
    });
  } catch (error: unknown) {
    // Unique constraint violation means another process already inserted — that's OK
    const isUniqueViolation =
      error instanceof Error && error.message.includes('Unique constraint');
    if (!isUniqueViolation) {
      logger.error('Failed to persist retraining notification', {
        triggerId,
        error: error instanceof Error ? error.message : 'Unknown error',
      });
      // Remove dedup key so the next attempt can retry
      await redis.del(dedupKey);
      throw error;
    }
    logger.info('Retraining notification already exists (concurrent insert)', { triggerId });
    return;
  }

  // Emit hook (no-op): the persisted row is the notification (AC2: concrete reason text)
  ctx.emit('retraining_recommended', {
    triggerId,
    reasons: trigger.reasons,
    timestamp: new Date().toISOString(),
  });

  logger.info('Retraining recommended notification sent', {
    triggerId,
    reasons: trigger.reasons,
  });
}

// ============================================
// Auto-start training flow (Story 9.3, Gap #3)
// ============================================

/**
 * Auto-start a full training flow when retraining is recommended.
 *
 * Dedup: keyed on the same triggerId as the notification, so one trigger spawns
 * at most one flow within the dedup window (survives API restarts via Redis).
 * Concurrency (AC3): if a training flow is already in progress, skip — never run
 * two at once.
 *
 * Returns the flowId when a flow was started, or null when skipped (dedup or
 * already-active).
 */
export async function autoStartTrainingFlow(trigger: TriggerResult): Promise<string | null> {
  if (!trigger.shouldRetrain || trigger.reasons.length === 0) {
    return null;
  }

  const triggerId = computeTriggerId(trigger.reasons);
  const startedKey = `retraining:flow-started:${triggerId}`;
  const redis = getRedisConnection();

  // Dedup: this trigger already started a flow within the window.
  const alreadyStarted = await redis.get(startedKey);
  if (alreadyStarted) {
    logger.info('Auto-start skipped — flow already started for this trigger', { triggerId });
    return null;
  }

  // Concurrency=1: never start a second flow while one is in progress.
  const activeJobId = await getActiveTrainingFlowJobId();
  if (activeJobId) {
    logger.info('Auto-start skipped — a training flow is already active', { triggerId, activeJobId });
    return null;
  }

  // Mark started BEFORE submit (TTL = dedup window) to prevent a restart race.
  await redis.setex(startedKey, DEDUP_HOURS * 3600, '1');

  try {
    const { flowId } = await submitTrainingFlow({
      triggerId,
      triggerReasons: trigger.reasons,
    });
    logger.info('Auto-started training flow from retraining trigger', { triggerId, flowId });
    return flowId;
  } catch (error) {
    // Roll back the dedup key so a later check can retry.
    await redis.del(startedKey);
    logger.error('Auto-start training flow failed', {
      triggerId,
      error: error instanceof Error ? error.message : 'Unknown error',
    });
    throw error;
  }
}

// ============================================
// Cron scheduler registration
// ============================================

const RETRAINING_CRON = process.env.RETRAINING_CRON || '0 6 * * *';

/**
 * Register the retraining-check repeatable job with BullMQ.
 * Called once at startup (from queue init or main.ts).
 */
/**
 * Run one scheduled retraining-check: evaluate conditions, notify, and (gap #3)
 * auto-start the flow when retraining is recommended.
 *
 * Exported so the SINGLE training-flow worker (workers.ts) can route the
 * `retraining-check` job here. There is intentionally NO separate Worker for the
 * cron job: BullMQ does not partition consumers by job name, so a second worker
 * on the 'training' queue would steal flow-step jobs (and vice-versa). One queue,
 * one worker, all job names routed in processTrainingJob's switch.
 */
export async function runRetrainingCheck(): Promise<void> {
  logger.info('Running scheduled retraining condition check');

  const thresholds: RetrainingThresholds = {
    minFeedbackCount: parseInt(process.env.RETRAINING_MIN_FEEDBACK_COUNT || '100', 10),
    minUnincorporatedRatio: parseFloat(process.env.RETRAINING_MIN_UNINCORPORATED_RATIO || '0.1'),
    lowAccuracyThreshold: parseFloat(process.env.RETRAINING_LOW_ACCURACY_THRESHOLD || '0.85'),
  };

  const trigger = await evaluateRetrainingTrigger(thresholds);

  if (trigger.shouldRetrain) {
    await notifyRetrainingRecommended(trigger, {
      emit: (event, data) => socketIOManager.broadcastAll(event, data),
    });
    // Gap #3: auto-start the full training flow (dedup + concurrency guarded).
    await autoStartTrainingFlow(trigger);
  }
}

/**
 * Register the repeatable retraining-check job on the 'training' queue.
 * The job is PROCESSED by the single training-flow worker (registerTrainingFlowWorker),
 * which routes 'retraining-check' to runRetrainingCheck(). This function only
 * schedules the repeatable job — it does NOT create a worker.
 */
export async function registerRetrainingCronJob(): Promise<void> {
  const connection = getRedisConnection();

  const queue = new Queue('training', { connection });

  await queue.add(
    'retraining-check',
    {},
    {
      repeat: { pattern: RETRAINING_CRON },
      jobId: 'retraining-check-cron',
    }
  );

  await queue.close();

  logger.info('Retraining cron job scheduled (processed by the training-flow worker)', {
    cron: RETRAINING_CRON,
  });
}
