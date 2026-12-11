import { useEffect, useMemo, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  HiOutlineArrowPath,
  HiOutlineCalendarDays,
  HiOutlineCheckCircle,
  HiOutlineClipboardDocumentList,
  HiOutlineFlag,
  HiOutlineFunnel,
  HiOutlineSparkles,
} from 'react-icons/hi2';
import EmptyState from '../../components/Common/EmptyState';
import Modal from '../../components/Common/Modal';
import ProgressCard from '../../components/ProgressCard/ProgressCard';
import TaskCard from '../../components/TaskCard/TaskCard';
import { useApp } from '../../context/AppContext';
import { ROADMAP_PHASES, SUBJECT_CATEGORIES } from '../../data/mockData';
import { adaptLearningPlan, getRecommendations } from '../../services/learningService';
import './LearningPlansPage.css';

const STATUS_FILTERS = [
  { id: 'all', label: 'All Statuses' },
  { id: 'pending', label: 'Pending' },
  { id: 'in-progress', label: 'In Progress' },
  { id: 'completed', label: 'Completed' },
];

function LearningPlansPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const {
    profile,
    tasks,
    toggleTaskCompletion,
    startTask,
    updateTaskStatus,
    importRoadmapTasks,
    completedTasksCount,
    totalTasksCount,
    overallProgressPercent,
  } = useApp();

  const [subjectFilter, setSubjectFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState('all');
  const [selectedTaskId, setSelectedTaskId] = useState(null);

  const [recommendations, setRecommendations] = useState(null);
  const [adaptationBanner, setAdaptationBanner] = useState(null);
  const [isAdapting, setIsAdapting] = useState(false);
  const [adaptError, setAdaptError] = useState('');

  useEffect(() => {
    if (location.state?.selectedTaskId) {
      setSelectedTaskId(location.state.selectedTaskId);
    }
  }, [location.state]);

  useEffect(() => {
    let active = true;
    getRecommendations()
      .then((data) => {
        if (active) setRecommendations(data);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const selectedTask = useMemo(
    () => tasks.find((task) => task.id === selectedTaskId) || null,
    [tasks, selectedTaskId]
  );

  const availableSubjects = useMemo(() => {
    const dynamicSubjects = Array.from(new Set(tasks.map((t) => t.subject).filter(Boolean)));
    const combined = Array.from(new Set([...SUBJECT_CATEGORIES, ...dynamicSubjects]));
    return combined;
  }, [tasks]);

  const filteredTasks = useMemo(() => {
    return tasks.filter((task) => {
      const matchesSubject = subjectFilter === 'All' || task.subject === subjectFilter;
      const matchesStatus = statusFilter === 'all' || task.status === statusFilter;
      return matchesSubject && matchesStatus;
    });
  }, [tasks, subjectFilter, statusFilter]);

  const phaseSummaries = useMemo(() => {
    return ROADMAP_PHASES.map((phase) => {
      const phaseTasks = tasks.filter((task) => task.phaseId === phase.id);
      const completed = phaseTasks.filter((task) => task.status === 'completed').length;
      const percent = phaseTasks.length > 0 ? Math.round((completed / phaseTasks.length) * 100) : 0;
      return {
        ...phase,
        total: phaseTasks.length,
        completed,
        percent,
      };
    });
  }, [tasks]);

  function handleResetFilters() {
    setSubjectFilter('All');
    setStatusFilter('all');
  }

  function handleStartTask(task) {
    startTask(task.id);
    setSelectedTaskId(task.id);
  }

  async function handleAdaptPlan() {
    setIsAdapting(true);
    setAdaptError('');
    try {
      const completedTitles = tasks
        .filter((t) => t.status === 'completed')
        .map((t) => t.title);

      const response = await adaptLearningPlan({
        goal: profile.careerGoal || undefined,
        daily_study_hours: Number(profile.dailyStudyHours) || undefined,
        preserved_completed_tasks: completedTitles,
      });

      const added = importRoadmapTasks(response.roadmap);
      setAdaptationBanner({
        changeSummary: response.change_summary,
        reasons: response.adaptation_reasons || [],
        addedCount: added,
        aiMessage: response.message,
      });
    } catch (err) {
      setAdaptError(err?.message || 'Unable to generate an adaptive roadmap update right now.');
    } finally {
      setIsAdapting(false);
    }
  }

  return (
    <div className="plans-page">
      <div className="pm-preview-banner">
        <span>
          <strong>Adaptive Learning Roadmap:</strong> Completed tasks are always preserved. Use{' '}
          <em>Adapt Plan from My Progress</em> to update your tasks from quiz performance and
          feedback.
        </span>
        <div className="plans-banner-actions">
          <span className="pm-badge pm-badge-primary">
            {completedTasksCount}/{totalTasksCount} Completed ({overallProgressPercent}%)
          </span>
          <button
            type="button"
            className="pm-btn pm-btn-primary plans-adapt-btn"
            onClick={handleAdaptPlan}
            disabled={isAdapting}
          >
            <HiOutlineArrowPath aria-hidden="true" />
            <span>{isAdapting ? 'Adapting Roadmap...' : 'Adapt Plan from My Progress'}</span>
          </button>
        </div>
      </div>

      {adaptError && (
        <div className="plans-error-banner" role="alert">
          {adaptError}
        </div>
      )}

      {adaptationBanner && (
        <section className="pm-card plans-adaptation-card" aria-label="Adaptive Roadmap Changes">
          <div className="pm-section-header">
            <div>
              <h2 className="pm-section-title">Adaptive Plan Update Applied</h2>
              <p className="pm-section-subtitle">{adaptationBanner.changeSummary}</p>
            </div>
            <span className="pm-badge pm-badge-success">
              +{adaptationBanner.addedCount} Adapted Tasks Added
            </span>
          </div>
          <p className="plans-adaptation-message">{adaptationBanner.aiMessage}</p>
          {adaptationBanner.reasons.length > 0 && (
            <ul className="plans-reasons-list">
              {adaptationBanner.reasons.map((reason, idx) => (
                <li key={idx}>{reason}</li>
              ))}
            </ul>
          )}
        </section>
      )}

      {recommendations && recommendations.recommendations.length > 0 && (
        <section className="pm-card plans-adaptive-reasons-card">
          <div className="pm-section-header">
            <div>
              <h2 className="pm-section-title">Current Adaptive Focus &amp; Reasons</h2>
              <p className="pm-section-subtitle">
                Recommended Level: {recommendations.learning_level} &bull;{' '}
                {recommendations.difficulty_adjustment.reason}
              </p>
            </div>
          </div>
          <div className="plans-focus-chips">
            {recommendations.recommendations.slice(0, 5).map((rec) => (
              <div key={rec.topic} className="plans-focus-chip">
                <strong>{rec.topic}</strong>
                <span className="pm-badge pm-badge-primary">{rec.recommended_difficulty}</span>
                <span className="plans-focus-reason">{rec.reason}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="pm-card roadmap-section">
        <div className="pm-section-header">
          <div>
            <h2 className="pm-section-title">Placement Preparation Roadmap</h2>
            <p className="pm-section-subtitle">
              Structured timeline across core programming, DSA, SQL, and interview prep
            </p>
          </div>
          <span className="pm-badge pm-badge-success">
            <HiOutlineFlag aria-hidden="true" />
            <span>Weekly Goal: 4 Tasks</span>
          </span>
        </div>

        <div className="roadmap-timeline">
          {phaseSummaries.map((phase) => (
            <article key={phase.id} className="timeline-phase-card">
              <div className="timeline-phase-top">
                <span className="pm-badge pm-badge-primary">{phase.phase}</span>
                <span className="timeline-timeframe">
                  <HiOutlineCalendarDays aria-hidden="true" />
                  {phase.timeframe}
                </span>
              </div>
              <h3 className="timeline-phase-title">{phase.title}</h3>
              <p className="timeline-phase-goal">{phase.goal}</p>
              <ProgressCard
                subject={`${phase.completed}/${phase.total} tasks`}
                percentage={phase.percent}
              />
            </article>
          ))}
        </div>
      </section>

      <section className="pm-card plans-filter-card" aria-label="Filter learning tasks">
        <div className="filter-group">
          <div className="filter-label">
            <HiOutlineFunnel aria-hidden="true" />
            <span>Subject Category</span>
          </div>
          <div className="filter-pills">
            {availableSubjects.map((subject) => (
              <button
                key={subject}
                type="button"
                className={`filter-pill ${subjectFilter === subject ? 'active' : ''}`}
                onClick={() => setSubjectFilter(subject)}
              >
                {subject}
              </button>
            ))}
          </div>
        </div>

        <div className="filter-group">
          <label htmlFor="status-filter-select" className="filter-label">
            Task Status
          </label>
          <select
            id="status-filter-select"
            className="filter-select"
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
          >
            {STATUS_FILTERS.map((status) => (
              <option key={status.id} value={status.id}>
                {status.label}
              </option>
            ))}
          </select>
        </div>
      </section>

      <section className="plans-tasks-section">
        <div className="pm-section-header">
          <div>
            <h2 className="pm-section-title">Daily &amp; Weekly Tasks</h2>
            <p className="pm-section-subtitle">
              Showing {filteredTasks.length} of {tasks.length} tasks
            </p>
          </div>
        </div>

        {filteredTasks.length > 0 ? (
          <div className="plans-task-list">
            {filteredTasks.map((task) => (
              <TaskCard
                key={task.id}
                task={task}
                showPriority
                onToggleComplete={toggleTaskCompletion}
                onStart={handleStartTask}
                onViewDetails={(item) => setSelectedTaskId(item.id)}
              />
            ))}
          </div>
        ) : (
          <EmptyState
            icon={HiOutlineClipboardDocumentList}
            title="No tasks match these filters"
            description="Try selecting a different subject category or resetting your status filter."
            actionLabel="Clear Filters"
            onAction={handleResetFilters}
          />
        )}
      </section>

      <Modal
        isOpen={Boolean(selectedTask)}
        title={selectedTask?.title || ''}
        subtitle={
          selectedTask
            ? `${selectedTask.subject} • ${selectedTask.durationMinutes} mins • ${selectedTask.difficulty}`
            : ''
        }
        onClose={() => setSelectedTaskId(null)}
        footer={
          selectedTask && (
            <>
              <button
                type="button"
                className="pm-btn pm-btn-secondary"
                onClick={() => navigate('/assistant')}
              >
                <HiOutlineSparkles aria-hidden="true" />
                <span>Discuss in AI Assistant</span>
              </button>
              <button
                type="button"
                className="pm-btn pm-btn-primary"
                onClick={() => toggleTaskCompletion(selectedTask.id)}
              >
                <HiOutlineCheckCircle aria-hidden="true" />
                <span>
                  {selectedTask.status === 'completed' ? 'Mark as Pending' : 'Mark as Completed'}
                </span>
              </button>
            </>
          )
        }
      >
        {selectedTask && (
          <div className="task-modal-content">
            <div className="task-modal-badges">
              <span className="pm-badge pm-badge-primary">Priority: {selectedTask.priority}</span>
              <span className="pm-badge pm-badge-neutral">Status: {selectedTask.status}</span>
            </div>

            <p className="task-modal-description">{selectedTask.description}</p>

            <div>
              <h3 className="task-modal-heading">Included Subtopics</h3>
              <ul className="task-subtopics-list">
                {selectedTask.subtopics.map((topic) => (
                  <li key={topic} className="task-subtopic-item">
                    {topic}
                  </li>
                ))}
              </ul>
            </div>

            <div className="task-modal-status-row">
              <label htmlFor="modal-task-status" className="task-modal-heading">
                Update Status
              </label>
              <select
                id="modal-task-status"
                className="filter-select"
                value={selectedTask.status}
                onChange={(event) => updateTaskStatus(selectedTask.id, event.target.value)}
              >
                <option value="pending">Pending</option>
                <option value="in-progress">In Progress</option>
                <option value="completed">Completed</option>
              </select>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

export default LearningPlansPage;
