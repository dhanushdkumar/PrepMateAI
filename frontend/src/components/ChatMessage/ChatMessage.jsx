import {
  HiOutlineCalendarDays,
  HiOutlineCheckCircle,
  HiOutlineClock,
  HiOutlineClipboardDocumentCheck,
  HiOutlineSparkles,
  HiOutlineUser,
} from 'react-icons/hi2';
import './ChatMessage.css';

function ChatMessage({
  message,
  showTimestamp = true,
  isLatest = false,
  onSuggestedAction,
  onSaveRoadmap,
  roadmapSaved = false,
}) {
  const isUser = message.sender === 'user';
  const actions = !isUser && Array.isArray(message.suggestedActions) ? message.suggestedActions : [];

  return (
    <div className={`chat-message-row ${isUser ? 'row-user' : 'row-ai'}`}>
      <div className={`chat-avatar ${isUser ? 'avatar-user' : 'avatar-ai'}`} aria-hidden="true">
        {isUser ? <HiOutlineUser /> : <HiOutlineSparkles />}
      </div>

      <div className={`chat-bubble-wrap ${isUser ? 'wrap-user' : 'wrap-ai'}`}>
        <div className="chat-bubble-header">
          <span className="chat-sender-name">{isUser ? 'You' : 'PrepMate AI'}</span>
          {!isUser && message.requiresClarification && (
            <span className="chat-status-tag tag-clarify">Clarifying Goal</span>
          )}
          {!isUser && message.roadmap && (
            <span className="chat-status-tag tag-roadmap">Personalized Roadmap</span>
          )}
        </div>

        <div className={`chat-bubble ${isUser ? 'bubble-user' : 'bubble-ai'}`}>
          {message.text.split('\n').map((line, idx) => (
            <p key={idx} className="chat-line">
              {line || '\u00A0'}
            </p>
          ))}
        </div>

        {!isUser && message.roadmap && (
          <div className="roadmap-card pm-card">
            <div className="roadmap-card-header">
              <div>
                <h3 className="roadmap-card-title">{message.roadmap.roadmap_title}</h3>
                <p className="roadmap-card-summary">{message.roadmap.summary}</p>
              </div>
              {onSaveRoadmap && (
                <button
                  type="button"
                  className={`pm-btn ${roadmapSaved ? 'pm-btn-secondary' : 'pm-btn-primary'} roadmap-save-btn`}
                  onClick={() => onSaveRoadmap(message.id, message.roadmap)}
                  disabled={roadmapSaved}
                >
                  {roadmapSaved ? (
                    <>
                      <HiOutlineCheckCircle aria-hidden="true" />
                      <span>Added to Learning Plans</span>
                    </>
                  ) : (
                    <>
                      <HiOutlineClipboardDocumentCheck aria-hidden="true" />
                      <span>Save Tasks to Plan</span>
                    </>
                  )}
                </button>
              )}
            </div>

            <div className="roadmap-meta-pills">
              <span className="pm-badge pm-badge-primary">{message.roadmap.target_role}</span>
              <span className="pm-badge pm-badge-neutral">{message.roadmap.skill_level}</span>
              <span className="pm-badge pm-badge-neutral">
                <HiOutlineClock aria-hidden="true" />
                {message.roadmap.daily_study_hours} hrs/day
              </span>
              {message.roadmap.target_date && (
                <span className="pm-badge pm-badge-neutral">
                  <HiOutlineCalendarDays aria-hidden="true" />
                  Target: {message.roadmap.target_date}
                </span>
              )}
            </div>

            <div className="roadmap-phases-list">
              {message.roadmap.phases.map((phase) => (
                <div key={phase.phase_number} className="roadmap-phase-box">
                  <div className="roadmap-phase-head">
                    <span className="roadmap-phase-badge">Phase {phase.phase_number}</span>
                    <strong className="roadmap-phase-name">{phase.phase_title}</strong>
                    <span className="roadmap-phase-weeks">{phase.estimated_weeks} wk(s)</span>
                  </div>

                  {phase.topics?.length > 0 && (
                    <p className="roadmap-phase-topics">
                      Topics: {phase.topics.join(' • ')}
                    </p>
                  )}

                  {phase.daily_tasks?.length > 0 && (
                    <ul className="roadmap-tasks-ul">
                      {phase.daily_tasks.map((task) => (
                        <li key={task.task_id} className="roadmap-task-li">
                          <span className="roadmap-task-title">{task.title}</span>
                          <span className="roadmap-task-meta">
                            {task.subject} &bull; {task.estimated_duration_minutes}m &bull;{' '}
                            {task.difficulty} &bull; {task.priority}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {isLatest && actions.length > 0 && onSuggestedAction && (
          <div className="suggested-actions-row" role="group" aria-label="Suggested quick replies">
            {actions.map((actionText) => (
              <button
                key={actionText}
                type="button"
                className="suggested-action-chip"
                onClick={() => onSuggestedAction(actionText)}
              >
                {actionText}
              </button>
            ))}
          </div>
        )}

        {showTimestamp && message.timestamp && (
          <span className="chat-timestamp">{message.timestamp}</span>
        )}
      </div>
    </div>
  );
}

export default ChatMessage;
