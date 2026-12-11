import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  HiOutlineAcademicCap,
  HiOutlineArrowRight,
  HiOutlineChartPie,
  HiOutlineCheckBadge,
  HiOutlineCheckCircle,
  HiOutlineClock,
  HiOutlineFire,
  HiOutlineSparkles,
} from 'react-icons/hi2';
import AdaptiveInsightsCard from '../../components/AdaptiveInsights/AdaptiveInsightsCard';
import { WeeklyBarChart } from '../../components/Chart/Chart';
import ProgressCard from '../../components/ProgressCard/ProgressCard';
import StatCard from '../../components/StatCard/StatCard';
import TaskCard from '../../components/TaskCard/TaskCard';
import { useApp } from '../../context/AppContext';
import { SUBJECT_BASE_PROFICIENCY, WEEKLY_STUDY_HOURS } from '../../data/mockData';
import {
  completeActivity,
  getActivities,
  getPerformance,
  getQuizHistory,
  getRecommendations,
} from '../../services/learningService';
import './DashboardPage.css';

function DashboardPage() {
  const navigate = useNavigate();
  const {
    tasks,
    toggleTaskCompletion,
    startTask,
    completedTasksCount,
    totalTasksCount,
    overallProgressPercent,
  } = useApp();

  const [adaptiveRecs, setAdaptiveRecs] = useState(null);
  const [performanceData, setPerformanceData] = useState(null);
  const [activities, setActivities] = useState([]);
  const [recentQuizzes, setRecentQuizzes] = useState([]);

  const loadAdaptiveDashboard = useCallback(async () => {
    try {
      const [recs, perf, acts, hist] = await Promise.all([
        getRecommendations(),
        getPerformance(),
        getActivities(),
        getQuizHistory(),
      ]);
      setAdaptiveRecs(recs);
      setPerformanceData(perf);
      setActivities(acts?.activities || []);
      setRecentQuizzes(hist?.attempts || []);
    } catch {
      // Preserve baseline local dashboard gracefully if backend is offline
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function init() {
      try {
        const [recs, perf, acts, hist] = await Promise.all([
          getRecommendations(),
          getPerformance(),
          getActivities(),
          getQuizHistory(),
        ]);
        if (!active) return;
        setAdaptiveRecs(recs);
        setPerformanceData(perf);
        setActivities(acts?.activities || []);
        setRecentQuizzes(hist?.attempts || []);
      } catch {
        // Preserve baseline local dashboard gracefully if backend is offline
      }
    }
    init();
    return () => {
      active = false;
    };
  }, []);

  const todaysTasks = tasks.filter((task) => task.isToday);
  const totalWeeklyHours = WEEKLY_STUDY_HOURS.reduce((sum, item) => sum + item.value, 0).toFixed(1);
  const recommendedPendingActivities = activities.filter((act) => act.status === 'pending').slice(0, 4);

  const subjectOverview =
    performanceData?.all_topics?.length > 0
      ? performanceData.all_topics.slice(0, 5).map((item) => ({
          subject: item.topic,
          percentage: Math.round(item.mastery_score),
          subtitle: `${item.average_score}% avg (${item.classification})`,
        }))
      : Object.entries(SUBJECT_BASE_PROFICIENCY).map(([subject, baseScore]) => {
          const subjectTasks = tasks.filter((task) => task.subject === subject);
          const doneCount = subjectTasks.filter((task) => task.status === 'completed').length;
          const bonus = subjectTasks.length > 0 ? Math.round((doneCount / subjectTasks.length) * 12) : 0;
          return {
            subject,
            percentage: Math.min(100, baseScore + bonus),
            subtitle: `${doneCount}/${subjectTasks.length} tasks done`,
          };
        });

  function handleStartTask(task) {
    startTask(task.id);
    navigate('/learning-plans', { state: { selectedTaskId: task.id } });
  }

  async function handleCompleteAdaptiveActivity(activityId) {
    try {
      await completeActivity(activityId, 20);
      await loadAdaptiveDashboard();
    } catch {
      // Ignore transient errors cleanly
    }
  }

  const displayedProgress =
    performanceData && performanceData.total_quizzes_taken > 0
      ? Math.round(adaptiveRecs?.overall_progress ?? overallProgressPercent)
      : overallProgressPercent;

  return (
    <div className="dashboard-page">
      <section className="welcome-banner pm-card">
        <div className="welcome-copy">
          <div className="welcome-badges-row">
            <span className="pm-badge pm-badge-primary">Daily Workspace</span>
            {adaptiveRecs && (
              <span className="pm-badge pm-badge-success">
                Adaptive Level: {adaptiveRecs.learning_level}
              </span>
            )}
          </div>
          <h2 className="welcome-title">Good Morning, Student!</h2>
          <p className="welcome-subtitle">Ready to achieve your placement goals today?</p>
        </div>

        <div className="welcome-actions">
          <Link to="/quiz" className="pm-btn pm-btn-secondary">
            <HiOutlineAcademicCap aria-hidden="true" />
            <span>Take Practice Quiz</span>
          </Link>
          <Link to="/assistant" className="pm-btn pm-btn-primary">
            <HiOutlineSparkles aria-hidden="true" />
            <span>Ask PrepMate AI</span>
          </Link>
        </div>
      </section>

      <section className="stats-grid" aria-label="Key Study Metrics">
        <StatCard
          label="Overall Progress"
          value={`${displayedProgress}%`}
          trend={
            performanceData?.total_quizzes_taken > 0
              ? `${performanceData.overall_accuracy}% quiz avg • ${completedTasksCount}/${totalTasksCount} tasks`
              : `${completedTasksCount} of ${totalTasksCount} plan tasks completed`
          }
          icon={HiOutlineChartPie}
          tone="primary"
        />
        <StatCard
          label="Study Hours"
          value={`${totalWeeklyHours} hrs`}
          trend="Logged this week (Sample baseline)"
          icon={HiOutlineClock}
          tone="primary"
        />
        <StatCard
          label="Tasks Completed"
          value={`${completedTasksCount}/${totalTasksCount}`}
          trend={
            recentQuizzes.length > 0
              ? `${recentQuizzes.length} evaluated quiz attempt(s)`
              : 'Updates live as you check off tasks'
          }
          icon={HiOutlineCheckBadge}
          tone="success"
        />
        <StatCard
          label="Current Learning Streak"
          value="12 Days"
          trend="Personal best: 16 days"
          icon={HiOutlineFire}
          tone="warning"
        />
      </section>

      {adaptiveRecs && (
        <section className="adaptive-topics-strip">
          <div className="pm-card topic-strip-card">
            <h3 className="topic-strip-title">Strong Topics</h3>
            {adaptiveRecs.strong_topics.length > 0 ? (
              <div className="topic-strip-pills">
                {adaptiveRecs.strong_topics.map((t) => (
                  <span key={t.topic} className="pm-badge pm-badge-success">
                    {t.topic} ({t.accuracy}%)
                  </span>
                ))}
              </div>
            ) : (
              <p className="topic-strip-empty">
                Complete quizzes with &ge;85% accuracy to build verified strong topics.
              </p>
            )}
          </div>

          <div className="pm-card topic-strip-card">
            <h3 className="topic-strip-title">Weak Topics Needing Focus</h3>
            {adaptiveRecs.weak_topics.length > 0 ? (
              <div className="topic-strip-pills">
                {adaptiveRecs.weak_topics.map((t) => (
                  <span key={t.topic} className="pm-badge pm-badge-warning">
                    {t.topic} ({t.accuracy}%)
                  </span>
                ))}
              </div>
            ) : (
              <p className="topic-strip-empty">
                No weak topics flagged yet. Take an adaptive quiz to diagnose skill gaps.
              </p>
            )}
          </div>

          <div className="pm-card topic-strip-card">
            <h3 className="topic-strip-title">Recent Quiz Performance</h3>
            {recentQuizzes.length > 0 ? (
              <div className="topic-strip-pills">
                {recentQuizzes.slice(0, 3).map((q) => (
                  <span key={q.attempt_id} className="pm-badge pm-badge-primary">
                    {q.topic}: {q.score}/{q.total_questions} ({q.percentage}%)
                  </span>
                ))}
              </div>
            ) : (
              <p className="topic-strip-empty">
                No quizzes attempted yet. Start a Practice Quiz to track scores.
              </p>
            )}
          </div>
        </section>
      )}

      {adaptiveRecs && <AdaptiveInsightsCard recommendationsData={adaptiveRecs} />}

      <div className="dashboard-main-grid">
        <section className="dashboard-column">
          {recommendedPendingActivities.length > 0 && (
            <div className="pm-card dashboard-widget">
              <div className="pm-section-header">
                <div>
                  <h2 className="pm-section-title">Today&apos;s Recommended Activities</h2>
                  <p className="pm-section-subtitle">
                    Generated by the Adaptive Learning Engine based on your quiz results
                  </p>
                </div>
              </div>
              <div className="recommended-activities-list">
                {recommendedPendingActivities.map((act) => (
                  <div key={act.id} className="recommended-activity-row">
                    <div>
                      <strong className="recommended-activity-title">{act.activity_title}</strong>
                      <p className="recommended-activity-reason">
                        {act.topic} &bull; {act.difficulty} &bull; {act.adaptive_reason}
                      </p>
                    </div>
                    <button
                      type="button"
                      className="pm-btn pm-btn-secondary recommended-done-btn"
                      onClick={() => handleCompleteAdaptiveActivity(act.id)}
                    >
                      <HiOutlineCheckCircle aria-hidden="true" />
                      <span>Complete</span>
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="pm-section-header">
            <div>
              <h2 className="pm-section-title">Today&apos;s Learning Plan</h2>
              <p className="pm-section-subtitle">Focus tasks scheduled for today&apos;s session</p>
            </div>
            <Link to="/learning-plans" className="section-link">
              All Tasks <HiOutlineArrowRight aria-hidden="true" />
            </Link>
          </div>

          <div className="today-tasks-list">
            {todaysTasks.map((task) => (
              <TaskCard
                key={task.id}
                task={task}
                onToggleComplete={toggleTaskCompletion}
                onStart={handleStartTask}
              />
            ))}
          </div>

          <div className="pm-card companion-card">
            <div className="companion-content">
              <div className="companion-icon" aria-hidden="true">
                <HiOutlineSparkles />
              </div>
              <div>
                <h2 className="companion-title">Your AI Study Companion</h2>
                <p className="companion-description">
                  Your personalised placement preparation journey starts here.
                </p>
              </div>
            </div>
            <Link to="/assistant" className="pm-btn companion-btn">
              <span>Start Learning</span>
              <HiOutlineArrowRight aria-hidden="true" />
            </Link>
          </div>
        </section>

        <section className="dashboard-column">
          <div className="pm-card dashboard-widget">
            <div className="pm-section-header">
              <div>
                <h2 className="pm-section-title">Weekly Progress</h2>
                <p className="pm-section-subtitle">Daily study hours (Sample activity)</p>
              </div>
              <span className="pm-badge pm-badge-primary">Target: 3 hrs/day</span>
            </div>
            <WeeklyBarChart data={WEEKLY_STUDY_HOURS} />
          </div>

          <div className="pm-card dashboard-widget">
            <div className="pm-section-header">
              <div>
                <h2 className="pm-section-title">Learning Overview</h2>
                <p className="pm-section-subtitle">
                  {performanceData?.all_topics?.length > 0
                    ? 'Live topic mastery from backend quiz evaluations'
                    : 'Core placement skill readiness'}
                </p>
              </div>
              <Link to="/progress" className="section-link">
                Analytics <HiOutlineArrowRight aria-hidden="true" />
              </Link>
            </div>

            <div className="learning-overview-list">
              {subjectOverview.map((item) => (
                <ProgressCard
                  key={item.subject}
                  subject={item.subject}
                  percentage={item.percentage}
                  subtitle={item.subtitle}
                />
              ))}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}

export default DashboardPage;
