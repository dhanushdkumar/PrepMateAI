import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  HiOutlineArrowPath,
  HiOutlineBookOpen,
  HiOutlineBriefcase,
  HiOutlineChatBubbleBottomCenterText,
  HiOutlineCheckBadge,
  HiOutlineClock,
  HiOutlineCpuChip,
  HiOutlineExclamationTriangle,
  HiOutlineLightBulb,
  HiOutlinePencilSquare,
  HiOutlineSparkles,
  HiOutlineTrash,
  HiOutlineWrenchScrewdriver,
} from 'react-icons/hi2';
import EmptyState from '../../components/Common/EmptyState';
import Modal from '../../components/Common/Modal';
import StatCard from '../../components/StatCard/StatCard';
import {
  deleteAllMemories,
  deleteMemory,
  getMemories,
  getMemoryCategories,
  getMemorySummary,
  updateMemory,
} from '../../services/memoryService';
import './MemoryPage.css';

const CATEGORY_ICONS = {
  career_goal: HiOutlineBriefcase,
  skills: HiOutlineWrenchScrewdriver,
  strengths: HiOutlineCheckBadge,
  weaknesses: HiOutlineExclamationTriangle,
  preferences: HiOutlineLightBulb,
  study_habits: HiOutlineClock,
  feedback: HiOutlineChatBubbleBottomCenterText,
  learning_history: HiOutlineBookOpen,
};

const FALLBACK_CATEGORIES = [
  { id: 'career_goal', label: 'Career Goals', description: 'Target roles and placement goals.' },
  { id: 'skills', label: 'Skills', description: 'Languages and technical proficiency.' },
  { id: 'strengths', label: 'Strengths', description: 'Topics where you perform well.' },
  { id: 'weaknesses', label: 'Weaknesses', description: 'Topics needing extra practice.' },
  { id: 'preferences', label: 'Learning Preferences', description: 'Preferred study style.' },
  { id: 'study_habits', label: 'Study Habits', description: 'Daily study hours and routines.' },
  { id: 'feedback', label: 'Feedback', description: 'Corrections and pacing preferences.' },
  { id: 'learning_history', label: 'Learning History', description: 'Completed topics and milestones.' },
];

function formatMemoryTitle(memoryKey) {
  return memoryKey
    .split('_')
    .filter(Boolean)
    .map((word) => word[0].toUpperCase() + word.slice(1))
    .join(' ');
}

