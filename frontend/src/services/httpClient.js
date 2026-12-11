export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
).replace(/\/$/, '');

const DEFAULT_TIMEOUT_MS = 35000;
let csrfToken = '';

export function setCsrfToken(token) {
  csrfToken = typeof token === 'string' ? token : '';
}

export class ApiRequestError extends Error {
  constructor(message, statusCode = 0, field = '') {
    super(message);
    this.name = 'ApiRequestError';
    this.statusCode = statusCode;
    this.field = field;
  }
}

async function extractErrorInfo(response, fallbackMessage) {
  try {
    const payload = await response.json();
    const detail = payload?.detail;
    if (detail?.message) return { message: detail.message, field: detail.field || '' };
    if (typeof detail === 'string') return { message: detail, field: '' };
    if (Array.isArray(detail) && detail.length > 0) {
      return {
        message: detail[0].message || fallbackMessage,
        field: String(detail[0].field || '').split('.').pop(),
      };
    }
    if (payload?.message) return { message: payload.message, field: '' };
  } catch {
    // Ignore non-JSON error body
  }
  return { message: fallbackMessage, field: '' };
}

/**
 * Shared HTTP JSON client with credential cookies, CSRF headers, and request timeouts.
 * @param {string} path
 * @param {RequestInit & { timeoutMs?: number, fallbackError?: string }} options
 */
export async function apiRequest(path, options = {}) {
  const {
    timeoutMs = DEFAULT_TIMEOUT_MS,
    fallbackError,
    headers = {},
    signal: externalSignal,
    ...fetchOptions
  } = options;

  const controller = new AbortController();
  const timerId = setTimeout(() => controller.abort(), timeoutMs);

  const onExternalAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort();
    } else {
      externalSignal.addEventListener('abort', onExternalAbort, { once: true });
    }
  }

  const finalHeaders = {
    Accept: 'application/json',
    ...headers,
  };

  const method = (fetchOptions.method || 'GET').toUpperCase();
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method) && csrfToken) {
    finalHeaders['X-CSRF-Token'] = csrfToken;
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...fetchOptions,
      credentials: 'include',
      headers: finalHeaders,
      signal: controller.signal,
    });
  } catch (err) {
    if (err?.name === 'AbortError') {
      throw new ApiRequestError(
        'The request timed out or was cancelled. Please try again.'
      );
    }
    throw new ApiRequestError(
      'Unable to reach the PrepMate AI backend. Please verify the FastAPI server is running.'
    );
  } finally {
    clearTimeout(timerId);
    if (externalSignal) {
      externalSignal.removeEventListener('abort', onExternalAbort);
    }
  }

  if (!response.ok) {
    const { message, field } = await extractErrorInfo(
      response,
      fallbackError || `Request failed with status ${response.status}.`
    );
    if (
      response.status === 401 &&
      !path.startsWith('/api/auth/')
    ) {
      window.dispatchEvent(new CustomEvent('prepmate:unauthorized'));
    }
    throw new ApiRequestError(message, response.status, field);
  }

  if (response.status === 204) return null;
  return response.json();
}
