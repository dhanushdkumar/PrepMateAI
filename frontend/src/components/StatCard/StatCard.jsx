import './StatCard.css';

function StatCard({ label, value, trend, icon: Icon, tone = 'primary' }) {
  return (
    <article className="stat-card pm-card pm-card-interactive">
      <div className="stat-card-top">
        <span className="stat-card-label">{label}</span>
        {Icon && (
          <div className={`stat-card-icon stat-tone-${tone}`} aria-hidden="true">
            <Icon />
          </div>
        )}
      </div>
      <div className="stat-card-value">{value}</div>
      {trend && <p className="stat-card-trend">{trend}</p>}
    </article>
  );
}

export default StatCard;
