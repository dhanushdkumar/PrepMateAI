import { apiRequest } from './httpClient';

export function generateQuiz(payload) {
  return apiRequest('/api/learning/quiz/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    fallbackError: 'Unable to generate adaptive quiz.',
  });
}

export function submitQuiz(quizId, payload) {
  return apiRequest(`/api/learning/quiz/${encodeURIComponent(quizId)}/submit`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    fallbackError: 'Unable to submit quiz answers.',
  });
}

export function getQuizHistory() {
  return apiRequest('/api/learning/quiz/history', {
    fallbackError: 'Unable to load quiz history.',
  });
}

export function getPerformance() {
  return apiRequest('/api/learning/performance', {
    fallbackError: 'Unable to load learning performance.',
  });
}

export function getTopicPerformance(topic) {
  return apiRequest(`/api/learning/performance/${encodeURIComponent(topic)}`, {
    fallbackError: 'Unable to load topic performance.',
  });
}

export function getRecommendations() {
  return apiRequest('/api/learning/recommendations', {
    fallbackError: 'Unable to load adaptive recommendations.',
  });
}

export function submitFeedback(payload) {
  return apiRequest('/api/learning/feedback', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    fallbackError: 'Unable to submit learning feedback.',
  });
}

export function getActivities() {
  return apiRequest('/api/learning/activities', {
    fallbackError: 'Unable to load learning activities.',
  });
}

export function completeActivity(activityId, timeSpent = 20) {
  return apiRequest(`/api/learning/activities/${encodeURIComponent(activityId)}/complete`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ time_spent: timeSpent }),
    fallbackError: 'Unable to complete learning activity.',
  });
}

export function adaptLearningPlan(payload) {
  return apiRequest('/api/learning/plan/adapt', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    fallbackError: 'Unable to adapt learning plan.',
  });
}

export function seedDemoScenario() {
  return apiRequest('/api/learning/demo/seed', {
    method: 'POST',
    fallbackError: 'Unable to load hackathon demo scenario.',
  });
}

export function resetDemoScenario() {
  return apiRequest('/api/learning/demo/reset', {
    method: 'POST',
    fallbackError: 'Unable to reset hackathon demo data.',
  });
}
