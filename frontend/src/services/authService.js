import { apiRequest } from './httpClient';

export function registerAccount(payload) {
  return apiRequest('/api/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    fallbackError: 'Unable to create your account.',
  });
}

export function loginAccount(payload) {
  return apiRequest('/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    fallbackError: 'Unable to sign in.',
  });
}

export function fetchCurrentAccount() {
  return apiRequest('/api/auth/me', {
    method: 'GET',
    fallbackError: 'Unable to verify your session.',
  });
}

export function logoutAccount() {
  return apiRequest('/api/auth/logout', {
    method: 'POST',
    fallbackError: 'Unable to confirm sign out.',
  });
}
