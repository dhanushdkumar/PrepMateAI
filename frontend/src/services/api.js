import { apiRequest } from './httpClient';

/**
 * Queries the backend health-check endpoint.
 * @returns {Promise<{status: string, message: string}>}
 */
export async function fetchHealthStatus() {
  return apiRequest('/api/health', {
    method: 'GET',
    timeoutMs: 8000,
    fallbackError: 'Health check failed.',
  });
}
