import { useCallback, useEffect, useState } from 'react';
import {
  HiOutlineArrowTrendingUp,
  HiOutlineCheckBadge,
  HiOutlineClock,
  HiOutlineFire,
} from 'react-icons/hi2';
import AdaptiveInsightsCard from '../../components/AdaptiveInsights/AdaptiveInsightsCard';
import {
  PerformanceLineChart,
  TaskDonutChart,
  WeeklyBarChart,
} from '../../components/Chart/Chart';
import FeedbackForm from '../../components/Feedback/FeedbackForm';
import ProgressCard from '../../components/ProgressCard/ProgressCard';
import StatCard from '../../components/StatCard/StatCard';
import { useApp } from '../../context/AppContext';
import {
  PERFORMANCE_HISTORY,
  STREAK_DAYS,
  SUBJECT_BASE_PROFICIENCY,
  WEEKLY_STUDY_HOURS,
} from '../../data/mockData';
import {
  getActivities,
  getPerformance,
  getQuizHistory,
  getRecommendations,
} from '../../services/learningService';
import './ProgressPage.css';

function ProgressPage() {
  const { tasks, completedTasksCount, totalTasksCount, overallProgressPercent } = useApp();

  const [performanceData, setPerformanceData] = useState(null);
  const [quizHistory, setQuizHistory] = useState([]);
  const [recommendations, setRecommendations] = useState(null);
  const [activities, setActivities] = useState([]);

  const loadProgress = useCallback(async () => {
    try {
      const [perf, hist, recs, acts] = await Promise.all([
        getPerformance(),
        getQuizHistory(),
        getRecommendations(),
        getActivities(),
      ]);
      setPerformanceData(perf);
      setQuizHistory(hist?.attempts || []);
      setRecommendations(recs);
      setActivities(acts?.activities || []);
    } catch {
      // Keep baseline analytics if backend is unavailable
    }
  }, []);

  useEffect(() => {
    loadProgress();
  }, [loadProgress]);

  const inProgressCount = tasks.filter((t) => t.status === 'in-progress').length;
  const pendingCount = tasks.filter((t) => t.status === 'pending').length;
  const weeklyHoursTotal = WEEKLY_STUDY_HOURS.reduce((sum, item) => sum + item.value, 0).toFixed(1);

  const hasLiveQuizzes = Boolean(performanceData && performanceData.total_quizzes_taken > 0);

  const subjectScores =
    hasLiveQuizzes && performanceData.all_topics.length > 0
      ? performanceData.all_topics.map((item) => ({
          subject: item.topic,
          percentage: Math.round(item.average_score),
          subtitle: `${item.correct_answers}/${item.total_questions_answered} correct • ${item.classification} (${item.trend_status.replace('_', ' ')})`,
        }))
      : Object.entries(SUBJECT_BASE_PROFICIENCY).map(([subject, base]) => {
          const subjectTasks = tasks.filter((t) => t.subject === subject);
          const done = subjectTasks.filter((t) => t.status === 'completed').length;
          const adjusted = Math.min(
            100,
            base + (subjectTasks.length ? Math.round((done / subjectTasks.length) * 12) : 0)
          );
          return {
            subject,
            percentage: adjusted,
            subtitle: `${done}/${subjectTasks.length} completed`,
          };
        });

  const trendChartData =
    quizHistory.length > 0
      ? [...quizHistory]
          .reverse()
          .slice(-8)
          .map((item, idx) => ({
            label: `Quiz ${idx + 1}`,
            score: Math.round(item.percentage),
            date: new Date(item.attempted_at).toLocaleDateString(undefined, {
              month: 'short',
              day: 'numeric',
            }),
            focus: `${item.topic} (${item.difficulty})`,
            tasksDone: item.score,
          }))
      : PERFORMANCE_HISTORY;

  const completedActivities = activities.filter((act) => act.status === 'completed');

  return (
    <div className="progress-page">
      <div className="pm-preview-banner">
        <span>
          {hasLiveQuizzes ? (
            <>
              <strong>Live Adaptive Analytics:</strong> Topic accuracy, quiz history, and
              strength/weakness classifications are computed directly from your SQLite quiz
              attempts.
            </>
          ) : (
            <>
              <strong>Baseline Analytics:</strong> Task counts reflect your live plan selections;
              take a Practice Quiz to replace sample score history with your live quiz performance.
            </>
          )}
        </span>
        <span className="pm-badge pm-badge-primary">
          {hasLiveQuizzes
            ? `${performanceData.total_quizzes_taken} Quiz Attempt(s)`
            : 'Adaptive Ready'}
        </span>
      </div>

      <section className="progress-stats-grid" aria-label="Progress Summary Metrics">
        <StatCard
          label="Overall Learning Progress"
          value={
            hasLiveQuizzes
              ? `${Math.round(recommendations?.overall_progress ?? overallProgressPercent)}%`
              : `${overallProgressPercent}%`
          }
          trend={
            hasLiveQuizzes
              ? `Quiz avg ${performanceData.overall_accuracy}% • Level: ${performanceData.learning_level}`
              : 'Calculated from active learning plan'
          }
          icon={HiOutlineArrowTrendingUp}
          tone="primary"
        />
        <StatCard
          label="Weekly Study Hours"
          value={`${weeklyHoursTotal} hrs`}
          trend={
            hasLiveQuizzes
              ? `${Math.max(1, Math.round(performanceData.total_time_spent_seconds / 60))} mins tracked in quizzes & activities`
              : '+14% compared to last week (Sample)'
          }
          icon={HiOutlineClock}
          tone="primary"
        />
        <StatCard
          label="Tasks Completed"
          value={`${completedTasksCount}/${totalTasksCount}`}
          trend={`${pendingCount} pending, ${inProgressCount} in progress`}
          icon={HiOutlineCheckBadge}
          tone="success"
        />
        <StatCard
          label="Learning Streak"
          value="12 Days"
          trend="Active daily consistency"
          icon={HiOutlineFire}
          tone="warning"
        />
      </section>

      {recommendations && <AdaptiveInsightsCard recommendationsData={recommendations} />}

      <div className="progress-charts-grid">
        <section className="pm-card progress-widget">
          <div className="pm-section-header">
            <div>
              <h2 className="pm-section-title">Weekly Study Hours</h2>
              <p className="pm-section-subtitle">Hours studied per day (Sample baseline)</p>
            </div>
            <span className="pm-badge pm-badge-primary">{weeklyHoursTotal} hrs total</span>
          </div>
          <WeeklyBarChart data={WEEKLY_STUDY_HOURS} />
        </section>

        <section className="pm-card progress-widget">
          <div className="pm-section-header">
            <div>
              <h2 className="pm-section-title">Completed vs Pending Tasks</h2>
              <p className="pm-section-subtitle">Live task distribution across your plan</p>
            </div>
          </div>
          <TaskDonutChart
            completed={completedTasksCount}
            inProgress={inProgressCount}
            pending={pendingCount}
          />
        </section>
      </div>

      <div className="progress-charts-grid">
        <section className="pm-card progress-widget">
          <div className="pm-section-header">
            <div>
              <h2 className="pm-section-title">Topic-Wise Accuracy &amp; Mastery</h2>
              <p className="pm-section-subtitle">
                {hasLiveQuizzes
                  ? 'Strong, weak, improving, and declining breakdown'
                  : 'Proficiency breakdown across core tracks'}
              </p>
            </div>
          </div>
          <div className="subject-performance-list">
            {subjectScores.map((item) => (
              <ProgressCard
                key={item.subject}
                subject={item.subject}
                percentage={item.percentage}
                subtitle={item.subtitle}
              />
            ))}
          </div>
        </section>

        <section className="pm-card progress-widget">
          <div className="pm-section-header">
            <div>
              <h2 className="pm-section-title">Quiz Score &amp; Learning Trends</h2>
              <p className="pm-section-subtitle">
                {quizHistory.length > 0
                  ? 'Chronological backend-evaluated quiz scores'
                  : 'Sample weekly readiness score'}
              </p>
            </div>
            <span className="pm-badge pm-badge-success">
              {quizHistory.length > 0
                ? `${Math.round(quizHistory[0].percentage)}% Latest`
                : '84% Sample'}
            </span>
          </div>
          <PerformanceLineChart data={trendChartData} />
        </section>
      </div>

      <div className="progress-bottom-grid">
        <section className="pm-card progress-widget">
          <div className="pm-section-header">
            <div>
              <h2 className="pm-section-title">14-Day Learning Streak &amp; Activities</h2>
              <p className="pm-section-subtitle">
                {completedActivities.length} adaptive activity completion(s) recorded
              </p>
            </div>
            <span className="pm-badge pm-badge-warning">12-Day Streak</span>
          </div>

          <div className="streak-grid" role="list" aria-label="14-day study streak">
            {STREAK_DAYS.map((entry, idx) => (
              <div
                key={idx}
                role="listitem"
                className={`streak-day ${entry.active ? 'active' : ''}`}
                title={`Day ${idx + 1}: ${entry.active ? 'Completed' : 'Upcoming'}`}
              >
                <span>{entry.day}</span>
              </div>
            ))}
          </div>

          {completedActivities.length > 0 && (
            <div className="completed-activities-mini">
              <h3 className="mini-heading">Completed Adaptive Activities</h3>
              <ul className="mini-activity-list">
                {completedActivities.slice(0, 4).map((act) => (
                  <li key={act.id} className="mini-activity-item">
                    <span>{act.activity_title}</span>
                    <span className="pm-badge pm-badge-success">{act.topic}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>

        <section className="pm-card progress-widget">
          <div className="pm-section-header">
            <div>
              <h2 className="pm-section-title">Quiz Score History</h2>
              <p className="pm-section-subtitle">
                {quizHistory.length > 0
                  ? 'Verified backend quiz evaluations'
                  : 'Sample weekly checkpoints'}
              </p>
            </div>
          </div>

          <div className="history-table-wrap">
            <table className="history-table">
              <thead>
                <tr>
                  <th>{quizHistory.length > 0 ? 'Quiz / Topic' : 'Week'}</th>
                  <th>{quizHistory.length > 0 ? 'Difficulty' : 'Focus Area'}</th>
                  <th>Score</th>
                  <th>Accuracy</th>
                </tr>
              </thead>
              <tbody>
                {quizHistory.length > 0
                  ? quizHistory.map((row) => (
                      <tr key={row.attempt_id}>
                        <td>
                          <strong>{row.topic}</strong>
                        </td>
                        <td>{row.difficulty}</td>
                        <td>
                          {row.score}/{row.total_questions}
                        </td>
                        <td>
                          <span
                            className={`pm-badge ${
                              row.percentage >= 70 ? 'pm-badge-success' : 'pm-badge-warning'
                            }`}
                          >
                            {row.percentage}%
                          </span>
                        </td>
                      </tr>
                    ))
                  : PERFORMANCE_HISTORY.map((row) => (
                      <tr key={row.label}>
                        <td>
                          <strong>{row.label}</strong> ({row.date})
                        </td>
                        <td>{row.focus}</td>
                        <td>{row.tasksDone}</td>
                        <td>
                          <span className="pm-badge pm-badge-primary">{row.score}%</span>
                        </td>
                      </tr>
                    ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>

      <FeedbackForm onSubmitted={loadProgress} />
    </div>
  );
}

export default ProgressPage;
