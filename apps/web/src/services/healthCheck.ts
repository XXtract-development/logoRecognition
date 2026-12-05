/**
 * Health Check Service
 * Verifies backend API connectivity
 */

import { APP_CONFIG } from '@/constants';

export interface HealthCheckResult {
  healthy: boolean;
  api: boolean;
  latency?: number;
  error?: string;
  timestamp: string;
}

export interface BackendStatus {
  isHealthy: boolean;
  isChecking: boolean;
  lastCheck: HealthCheckResult | null;
  error: string | null;
}

const DEFAULT_TIMEOUT = 5000;

/**
 * Check if the API endpoint is reachable
 */
export async function checkApiHealth(timeout = DEFAULT_TIMEOUT): Promise<{ healthy: boolean; latency: number; error?: string }> {
  const startTime = performance.now();
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeout);

  try {
    // Try the health endpoint first
    // Strip /api from the URL if present since health endpoint is at root
    let baseUrl = APP_CONFIG.apiBaseUrl;
    if (baseUrl.endsWith('/api')) {
      baseUrl = baseUrl.slice(0, -4);
    }

    const apiUrl = baseUrl.startsWith('http')
      ? baseUrl
      : `${window.location.origin}${baseUrl}`;

    const response = await fetch(`${apiUrl}/health`, {
      method: 'GET',
      signal: controller.signal,
      headers: {
        'Accept': 'application/json',
      },
    });

    clearTimeout(timeoutId);
    const latency = Math.round(performance.now() - startTime);

    if (response.ok) {
      return { healthy: true, latency };
    }

    // If health endpoint returns error, still consider API reachable but unhealthy
    return {
      healthy: false,
      latency,
      error: `API returned status ${response.status}`
    };
  } catch (error) {
    clearTimeout(timeoutId);
    const latency = Math.round(performance.now() - startTime);

    if (error instanceof Error) {
      if (error.name === 'AbortError') {
        return { healthy: false, latency, error: 'Health check timed out' };
      }
      return { healthy: false, latency, error: error.message };
    }

    return { healthy: false, latency, error: 'Unknown error' };
  }
}

/**
 * Perform a full health check of all backend services
 */
export async function performHealthCheck(timeout = DEFAULT_TIMEOUT): Promise<HealthCheckResult> {
  const apiResult = await checkApiHealth(timeout);

  return {
    healthy: apiResult.healthy,
    api: apiResult.healthy,
    latency: apiResult.latency,
    error: !apiResult.healthy && apiResult.error ? `API: ${apiResult.error}` : undefined,
    timestamp: new Date().toISOString(),
  };
}

/**
 * Create a health check poller that periodically checks backend health
 */
export function createHealthCheckPoller(
  onStatusChange: (result: HealthCheckResult) => void,
  interval = 30000,
  timeout = DEFAULT_TIMEOUT
): { start: () => void; stop: () => void; checkNow: () => Promise<HealthCheckResult> } {
  let intervalId: ReturnType<typeof setInterval> | null = null;
  let isRunning = false;

  const checkNow = async (): Promise<HealthCheckResult> => {
    const result = await performHealthCheck(timeout);
    onStatusChange(result);
    return result;
  };

  const start = () => {
    if (isRunning) return;
    isRunning = true;

    // Initial check
    checkNow();

    // Set up periodic checks
    intervalId = setInterval(checkNow, interval);
  };

  const stop = () => {
    if (intervalId) {
      clearInterval(intervalId);
      intervalId = null;
    }
    isRunning = false;
  };

  return { start, stop, checkNow };
}
