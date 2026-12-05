import { ghsReviewRoutes } from './api/v1/ghs-review';
/**
 * Logo Recognition API Gateway
 * Main entry point for the Fastify server
 */

import Fastify, { FastifyInstance } from 'fastify';
import cors from '@fastify/cors';
import helmet from '@fastify/helmet';
import rateLimit from '@fastify/rate-limit';
import websocket from '@fastify/websocket';
import multipart from '@fastify/multipart';
import cookie from '@fastify/cookie';
import fastifyStatic from '@fastify/static';
import path from 'path';
import { EventEmitter } from 'events';
import type { Server } from 'http';

import { errorHandler } from './middleware/errorHandler';
import { tracingMiddleware, responseLogger } from './middleware/tracing';
import { ignoreBodylessDeleteContentType } from './middleware/bodylessDelete';
import { recognitionRoutes } from './api/v1/recognition';
import { legacyDetectRoutes } from './api/legacy-detect';
import { storagePreviewRoutes } from './api/v1/storage-preview';
import { healthRoutes } from './api/v1/health';
import { trainingRoutes } from './api/v1/training';
import { authRoutes } from './api/v1/auth';
import { imageRoutes } from './api/v1/images';
import { categoryRoutes } from './api/v1/categories';
import { annotationRoutes } from './api/v1/annotations';
import { feedbackRoutes } from './api/v1/feedback';
import { statsRoutes } from './api/v1/stats';
import { referenceLogosRoutes } from './api/v1/reference-logos';
import { artworkPipelineRoutes } from './api/v1/artwork-pipeline';
import { verifyDeclaredRoutes } from './api/v1/verify-declared';
import { pipelineRoutes } from './api/v1/pipeline';
import { logoScanRoutes } from './api/v1/logo-scans';
import { registerLogoScanWorker } from './services/pipeline/logo-scan-flow';
import { registerLogoScanCleanup } from './services/pipeline/logo-scan-cleanup';
import { flywheelRoutes } from './api/v1/flywheel';
import { registerRetrainingCronJob } from './services/pipeline/trigger';
import { registerTrainingFlowWorker, registerDetectionWorker, registerFlywheelWorker, closePipelineWorkers } from './services/pipeline/workers';
import { registerFlywheelSchedulers } from './services/flywheel/scheduler';
import { installCatalogDeclarationProvider } from './services/t3777-declarations';
import { logger } from './core/logger';
import { wsManager } from './services/websocket-manager';
import { socketIOManager, SOCKET_IO_PATH } from './services/socket-io-manager';

// The semicolon delimiter was the fastify 4 default. It is missing from the router option types, so this
// is a separate object; caseSensitive (the default) gives TypeScript a known property to accept it by.
const routerOptions = { caseSensitive: true, useSemicolonDelimiter: true };

// Create Fastify instance
const app: FastifyInstance = Fastify({
  logger: false, // We use our own logger
  requestIdHeader: 'x-request-id',
  genReqId: () => crypto.randomUUID(),
  trustProxy: true,
  routerOptions,
});

