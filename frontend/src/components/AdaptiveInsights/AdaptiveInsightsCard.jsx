import { HiOutlineAdjustmentsHorizontal } from 'react-icons/hi2';
import './AdaptiveInsightsCard.css';

function AdaptiveInsightsCard({ recommendationsData }) {
  if (!recommendationsData) return null;

  const {
    learning_level: learningLevel,
    difficulty_adjustment: diffAdj,
    strategy_insights: insights,
    recommendations = [],
  } = recommendationsData;

  return (
    <section className="pm-card adaptive-insights-card" aria-label="Adaptive AI Strategy Insights">
      <div className="pm-section-header">
        <div className="adaptive-title-wrap">
          <HiOutlineAdjustmentsHorizontal className="adaptive-title-icon" aria-hidden="true" />
          <div>
            <h2 className="pm-section-title">Adaptive Learning Strategy</h2>
            <p className="pm-section-subtitle">
              Real-time adjustments driven by your quiz accuracy and feedback
            </p>
          </div>
        </div>
        <div className="adaptive-level-pills">
          <span className="pm-badge pm-badge-primary">Level: {learningLevel}</span>
          {diffAdj && (
            <span className="pm-badge pm-badge-neutral">
              Difficulty: {diffAdj.previous} &rarr; {diffAdj.recommended}
            </span>
          )}
        </div>
      </div>

      {insights && (
        <div className="insights-quad-grid">
          <div className="insight-box">
            <h3 className="insight-box-title">What AI Observed</h3>
            <ul className="insight-list">
              {insights.observed.map((line, idx) => (
                <li key={idx}>{line}</li>
              ))}
            </ul>
          </div>

          <div className="insight-box">
            <h3 className="insight-box-title">What AI Learned</h3>
            <ul className="insight-list">
              {insights.learned.map((line, idx) => (
                <li key={idx}>{line}</li>
              ))}
            </ul>
          </div>

          <div className="insight-box">
            <h3 className="insight-box-title">What Changed</h3>
            <ul className="insight-list">
              {insights.changed.map((line, idx) => (
                <li key={idx}>{line}</li>
              ))}
            </ul>
          </div>

          <div className="insight-box">
            <h3 className="insight-box-title">Why Strategy Changed</h3>
            <p className="insight-why-text">{insights.why}</p>
          </div>
        </div>
      )}

      {recommendations.length > 0 && (
        <div className="adaptive-rec-list">
          {recommendations.slice(0, 4).map((rec) => (
            <div key={`${rec.topic}-${rec.action}`} className="adaptive-rec-item">
              <div className="adaptive-rec-top">
                <strong>{rec.topic}</strong>
                <div className="adaptive-rec-badges">
                  <span
                    className={`pm-badge ${
                      rec.priority === 'high'
                        ? 'pm-badge-danger'
                        : rec.priority === 'medium'
                          ? 'pm-badge-warning'
                          : 'pm-badge-success'
                    }`}
                  >
                    {rec.priority} priority
                  </span>
                  <span className="pm-badge pm-badge-primary">
                    {rec.recommended_difficulty}
                  </span>
                </div>
              </div>
              <p className="adaptive-rec-reason">{rec.reason}</p>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

export default AdaptiveInsightsCard;
