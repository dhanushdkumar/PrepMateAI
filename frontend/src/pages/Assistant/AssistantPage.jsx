import { useEffect, useRef, useState } from 'react';
import {
  HiOutlineArrowPath,
  HiOutlineChatBubbleLeftRight,
  HiOutlineExclamationTriangle,
  HiOutlinePlus,
  HiOutlineSparkles,
  HiOutlineXMark,
} from 'react-icons/hi2';
import ChatInput from '../../components/ChatInput/ChatInput';
import ChatMessage from '../../components/ChatMessage/ChatMessage';
import { useApp } from '../../context/AppContext';
import {
  ASSISTANT_SUGGESTIONS,
  getConversationHistory,
  sendChatMessage,
} from '../../services/chatService';
import './AssistantPage.css';

const CONVERSATION_STORAGE_KEY = 'prepmate_active_conversation_id';

function formatTimestamp(isoOrDate) {
  const date = isoOrDate ? new Date(isoOrDate) : new Date();
  if (Number.isNaN(date.getTime())) {
    return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function mapHistoryMessages(historyItems) {
  return historyItems.map((item) => ({
    id: item.id,
    sender: item.role === 'assistant' ? 'ai' : 'user',
    text: item.content,
    timestamp: formatTimestamp(item.created_at),
    intent: item.intent,
    requiresClarification: item.requires_clarification,
    suggestedActions: item.suggested_actions || [],
    roadmap: item.roadmap || null,
  }));
}

function AssistantPage() {
  const { settings, importRoadmapTasks } = useApp();
  const [conversationId, setConversationId] = useState(() => {
    try {
      return localStorage.getItem(CONVERSATION_STORAGE_KEY) || null;
    } catch {
      return null;
    }
  });
  const [messages, setMessages] = useState([]);
  const [collectedInfo, setCollectedInfo] = useState(null);
  const [isResponding, setIsResponding] = useState(false);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [savedRoadmapIds, setSavedRoadmapIds] = useState({});
  const [statusNotice, setStatusNotice] = useState('');
  const messagesEndRef = useRef(null);

  useEffect(() => {
    let isMounted = true;

    async function restoreConversation() {
      if (!conversationId) return;
      setIsLoadingHistory(true);
      try {
        const data = await getConversationHistory(conversationId);
        if (!isMounted) return;
        setMessages(mapHistoryMessages(data.messages || []));
        setCollectedInfo(data.collected_information || null);
      } catch (err) {
        if (!isMounted) return;
        if (err.statusCode === 404) {
          setConversationId(null);
          try {
            localStorage.removeItem(CONVERSATION_STORAGE_KEY);
          } catch {
            // Ignore storage errors
          }
        } else {
          setErrorMessage(err.message);
        }
      } finally {
        if (isMounted) {
          setIsLoadingHistory(false);
        }
      }
    }

    restoreConversation();
    return () => {
      isMounted = false;
    };
  }, []);

  useEffect(() => {
    if (settings.chat.autoScroll && messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isResponding, settings.chat.autoScroll]);

  function persistConversationId(nextId) {
    setConversationId(nextId);
    try {
      if (nextId) {
        localStorage.setItem(CONVERSATION_STORAGE_KEY, nextId);
      } else {
        localStorage.removeItem(CONVERSATION_STORAGE_KEY);
      }
    } catch {
      // Ignore storage errors
    }
  }

  async function handleSendMessage(promptText) {
    if (isResponding) return;
    setErrorMessage('');
    setStatusNotice('');

    const optimisticUserMsg = {
      id: `msg-user-${Date.now()}`,
      sender: 'user',
      text: promptText,
      timestamp: formatTimestamp(),
    };

    setMessages((prev) => [...prev, optimisticUserMsg]);
    setIsResponding(true);

    try {
      const response = await sendChatMessage(promptText, conversationId);
      persistConversationId(response.conversation_id);
      if (response.collected_information) {
        setCollectedInfo(response.collected_information);
      }

      const aiMsg = {
        id: `msg-ai-${Date.now()}`,
        sender: 'ai',
        text: response.message,
        timestamp: formatTimestamp(),
        intent: response.intent,
        requiresClarification: response.requires_clarification,
        suggestedActions: response.suggested_actions || [],
        roadmap: response.roadmap || null,
      };
      setMessages((prev) => [...prev, aiMsg]);
    } catch (err) {
      setMessages((prev) => prev.filter((item) => item.id !== optimisticUserMsg.id));
      setErrorMessage(
        err?.message || 'Unable to generate a response right now. Please try again.'
      );
    } finally {
      setIsResponding(false);
    }
  }

  function handleNewConversation() {
    persistConversationId(null);
    setMessages([]);
    setCollectedInfo(null);
    setErrorMessage('');
    setStatusNotice('');
    setIsResponding(false);
  }

  function handleSaveRoadmap(messageId, roadmap) {
    const addedCount = importRoadmapTasks(roadmap);
    setSavedRoadmapIds((prev) => ({ ...prev, [messageId]: true }));
    setStatusNotice(
      addedCount > 0
        ? `Added ${addedCount} generated tasks to your Learning Plans.`
        : 'All tasks from this roadmap are already in your Learning Plans.'
    );
  }

  const contextTags = collectedInfo
    ? [
        collectedInfo.target_role && `Role: ${collectedInfo.target_role}`,
        collectedInfo.programming_language && `Lang: ${collectedInfo.programming_language}`,
        collectedInfo.skill_level && `Level: ${collectedInfo.skill_level}`,
        collectedInfo.daily_study_hours && `Hours: ${collectedInfo.daily_study_hours}/day`,
        collectedInfo.target_date && `Target: ${collectedInfo.target_date}`,
      ].filter(Boolean)
    : [];

  return (
    <div className="assistant-page">
      {errorMessage && (
        <div className="assistant-error-banner" role="alert">
          <div className="assistant-banner-info">
            <HiOutlineExclamationTriangle aria-hidden="true" />
            <span>{errorMessage}</span>
          </div>
          <button
            type="button"
            className="assistant-dismiss-btn"
            onClick={() => setErrorMessage('')}
            aria-label="Dismiss error"
          >
            <HiOutlineXMark />
          </button>
        </div>
      )}

      {statusNotice && (
        <div className="pm-preview-banner" role="status">
          <span>{statusNotice}</span>
          <button
            type="button"
            className="assistant-dismiss-btn"
            onClick={() => setStatusNotice('')}
            aria-label="Dismiss notice"
          >
            <HiOutlineXMark />
          </button>
        </div>
      )}

      <section className="chat-workspace pm-card" aria-label="PrepMate AI Chat Workspace">
        <div className="chat-header">
          <div className="chat-header-agent">
            <div className="chat-header-avatar" aria-hidden="true">
              <HiOutlineSparkles />
            </div>
            <div>
              <h2 className="chat-header-title">PrepMate AI Agent</h2>
              <p className="chat-header-subtitle">
                Gemini-Powered Placement Preparation &amp; Roadmap Mentor
              </p>
            </div>
          </div>

          <div className="chat-header-actions">
            <button
              type="button"
              className="pm-btn pm-btn-secondary assistant-new-btn"
              onClick={handleNewConversation}
            >
              <HiOutlinePlus aria-hidden="true" />
              <span>New Conversation</span>
            </button>
            {messages.length > 0 && (
              <button
                type="button"
                className="pm-btn pm-btn-ghost assistant-reset-btn"
                onClick={handleNewConversation}
              >
                <HiOutlineArrowPath aria-hidden="true" />
                <span>Reset</span>
              </button>
            )}
          </div>
        </div>

        {contextTags.length > 0 && (
          <div className="chat-context-bar" aria-label="Captured student context">
            <span className="context-bar-label">Session Context:</span>
            {contextTags.map((tag) => (
              <span key={tag} className="pm-badge pm-badge-primary">
                {tag}
              </span>
            ))}
          </div>
        )}

        <div className="chat-messages-area">
          {isLoadingHistory ? (
            <div className="assistant-loading-state" role="status">
              <span className="typing-dot" />
              <span className="typing-dot" />
              <span className="typing-dot" />
              <span>Loading conversation history...</span>
            </div>
          ) : messages.length === 0 ? (
            <div className="assistant-welcome">
              <div className="assistant-welcome-avatar" aria-hidden="true">
                <HiOutlineSparkles />
              </div>
              <h2 className="assistant-welcome-title">Hello! I&apos;m PrepMate AI.</h2>
              <p className="assistant-welcome-desc">
                Your personal placement preparation assistant. Tell me your goals, and I&apos;ll
                help you achieve them.
              </p>

              {settings.chat.showSuggestions && (
                <div className="suggestion-grid" aria-label="Suggested Prompts">
                  {ASSISTANT_SUGGESTIONS.map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      className="suggestion-card pm-card pm-card-interactive"
                      onClick={() => handleSendMessage(item.prompt)}
                      disabled={isResponding}
                    >
                      <span className="pm-badge pm-badge-primary">{item.tag}</span>
                      <span className="suggestion-title">{item.title}</span>
                      <span className="suggestion-hint">
                        <HiOutlineChatBubbleLeftRight aria-hidden="true" />
                        <span>Start goal-based session</span>
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="chat-thread">
              {messages.map((message, index) => (
                <ChatMessage
                  key={message.id}
                  message={message}
                  showTimestamp={settings.chat.showTimestamps}
                  isLatest={index === messages.length - 1}
                  onSuggestedAction={handleSendMessage}
                  onSaveRoadmap={handleSaveRoadmap}
                  roadmapSaved={Boolean(savedRoadmapIds[message.id])}
                />
              ))}

              {isResponding && (
                <div className="typing-indicator" role="status" aria-live="polite">
                  <span className="typing-dot" />
                  <span className="typing-dot" />
                  <span className="typing-dot" />
                  <span className="typing-text">PrepMate AI is thinking...</span>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        <div className="chat-footer">
          <ChatInput onSend={handleSendMessage} disabled={isResponding || isLoadingHistory} />
        </div>
      </section>
    </div>
  );
}

export default AssistantPage;
