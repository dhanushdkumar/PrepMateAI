import {
  HiOutlineCheckCircle,
  HiOutlineClock,
  HiOutlinePlay,
} from 'react-icons/hi2';
import './TaskCard.css';

const STATUS_META = {
  completed: { label: 'Completed', badgeClass: 'pm-badge-success' },
  'in-progress': { label: 'In Progress', badgeClass: 'pm-badge-primary' },
  pending: { label: 'Pending', badgeClass: 'pm-badge-neutral' },
};

const DIFFICULTY_CLASS = {
  Easy: 'pm-badge-success',
  Medium: 'pm-badge-warning',
  Hard: 'pm-badge-danger',
};

function TaskCard({ task, onToggleComplete, onStart, onViewDetails, showPriority = false }) {
  const statusInfo = STATUS_META[task.status] || STATUS_META.pending;
  const difficultyClass = DIFFICULTY_CLASS[task.difficulty] || 'pm-badge-neutral';
  const isCompleted = task.status === 'completed';

  return (
    <article className={`task-card pm-card pm-card-interactive ${isCompleted ? 'task-completed' : ''}`}>
      <div className="task-card-main">
        <div className="task-card-header">
          <button
            type="button"
            className={`task-check-btn ${isCompleted ? 'checked' : ''}`}
            onClick={() => onToggleComplete(task.id)}
            aria-label={isCompleted ? `Mark "${task.title}" as pending` : `Mark "${task.title}" as completed`}
          >
            <HiOutlineCheckCircle />
          </button>

          <div className="task-card-titles">
            <h3 className="task-card-title">{task.title}</h3>
            <div className="task-card-meta">
              <span className="pm-badge pm-badge-primary">{task.subject}</span>
              <span className={`pm-badge ${difficultyClass}`}>{task.difficulty}</span>
              {showPriority && (
                <span className="pm-badge pm-badge-neutral">{task.priority} Priority</span>
              )}
              <span className="task-duration">
                <HiOutlineClock aria-hidden="true" />
                {task.durationMinutes} mins
              </span>
            </div>
          </div>
        </div>
      </div>

      <div className="task-card-actions">
        <span className={`pm-badge ${statusInfo.badgeClass}`}>{statusInfo.label}</span>
        <div className="task-card-buttons">
          {onViewDetails && (
            <button
              type="button"
              className="pm-btn pm-btn-secondary task-action-btn"
              onClick={() => onViewDetails(task)}
            >
              Details
            </button>
          )}
          {onStart && (
            <button
              type="button"
              className={`pm-btn ${isCompleted ? 'pm-btn-secondary' : 'pm-btn-primary'} task-action-btn`}
              onClick={() => onStart(task)}
            >
              <HiOutlinePlay aria-hidden="true" />
              <span>{isCompleted ? 'Review' : task.status === 'in-progress' ? 'Continue' : 'Start'}</span>
            </button>
          )}
        </div>
      </div>
    </article>
  );
}

export default TaskCard;