function formatDate(isoString) {
  if (!isoString) return 'Just now';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return 'Recently';
  return date.toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

function MemoryPage() {
  const { user } = useAuth();
  const [memories, setMemories] = useState([]);
  const [summary, setSummary] = useState(null);
  const [categories, setCategories] = useState(FALLBACK_CATEGORIES);
  const [selectedCategory, setSelectedCategory] = useState('all');

  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState('');
  const [noticeMessage, setNoticeMessage] = useState('');

  const [editingMemory, setEditingMemory] = useState(null);
  const [editValue, setEditValue] = useState('');
  const [editCategory, setEditCategory] = useState('preferences');
  const [editFeedback, setEditFeedback] = useState('');
  const [editError, setEditError] = useState('');
  const [isSavingEdit, setIsSavingEdit] = useState(false);

  const [clearModalOpen, setClearModalOpen] = useState(false);
  const [isClearingAll, setIsClearingAll] = useState(false);
  const [deletingId, setDeletingId] = useState(null);

  const loadMemoryData = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage('');
    try {
      const [memResp, summaryResp, catResp] = await Promise.all([
        getMemories(),
        getMemorySummary(),
        getMemoryCategories(),
      ]);
      setMemories(memResp.memories || []);
      setSummary(summaryResp);
      if (catResp?.categories?.length) {
        setCategories(catResp.categories);
      }
    } catch (err) {
      setErrorMessage(err?.message || 'Unable to load your stored memories.');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadMemoryData();
  }, [loadMemoryData]);

  const categoryLabelMap = useMemo(() => {
    const map = {};
    categories.forEach((cat) => {
      map[cat.id] = cat.label;
    });
    return map;
  }, [categories]);

  const filteredMemories = useMemo(() => {
    if (selectedCategory === 'all') return memories;
    return memories.filter((item) => item.category === selectedCategory);
  }, [memories, selectedCategory]);

  const counts = summary?.category_counts || {};
  const careerDisplay =
    summary?.profile?.target_role || summary?.profile?.career_goal || 'Not captured yet';

  function handleOpenEdit(memory) {
    setEditingMemory(memory);
    setEditValue(memory.memory_value);
    setEditCategory(memory.category);
    setEditFeedback('');
    setEditError('');
  }

  async function handleSaveEdit(event) {
    event.preventDefault();
    const cleaned = editValue.trim();
    if (cleaned.length < 3 || cleaned.length > 500) {
      setEditError('Memory value must be between 3 and 500 characters.');
      return;
    }

    setIsSavingEdit(true);
    setEditError('');
    try {
      await updateMemory(editingMemory.id, {
        memory_value: cleaned,
        category: editCategory,
        feedback_text: editFeedback.trim() || undefined,
      });
      setEditingMemory(null);
      setNoticeMessage('Memory updated successfully.');
      await loadMemoryData();
    } catch (err) {
      setEditError(err?.message || 'Failed to update memory.');
    } finally {
      setIsSavingEdit(false);
    }
  }

  async function handleDeleteSingle(memoryId) {
    setDeletingId(memoryId);
    setErrorMessage('');
    setNoticeMessage('');
    try {
      await deleteMemory(memoryId);
      setNoticeMessage('Memory deleted.');
      await loadMemoryData();
    } catch (err) {
      setErrorMessage(err?.message || 'Unable to delete this memory.');
    } finally {
      setDeletingId(null);
    }
  }

  async function handleConfirmClearAll() {
    setIsClearingAll(true);
    setErrorMessage('');
    setNoticeMessage('');
    try {
      const res = await deleteAllMemories();
      setClearModalOpen(false);
      setSelectedCategory('all');
      setNoticeMessage(
        res?.message ||
          'All stored memories cleared. Your conversation history remains preserved.'
      );
      await loadMemoryData();
    } catch (err) {
      setErrorMessage(err?.message || 'Failed to clear memories.');
    } finally {
      setIsClearingAll(false);
    }
  }

  return (
    <div className="memory-page">
      <div className="pm-preview-banner memory-info-banner">
        <span>
          <strong>Long-Term Personalization:</strong> PrepMate AI remembers your goals,
          weaknesses, and preferences across separate conversations. Deleting memories here does not
          automatically delete conversation history.
        </span>
        <span className="pm-badge pm-badge-neutral" title="Anonymous persistent user ID">
          Signed in as {user?.username}
        </span>
      </div>

      {errorMessage && (
        <div className="memory-error-banner" role="alert">
          <span>{errorMessage}</span>
          <button
            type="button"
            className="pm-btn pm-btn-secondary memory-retry-btn"
            onClick={loadMemoryData}
          >
            Retry
          </button>
        </div>
      )}

      {noticeMessage && (
        <div className="memory-notice-banner" role="status">
          <span>{noticeMessage}</span>
        </div>
      )}

      <section className="memory-overview-grid" aria-label="Memory Overview">
        <StatCard
          label="Total Memories"
          value={isLoading ? '...' : String(summary?.total_memories ?? memories.length)}
          trend="Scoped strictly to your user ID"
          icon={HiOutlineCpuChip}
          tone="primary"
        />
        <StatCard
          label="Career Target"
          value={isLoading ? '...' : careerDisplay}
          trend={
            summary?.profile?.programming_language
              ? `Language: ${summary.profile.programming_language}`
              : 'Share your role in AI Assistant'
          }
          icon={HiOutlineBriefcase}
          tone="primary"
        />
        <StatCard
          label="Preferences & Strengths"
          value={isLoading ? '...' : `${(counts.preferences || 0) + (counts.strengths || 0)}`}
          trend={`${counts.preferences || 0} preferences • ${counts.strengths || 0} strengths`}
          icon={HiOutlineLightBulb}
          tone="success"
        />
        <StatCard
          label="Tracked Weaknesses"
          value={isLoading ? '...' : String(counts.weaknesses || 0)}
          trend="Prioritized in future practice plans"
          icon={HiOutlineExclamationTriangle}
          tone="warning"
        />
      </section>

      <section className="pm-card memory-summary-card">
        <div className="pm-section-header">
          <div>
            <h2 className="pm-section-title">Learning Profile Summary</h2>
            <p className="pm-section-subtitle">
              Synthesized from your stored long-term profile and verified memories
            </p>
          </div>
          <div className="memory-header-actions">
            <button
              type="button"
              className="pm-btn pm-btn-secondary"
              onClick={loadMemoryData}
              disabled={isLoading}
            >
              <HiOutlineArrowPath aria-hidden="true" />
              <span>Refresh</span>
            </button>
            <button
              type="button"
              className="pm-btn memory-clear-btn"
              onClick={() => setClearModalOpen(true)}
              disabled={isLoading || memories.length === 0}
            >
              <HiOutlineTrash aria-hidden="true" />
              <span>Clear All Memories</span>
            </button>
          </div>
        </div>

        <p className="memory-summary-text">
          {isLoading
            ? 'Loading your personalized learning profile summary...'
            : summary?.summary_text ||
              'No learning memories recorded yet. Start chatting with PrepMate AI to build your memory profile.'}
        </p>

        {summary?.profile && (
          <div className="memory-profile-pills">
            {summary.profile.skill_level && (
              <span className="pm-badge pm-badge-primary">
                Skill Level: {summary.profile.skill_level}
              </span>
            )}
            {summary.profile.daily_study_hours && (
              <span className="pm-badge pm-badge-neutral">
                Daily Hours: {summary.profile.daily_study_hours} hrs/day
              </span>
            )}
            {summary.profile.target_date && (
              <span className="pm-badge pm-badge-neutral">
                Target Date: {summary.profile.target_date}
              </span>
            )}
          </div>
        )}
      </section>

      <section className="memory-categories-section" aria-label="Memory Categories">
        <div className="pm-section-header">
          <div>
            <h2 className="pm-section-title">Memory Categories</h2>
            <p className="pm-section-subtitle">Select a category card to filter stored memories</p>
          </div>
          {selectedCategory !== 'all' && (
            <button
              type="button"
              className="pm-btn pm-btn-secondary"
              onClick={() => setSelectedCategory('all')}
            >
              Show All Categories
            </button>
          )}
        </div>

        <div className="memory-categories-grid">
          {categories.map((cat) => {
            const Icon = CATEGORY_ICONS[cat.id] || HiOutlineCpuChip;
            const count = counts[cat.id] || 0;
            const isActive = selectedCategory === cat.id;

            return (
              <button
                key={cat.id}
                type="button"
                className={`memory-category-card pm-card pm-card-interactive ${isActive ? 'active' : ''}`}
                onClick={() => setSelectedCategory(isActive ? 'all' : cat.id)}
              >
                <div className="category-card-top">
                  <span className="category-card-icon" aria-hidden="true">
                    <Icon />
                  </span>
                  <span className="pm-badge pm-badge-primary">{count}</span>
                </div>
                <strong className="category-card-title">{cat.label}</strong>
                <span className="category-card-desc">{cat.description}</span>
              </button>
            );
          })}
        </div>
      </section>

      <section className="memory-list-section" aria-label="Stored Memories">
        <div className="pm-section-header">
          <div>
            <h2 className="pm-section-title">
              {selectedCategory === 'all'
                ? 'All Stored Memories'
                : `${categoryLabelMap[selectedCategory] || selectedCategory} Memories`}
            </h2>
            <p className="pm-section-subtitle">
              Showing {filteredMemories.length} of {memories.length} stored memories
            </p>
          </div>
          <Link to="/assistant" className="pm-btn pm-btn-primary">
            <HiOutlineSparkles aria-hidden="true" />
            <span>Chat with PrepMate AI</span>
          </Link>
        </div>

        {isLoading ? (
          <div className="pm-card memory-loading-card" role="status">
            Loading your long-term memories...
          </div>
        ) : filteredMemories.length === 0 ? (
          <EmptyState
            icon={HiOutlineCpuChip}
            title={
              selectedCategory === 'all'
                ? 'No long-term memories stored yet'
                : `No memories in ${categoryLabelMap[selectedCategory] || selectedCategory}`
            }
            description={
              selectedCategory === 'all'
                ? 'Start a conversation in AI Assistant and share your target role, skill level, strengths, weaknesses, or study preferences.'
                : 'Select another category or clear the category filter to view all memories.'
            }
            actionLabel={selectedCategory === 'all' ? undefined : 'Show All Categories'}
            onAction={selectedCategory === 'all' ? undefined : () => setSelectedCategory('all')}
          />
        ) : (
          <div className="memory-items-grid">
            {filteredMemories.map((memory) => (
              <article key={memory.id} className="memory-detail-card pm-card pm-card-interactive">
                <div className="memory-detail-top">
                  <span className="pm-badge pm-badge-primary">
                    {categoryLabelMap[memory.category] || memory.category}
                  </span>
                  <span className="memory-updated-date">
                    Updated {formatDate(memory.updated_at)}
                  </span>
                </div>

                <h3 className="memory-detail-title">{formatMemoryTitle(memory.memory_key)}</h3>
                <p className="memory-detail-value">{memory.memory_value}</p>

                <div className="memory-detail-footer">
                  <div className="memory-meta-tags">
                    <span className="pm-badge pm-badge-neutral">
                      Confidence: {Math.round(memory.confidence * 100)}%
                    </span>
                    {memory.source === 'user_edited' && (
                      <span className="pm-badge pm-badge-success">User Verified</span>
                    )}
                  </div>

                  <div className="memory-detail-actions">
                    <button
                      type="button"
                      className="pm-btn pm-btn-secondary memory-action-btn"
                      onClick={() => handleOpenEdit(memory)}
                    >
                      <HiOutlinePencilSquare aria-hidden="true" />
                      <span>Edit</span>
                    </button>
                    <button
                      type="button"
                      className="pm-btn memory-delete-btn memory-action-btn"
                      onClick={() => handleDeleteSingle(memory.id)}
                      disabled={deletingId === memory.id}
                    >
                      <HiOutlineTrash aria-hidden="true" />
                      <span>{deletingId === memory.id ? 'Deleting...' : 'Delete'}</span>
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <Modal
        isOpen={Boolean(editingMemory)}
        title="Edit Stored Memory"
        subtitle={editingMemory ? formatMemoryTitle(editingMemory.memory_key) : ''}
        onClose={() => setEditingMemory(null)}
        footer={
          <>
            <button
              type="button"
              className="pm-btn pm-btn-secondary"
              onClick={() => setEditingMemory(null)}
              disabled={isSavingEdit}
            >
              Cancel
            </button>
            <button
              type="submit"
              form="edit-memory-form"
              className="pm-btn pm-btn-primary"
              disabled={isSavingEdit}
            >
              {isSavingEdit ? 'Saving...' : 'Save Changes'}
            </button>
          </>
        }
      >
        <form id="edit-memory-form" className="memory-edit-form" onSubmit={handleSaveEdit}>
          <div className="memory-form-field">
            <label htmlFor="edit-memory-category" className="memory-form-label">
              Category
            </label>
            <select
              id="edit-memory-category"
              className="memory-form-input"
              value={editCategory}
              onChange={(event) => setEditCategory(event.target.value)}
            >
              {categories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.label}
                </option>
              ))}
            </select>
          </div>

          <div className="memory-form-field">
            <label htmlFor="edit-memory-value" className="memory-form-label">
              Stored Value
            </label>
            <textarea
              id="edit-memory-value"
              rows="3"
              className="memory-form-input"
              value={editValue}
              onChange={(event) => {
                setEditValue(event.target.value);
                if (editError) setEditError('');
              }}
            />
            {editError && (
              <span className="memory-form-error" role="alert">
                {editError}
              </span>
            )}
          </div>

          <div className="memory-form-field">
            <label htmlFor="edit-memory-feedback" className="memory-form-label">
              Correction Note (Optional)
            </label>
            <input
              id="edit-memory-feedback"
              type="text"
              className="memory-form-input"
              placeholder="e.g., I improved on arrays, now focus on trees"
              value={editFeedback}
              onChange={(event) => setEditFeedback(event.target.value)}
            />
          </div>
        </form>
      </Modal>

      <Modal
        isOpen={clearModalOpen}
        title="Clear All Stored Memories?"
        subtitle="Please confirm before deleting all long-term memories."
        onClose={() => setClearModalOpen(false)}
        footer={
          <>
            <button
              type="button"
              className="pm-btn pm-btn-secondary"
              onClick={() => setClearModalOpen(false)}
              disabled={isClearingAll}
            >
              Cancel
            </button>
            <button
              type="button"
              className="pm-btn memory-confirm-clear-btn"
              onClick={handleConfirmClearAll}
              disabled={isClearingAll}
            >
              {isClearingAll ? 'Clearing...' : 'Yes, Clear All Memories'}
            </button>
          </>
        }
      >
        <p className="memory-clear-warning">
          This will permanently remove all {memories.length} stored memories for your profile.
          Deleting your memories does <strong>not</strong> automatically delete your saved
          conversation history.
        </p>
      </Modal>
    </div>
  );
}

export default MemoryPage;
