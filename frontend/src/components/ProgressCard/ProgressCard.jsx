import './ProgressCard.css';

function ProgressCard({ subject, percentage, subtitle }) {
  const clamped = Math.max(0, Math.min(100, percentage));

  return (
    <div className="progress-item">
      <div className="progress-item-header">
        <div>
          <span className="progress-item-label">{subject}</span>
          {subtitle && <span className="progress-item-sub">{subtitle}</span>}
        </div>
        <span className="progress-item-value">{clamped}%</span>
      </div>

      <svg
        className="progress-bar-svg"
        viewBox="0 0 100 6"
        preserveAspectRatio="none"
        role="progressbar"
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`${subject} proficiency ${clamped}%`}
      >
        <rect className="progress-bar-track" x="0" y="0" width="100" height="6" rx="3" />
        <rect className="progress-bar-fill" x="0" y="0" width={clamped} height="6" rx="3" />
      </svg>
    </div>
  );
}

export default ProgressCard;
