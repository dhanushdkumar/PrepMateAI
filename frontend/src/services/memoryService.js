import { apiRequest } from './httpClient';

export function getMemories(category = null) {
  const query = category && category !== 'all' ? `?category=${encodeURIComponent(category)}` : '';
  return apiRequest(`/api/memory${query}`, {
    fallbackError: 'Unable to load stored memories.',
  });
}

export function getMemorySummary() {
  return apiRequest('/api/memory/summary', {
    fallbackError: 'Unable to load memory summary.',
  });
}

export function getMemoryProfile() {
  return apiRequest('/api/memory/profile', {
    fallbackError: 'Unable to load memory profile.',
  });
}

export function getMemoryCategories() {
  return apiRequest('/api/memory/categories', {
    fallbackError: 'Unable to load memory categories.',
  });
}

export function updateMemory(memoryId, payload) {
  return apiRequest(`/api/memory/${encodeURIComponent(memoryId)}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    fallbackError: 'Failed to update memory.',
  });
}

export function deleteMemory(memoryId) {
  return apiRequest(`/api/memory/${encodeURIComponent(memoryId)}`, {
    method: 'DELETE',
    fallbackError: 'Failed to delete memory.',
  });
}

export function deleteAllMemories() {
  return apiRequest('/api/memory?confirm=true', {
    method: 'DELETE',
    fallbackError: 'Failed to clear memories.',
  });
}