async function startServer() {
  try {
    // ==========================================
    // Security Middleware
    // ==========================================

    // Helmet for security headers
    await app.register(helmet, {
      contentSecurityPolicy: {
        directives: {
          defaultSrc: ["'self'"],
          imgSrc: ["'self'", 'data:', 'https:', 'blob:'],
          scriptSrc: ["'self'", "'unsafe-inline'"],
          styleSrc: ["'self'", "'unsafe-inline'"],
          connectSrc: ["'self'", 'ws:', 'wss:', process.env.CORS_ORIGIN || 'http://localhost:3000'].filter(Boolean),
          fontSrc: ["'self'", 'data:'],
          workerSrc: ["'self'", 'blob:'],
        },
      },
    });

    // CORS configuration
    await app.register(cors, {
      origin: process.env.CORS_ORIGIN?.split(',') || ['http://localhost:3000'],
      credentials: true,
      methods: ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'],
    });

    // Rate limiting
    await app.register(rateLimit, {
      max: parseInt(process.env.RATE_LIMIT_MAX || '100', 10),
      timeWindow: parseInt(process.env.RATE_LIMIT_WINDOW || '60000', 10),
      // Story 12.13: `@fastify/rate-limit` does `throw errorResponseBuilder(req, context)`
      // (see its index.js) and expects the thrown value to carry `statusCode` — its own
      // default builder does exactly that (`err.statusCode = context.statusCode`). Our
      // previous builder returned a plain object literal WITHOUT `statusCode`, so the
      // global errorHandler's `error.statusCode || 500` fell through to 500 INTERNAL_ERROR
      // instead of the existing 429 branch, masking real rate-limit rejections as server
      // errors. Fix: throw a real `Error` (mirroring the plugin's own default builder) with
      // `statusCode` set — this also restores `error.message`/`error.stack` fidelity in the
      // errorHandler's log line, which a plain object literal did not carry. `ban` is never
      // configured on this plugin registration (no `ban` option below), so the 403-ban path
      // is not reachable here — statusCode is unconditionally 429.
      errorResponseBuilder: () => {
        const err = new Error('Too many requests, please slow down') as Error & {
          statusCode: number;
        };
        err.statusCode = 429;
        return err;
      },
    });

    // ==========================================
    // Request Processing
    // ==========================================

    // Cookie support for authentication
    await app.register(cookie, {
      secret: process.env.COOKIE_SECRET || (process.env.NODE_ENV === 'production' ? (() => { throw new Error('COOKIE_SECRET is required in production'); })() : 'cookie-secret-change-in-production'),
      parseOptions: {},
    });

    // Multipart/form-data support for file uploads
    await app.register(multipart, {
      limits: {
        fileSize: 10 * 1024 * 1024, // 10MB
        files: 10,
      },
    });

    // WebSocket support. The plugin routes every upgrade through Fastify, which would write a response into
    // Socket.IO's socket, so upgrades for Socket.IO's path are kept away from it.
    const upgrades = new EventEmitter();
    app.server.on('upgrade', (req, socket, head) => {
      if (!req.url?.startsWith(`${SOCKET_IO_PATH}/`)) upgrades.emit('upgrade', req, socket, head);
    });
    await app.register(websocket, { options: { server: upgrades as unknown as Server } });

    // Fastify 5 only matches the exact JSON media type; keep parsing suffixed ones such as application/json-patch+json.
    app.addContentTypeParser(/^application\/json[-+a-z]/i, { parseAs: 'string' }, app.getDefaultJsonParser('error', 'error'));

    // ==========================================
    // Hooks
    // ==========================================

    // Request tracing
    app.addHook('onRequest', tracingMiddleware);
    app.addHook('onResponse', responseLogger);

    app.addHook('onRequest', ignoreBodylessDeleteContentType);

    // Error handler
    app.setErrorHandler(errorHandler);

    // ==========================================
    // API Routes
    // ==========================================

    // Health check routes
    await app.register(healthRoutes, { prefix: '/health' });

    // API v1 routes
    await app.register(authRoutes, { prefix: '/api/v1' });
    await app.register(imageRoutes, { prefix: '/api/v1' });
    await app.register(categoryRoutes, { prefix: '/api/v1' });
    await app.register(recognitionRoutes, { prefix: '/api/v1' });
    await app.register(legacyDetectRoutes);
    await app.register(storagePreviewRoutes, { prefix: '/api/v1' });
    await app.register(trainingRoutes, { prefix: '/api/v1' });
    await app.register(annotationRoutes, { prefix: '/api/v1' });
    await app.register(feedbackRoutes, { prefix: '/api/v1' });
    await app.register(statsRoutes, { prefix: '/api/v1' });
    await app.register(referenceLogosRoutes, { prefix: '/api/v1' });
    await app.register(artworkPipelineRoutes, { prefix: '/api/v1' });
    await app.register(verifyDeclaredRoutes, { prefix: '/api/v1' });
    await app.register(pipelineRoutes, { prefix: '/api/v1' });
    await app.register(logoScanRoutes, { prefix: '/api/v1' });
    await app.register(flywheelRoutes, { prefix: '/api/v1' });
    await app.register(ghsReviewRoutes, { prefix: '/api/v1' });

    // ==========================================
    // Static Files (Monolith: serve frontend build)
    // ==========================================
    const publicDir = path.join(__dirname, '..', 'public');
    await app.register(fastifyStatic, {
      root: publicDir,
      prefix: '/',
      wildcard: false,
    });

    // SPA fallback: serve index.html for non-API routes
    app.setNotFoundHandler((request, reply) => {
      if (request.url.startsWith('/api/') || request.url.startsWith('/health')) {
        reply.status(404).send({ error: { code: 'NOT_FOUND', message: 'Route not found' } });
      } else {
        reply.sendFile('index.html', publicDir);
      }
    });

    // ==========================================
    // WebSocket Routes
    // ==========================================

    app.register(async function (fastify) {
      fastify.get('/api/v1/ws', { websocket: true }, (socket, req) => {
        const clientId = req.id;
        logger.info('WebSocket connection established', { clientId });

        // Register with WebSocket manager
        wsManager.registerClient(clientId, socket);

        socket.on('message', (message: Buffer) => {
          try {
            const data = JSON.parse(message.toString());
            logger.debug('WebSocket message received', { type: data.type, clientId });

            // Handle different message types
            switch (data.type) {
              case 'subscribe':
                // Generic subscription
                if (data.topic) {
                  wsManager.subscribe(clientId, data.topic);
                }
                break;

              case 'unsubscribe':
                if (data.topic) {
                  wsManager.unsubscribe(clientId, data.topic);
                }
                break;

              case 'subscribe_training':
                // Subscribe to specific training job updates
                if (data.job_id) {
                  wsManager.subscribe(clientId, `training:${data.job_id}`);
                }
                // Also subscribe to all training updates
                wsManager.subscribe(clientId, 'training:*');
                socket.send(
                  JSON.stringify({
                    type: 'subscribed',
                    topic: data.job_id ? `training:${data.job_id}` : 'training:*',
                  })
                );
                break;

              case 'subscribe_recognition':
                wsManager.subscribe(clientId, 'recognition:*');
                socket.send(
                  JSON.stringify({
                    type: 'subscribed',
                    topic: 'recognition:*',
                  })
                );
                break;

              case 'subscribe_feedback':
                wsManager.subscribe(clientId, 'feedback:*');
                socket.send(
                  JSON.stringify({
                    type: 'subscribed',
                    topic: 'feedback:*',
                  })
                );
                break;

              case 'ping':
                wsManager.handlePing(clientId);
                break;

              default:
                socket.send(
                  JSON.stringify({
                    type: 'error',
                    message: 'Unknown message type',
                  })
                );
            }
          } catch (error) {
            logger.error('WebSocket message parse error', {
              error: error instanceof Error ? error.message : 'Unknown error',
              clientId,
            });
            socket.send(
              JSON.stringify({
                type: 'error',
                message: 'Invalid message format',
              })
            );
          }
        });

        socket.on('close', () => {
          wsManager.unregisterClient(clientId);
          logger.info('WebSocket connection closed', { clientId });
        });

        socket.on('error', (error) => {
          logger.error('WebSocket error', {
            clientId,
            error: error.message,
          });
          wsManager.unregisterClient(clientId);
        });
      });
    });

    // ==========================================
    // API Info Route (not '/' to avoid conflict with static files)
    // ==========================================

    app.get('/api', async () => ({
      service: 'Logo Recognition API Gateway',
      version: process.env.npm_package_version || '1.0.0',
      docs: '/docs',
      health: '/health',
    }));

    // ==========================================
    // Start Server
    // ==========================================

    const port = parseInt(process.env.PORT || '8000', 10);
    const host = process.env.HOST || '0.0.0.0';

    await app.listen({ port, host });

    // Initialize Socket.IO with the HTTP server
    const httpServer = app.server;
    socketIOManager.initialize(httpServer);

    // Register pipeline cron jobs (Epic 9 — retraining trigger scheduler)
    // Only register when Redis is configured and not in test mode
    if (process.env.REDIS_URL && process.env.NODE_ENV !== 'test') {
      registerRetrainingCronJob().catch((err) => {
        logger.warn('Failed to register retraining cron job (Redis may not be ready)', {
          error: err instanceof Error ? err.message : 'Unknown error',
        });
      });

      // Story 9.3: register the worker that processes the four training-flow steps
      // (incorporate-feedback → build-batch → train-model → evaluate-model).
      try {
        registerTrainingFlowWorker();
      } catch (err) {
        logger.warn('Failed to register training-flow worker (Redis may not be ready)', {
          error: err instanceof Error ? err.message : 'Unknown error',
        });
      }

      // Story 8-3D: install the real catalog-API T3777 declaration provider as
      // the detection-flow default (only when CATALOG_API_KEY is set; otherwise
      // the empty provider stays the default — all detections to review).
      try {
        installCatalogDeclarationProvider();
      } catch (err) {
        logger.warn('Failed to install catalog declaration provider', {
          error: err instanceof Error ? err.message : 'Unknown error',
        });
      }

      // Story 8-3O: register the artwork-detection worker (localize → classify
      // → crosscheck → register). Queued jobs survive restarts (AC4).
      try {
        registerDetectionWorker();
      } catch (err) {
        logger.warn('Failed to register detection worker (Redis may not be ready)', {
          error: err instanceof Error ? err.message : 'Unknown error',
        });
      }

      // Story 1.2: worker for the asynchronous logo-scan queue (state in Redis).
      try {
        registerLogoScanWorker();
      } catch (err) {
        logger.warn('Failed to register logo-scan worker (Redis may not be ready)', {
          error: err instanceof Error ? err.message : 'Unknown error',
        });
      }

      // Story 1.3: daily removal of logo scans older than 12 months.
      registerLogoScanCleanup().catch((err) => {
        logger.warn('Failed to register logo-scan cleanup (Redis may not be ready)', {
          error: err instanceof Error ? err.message : 'Unknown error',
        });
      });

      // Story 13.4: register the flywheel worker (concurrency 1 — nightly
      // promotion loop + watchdog) and its Job Schedulers (upsertJobScheduler,
      // AD-6). ONLY this worker instantiates/advances promotion batches (AD-15).
      try {
        registerFlywheelWorker();
        registerFlywheelSchedulers().catch((err) => {
          logger.warn('Failed to register flywheel Job Schedulers (Redis may not be ready)', {
            error: err instanceof Error ? err.message : 'Unknown error',
          });
        });
      } catch (err) {
        logger.warn('Failed to register flywheel worker (Redis may not be ready)', {
          error: err instanceof Error ? err.message : 'Unknown error',
        });
      }
    }

    logger.info(`API Gateway started`, {
      host,
      port,
      nodeEnv: process.env.NODE_ENV || 'development',
      socketIO: true,
    });

    console.log(`
╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║   🚀 Logo Recognition API Gateway                        ║
║                                                           ║
║   Server:     http://${host}:${port}                      ║
║   Health:     http://${host}:${port}/health               ║
║   API:        http://${host}:${port}/api/v1               ║
║   WebSocket:  ws://${host}:${port}/api/v1/ws              ║
║   Socket.IO:  ws://${host}:${port}/socket.io              ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝
    `);
  } catch (err) {
    logger.error('Failed to start server', {
      error: err instanceof Error ? err.message : 'Unknown error',
      stack: err instanceof Error ? err.stack : undefined,
    });
    process.exit(1);
  }
}

// Graceful shutdown
const gracefulShutdown = async (signal: string) => {
  logger.info(`Received ${signal}, shutting down gracefully...`);

  try {
    // Close Socket.IO connections
    socketIOManager.closeAll();
    logger.info('Socket.IO connections closed');

    // Close WebSocket connections
    wsManager.closeAll();
    logger.info('WebSocket connections closed');

    await closePipelineWorkers();
    logger.info('Pipeline workers closed');

    await app.close();
    logger.info('Server closed');
    process.exit(0);
  } catch (error) {
    logger.error('Error during shutdown', {
      error: error instanceof Error ? error.message : 'Unknown error',
    });
    process.exit(1);
  }
};

process.on('SIGTERM', () => gracefulShutdown('SIGTERM'));
process.on('SIGINT', () => gracefulShutdown('SIGINT'));

// Start the server
startServer();
