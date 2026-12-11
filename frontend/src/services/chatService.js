import { ApiRequestError, apiRequest } from './httpClient';

export { ApiRequestError };

export const ASSISTANT_SUGGESTIONS = [
  {
    id: 'sug-java',
    title: 'Prepare for Java Interview',
    prompt: 'I want to prepare for Java Developer placement interviews.',
    tag: 'Core Language',
  },
  {
    id: 'sug-dsa',
    title: 'Create a DSA Roadmap',
    prompt: 'Create a structured DSA roadmap for technical placement interviews.',
    tag: 'Problem Solving',
  },
  {
    id: 'sug-aptitude',
    title: 'Improve Aptitude Skills',
    prompt: 'Help me improve quantitative aptitude and logical reasoning for placement tests.',
    tag: 'Assessments',
  },
  {
    id: 'sug-tech',
    title: 'Prepare for Technical Interviews',
    prompt: 'I want to prepare for technical interviews. Guide me step by step.',
    tag: 'Interview Prep',
  },
];

/**
 * Send a message to the PrepMate AI FastAPI + Gemini backend.
 * @param {string} message
 * @param {string | null} conversationId
 */
export async function sendChatMessage(message, conversationId = null) {
  return apiRequest('/api/chat/message', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      conversation_id: conversationId || null,
      message,
    }),
    fallbackError: 'PrepMate AI encountered an error.',
  });
}

/**
 * Retrieve persisted conversation history by ID.
 * @param {string} conversationId
 */
export async function getConversationHistory(conversationId) {
  return apiRequest(`/api/chat/conversations/${encodeURIComponent(conversationId)}`, {
    method: 'GET',
    fallbackError: 'Could not load the previous conversation.',
  });
}

/**
 * Directly generate a structured placement roadmap.
 * @param {{ goal: string, skill_level: string, daily_study_hours: number, target_date?: string }} payload
 */
export async function generateLearningPlan(payload) {
  return apiRequest('/api/planning/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    fallbackError: 'Failed to generate learning roadmap.',
  });
}
