import { useState } from 'react';
import './Chart.css';

export function WeeklyBarChart({ data, unit = 'hrs' }) {
  const [hoveredIndex, setHoveredIndex] = useState(null);
  const maxVal = Math.max(...data.map((d) => d.value), 4);
  const svgWidth = 420;
  const svgHeight = 190;
  const chartBottom = 152;
  const chartTop = 24;
  const chartHeight = chartBottom - chartTop;
  const slotWidth = svgWidth / data.length;
  const barWidth = 28;

  return (
    <div className="chart-container">
      <svg
        className="chart-svg"
        viewBox={`0 0 ${svgWidth} ${svgHeight}`}
        role="img"
        aria-label="Weekly study hours bar chart"
      >
        {[0.25, 0.5, 0.75, 1].map((fraction) => {
          const y = chartBottom - fraction * chartHeight;
          return (
            <line
              key={fraction}
              x1="12"
              y1={y}
              x2={svgWidth - 12}
              y2={y}
              className="chart-grid-line"
            />
          );
        })}

        {data.map((item, idx) => {
          const barHeight = Math.max(6, (item.value / maxVal) * chartHeight);
          const x = idx * slotWidth + (slotWidth - barWidth) / 2;
          const y = chartBottom - barHeight;
          const isHovered = hoveredIndex === idx;

          return (
            <g
              key={item.label}
              className="chart-bar-group"
              onMouseEnter={() => setHoveredIndex(idx)}
              onMouseLeave={() => setHoveredIndex(null)}
            >
              <rect
                x={x}
                y={y}
                width={barWidth}
                height={barHeight}
                rx="8"
                className={`chart-bar ${isHovered ? 'active' : ''}`}
              />
              {isHovered && (
                <text
                  x={x + barWidth / 2}
                  y={Math.max(14, y - 8)}
                  textAnchor="middle"
                  className="chart-value-label"
                >
                  {item.value} {unit}
                </text>
              )}
              <text
                x={x + barWidth / 2}
                y={svgHeight - 12}
                textAnchor="middle"
                className="chart-axis-label"
              >
                {item.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function PerformanceLineChart({ data }) {
  const [activeIndex, setActiveIndex] = useState(data.length - 1);
  const svgWidth = 480;
  const svgHeight = 200;
  const padX = 36;
  const topY = 24;
  const bottomY = 158;
  const usableWidth = svgWidth - padX * 2;
  const usableHeight = bottomY - topY;
  const minScore = 40;
  const maxScore = 100;

  const points = data.map((item, idx) => {
    const x = data.length > 1 ? padX + (idx / (data.length - 1)) * usableWidth : svgWidth / 2;
    const ratio = (item.score - minScore) / (maxScore - minScore);
    const y = bottomY - ratio * usableHeight;
    return { ...item, x, y };
  });

  const polylinePoints = points.map((p) => `${p.x},${p.y}`).join(' ');
  const areaPath =
    points.length > 0
      ? `M ${points[0].x},${bottomY} ` +
        points.map((p) => `L ${p.x},${p.y}`).join(' ') +
        ` L ${points[points.length - 1].x},${bottomY} Z`
      : '';

  const activePoint = points[activeIndex] || points[points.length - 1];

  return (
    <div className="chart-container">
      <svg
        className="chart-svg"
        viewBox={`0 0 ${svgWidth} ${svgHeight}`}
        role="img"
        aria-label="Performance history trend chart"
      >
        {[50, 70, 90].map((val) => {
          const ratio = (val - minScore) / (maxScore - minScore);
          const y = bottomY - ratio * usableHeight;
          return (
            <g key={val}>
              <line x1={padX} y1={y} x2={svgWidth - padX} y2={y} className="chart-grid-line" />
              <text x="6" y={y + 4} className="chart-axis-label">
                {val}%
              </text>
            </g>
          );
        })}

        {areaPath && <path d={areaPath} className="chart-area-fill" />}
        {polylinePoints && <polyline points={polylinePoints} className="chart-line-stroke" />}

        {points.map((pt, idx) => (
          <g
            key={pt.label}
            className="chart-point-group"
            onMouseEnter={() => setActiveIndex(idx)}
          >
            <circle
              cx={pt.x}
              cy={pt.y}
              r={idx === activeIndex ? 6.5 : 4.5}
              className={`chart-dot ${idx === activeIndex ? 'active' : ''}`}
            />
            <text x={pt.x} y={svgHeight - 14} textAnchor="middle" className="chart-axis-label">
              {pt.label}
            </text>
          </g>
        ))}
      </svg>

      {activePoint && (
        <div className="chart-caption-bar">
          <span>
            <strong>{activePoint.label}</strong> ({activePoint.date}) &mdash; {activePoint.focus}
          </span>
          <span className="pm-badge pm-badge-primary">Score: {activePoint.score}%</span>
        </div>
      )}
    </div>
  );
}

export function TaskDonutChart({ completed, inProgress, pending }) {
  const total = completed + inProgress + pending;
  const radius = 56;
  const circumference = 2 * Math.PI * radius;

  const completedLen = total > 0 ? (completed / total) * circumference : 0;
  const inProgressLen = total > 0 ? (inProgress / total) * circumference : 0;
  const pendingLen = total > 0 ? (pending / total) * circumference : 0;

  const percent = total > 0 ? Math.round((completed / total) * 100) : 0;

  return (
    <div className="donut-wrapper">
      <svg
        className="donut-svg"
        viewBox="0 0 150 150"
        role="img"
        aria-label={`Task completion breakdown: ${percent}% completed`}
      >
        <circle cx="75" cy="75" r={radius} className="donut-track" />
        {pendingLen > 0 && (
          <circle
            cx="75"
            cy="75"
            r={radius}
            className="donut-segment donut-pending"
            strokeDasharray={`${pendingLen} ${circumference}`}
            strokeDashoffset={-(completedLen + inProgressLen)}
          />
        )}
        {inProgressLen > 0 && (
          <circle
            cx="75"
            cy="75"
            r={radius}
            className="donut-segment donut-progress"
            strokeDasharray={`${inProgressLen} ${circumference}`}
            strokeDashoffset={-completedLen}
          />
        )}
        {completedLen > 0 && (
          <circle
            cx="75"
            cy="75"
            r={radius}
            className="donut-segment donut-completed"
            strokeDasharray={`${completedLen} ${circumference}`}
            strokeDashoffset="0"
          />
        )}
        <text x="75" y="72" textAnchor="middle" className="donut-center-value">
          {percent}%
        </text>
        <text x="75" y="90" textAnchor="middle" className="donut-center-label">
          Done
        </text>
      </svg>

      <div className="donut-legend">
        <div className="donut-legend-item">
          <span className="legend-dot dot-completed" />
          <span>Completed</span>
          <strong>{completed}</strong>
        </div>
        <div className="donut-legend-item">
          <span className="legend-dot dot-progress" />
          <span>In Progress</span>
          <strong>{inProgress}</strong>
        </div>
        <div className="donut-legend-item">
          <span className="legend-dot dot-pending" />
          <span>Pending</span>
          <strong>{pending}</strong>
        </div>
      </div>
    </div>
  );
}
