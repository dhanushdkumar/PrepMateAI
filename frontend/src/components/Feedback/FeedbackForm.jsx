import { useState } from 'react';
import { HiOutlineCheckCircle, HiOutlineChatBubbleLeftEllipsis } from 'react-icons/hi2';
import { submitFeedback } from '../../services/learningService';
import './FeedbackForm.css';

const QUICK_PRESETS = [
  {
    label: 'Questions are too difficult',
    category: 'difficulty',
    difficulty_rating: 'too_difficult',
    confidence_rating: 2,
  },
  {
    label: 'Questions are too easy',
    category: 'difficulty',
    difficulty_rating: 'too_easy',
    confidence_rating: 5,
  },
  {
    label: 'I need more practical examples',
    category: 'learning_style',
    difficulty_rating: 'just_right',
    confidence_rating: 3,
  },
  {
    label: 'I understand the topic now',
    category: 'confidence',
    difficulty_rating: 'just_right',
    confidence_rating: 4,
  },
  {
    label: 'I need more time',
    category: 'learning_pace',
    difficulty_rating: 'too_difficult',
    confidence_rating: 2,
  },
  {
    label: 'I prefer shorter study sessions',
    category: 'learning_pace',
    difficulty_rating: 'just_right',
    confidence_rating: 3,
  },
];

function FeedbackForm({ defaultTopic = '', onSubmitted }) {
  const [topic, setTopic] = useState(defaultTopic);
  const [category, setCategory] = useState('difficulty');
  const [difficultyRating, setDifficultyRating] = useState('just_right');
  const [confidenceRating, setConfidenceRating] = useState('3');
  const [feedback, setFeedback] = useState('');
  const [error, setError] = useState('');
  const [resultNote, setResultNote] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  function applyPreset(preset) {
    setFeedback(preset.label);
    setCategory(preset.category);
    setDifficultyRating(preset.difficulty_rating);
    setConfidenceRating(String(preset.confidence_rating));
    setError('');
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const cleaned = feedback.trim();
    if (cleaned.length < 3) {
      setError('Please enter feedback (at least 3 characters) or select a quick option.');
      return;
    }

    setIsSubmitting(true);
    setError('');
    setResultNote('');
    try {
      const response = await submitFeedback({
        topic: topic.trim() || null,
        category,
        feedback: cleaned,
        difficulty_rating: difficultyRating,
        confidence_rating: Number(confidenceRating),
      });
      setFeedback('');
      setResultNote(
        `Feedback saved. Strategy update (${response.recommended_difficulty}): ${response.strategy_note}`
      );
      if (onSubmitted) {
        await onSubmitted(response);
      }
    } catch (err) {
      setError(err?.message || 'Unable to submit feedback right now.');
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="pm-card feedback-card" aria-label="Learning Feedback Form">
      <div className="pm-section-header">
        <div className="feedback-heading-wrap">
          <HiOutlineChatBubbleLeftEllipsis className="feedback-heading-icon" aria-hidden="true" />
          <div>
            <h2 className="pm-section-title">Share Learning Feedback</h2>
            <p className="pm-section-subtitle">
              Your feedback helps the Adaptive Learning Engine tune difficulty and pacing
            </p>
          </div>
        </div>
      </div>

      <div className="feedback-presets" role="group" aria-label="Quick feedback presets">
        {QUICK_PRESETS.map((preset) => (
          <button
            key={preset.label}
            type="button"
            className={`feedback-preset-chip ${feedback === preset.label ? 'active' : ''}`}
            onClick={() => applyPreset(preset)}
          >
            {preset.label}
          </button>
        ))}
      </div>

      <form className="feedback-form-grid" onSubmit={handleSubmit} noValidate>
        <div className="feedback-field">
          <label htmlFor="fb-topic" className="feedback-label">
            Topic (Optional)
          </label>
          <input
            id="fb-topic"
            type="text"
            className="feedback-input"
            placeholder="e.g., String Manipulation"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
          />
        </div>

        <div className="feedback-field">
          <label htmlFor="fb-category" className="feedback-label">
            Feedback Area
          </label>
          <select
            id="fb-category"
            className="feedback-input"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            <option value="difficulty">Difficulty</option>
            <option value="learning_pace">Learning Pace</option>
            <option value="question_quality">Question Quality</option>
            <option value="learning_style">Preferred Learning Style</option>
            <option value="confidence">Confidence</option>
          </select>
        </div>

        <div className="feedback-field">
          <label htmlFor="fb-difficulty" className="feedback-label">
            Perceived Difficulty
          </label>
          <select
            id="fb-difficulty"
            className="feedback-input"
            value={difficultyRating}
            onChange={(e) => setDifficultyRating(e.target.value)}
          >
            <option value="too_difficult">Too Difficult</option>
            <option value="just_right">Just Right</option>
            <option value="too_easy">Too Easy</option>
          </select>
        </div>

        <div className="feedback-field">
          <label htmlFor="fb-confidence" className="feedback-label">
            Confidence (1-5)
          </label>
          <select
            id="fb-confidence"
            className="feedback-input"
            value={confidenceRating}
            onChange={(e) => setConfidenceRating(e.target.value)}
          >
            <option value="1">1 - Very Low</option>
            <option value="2">2 - Low</option>
            <option value="3">3 - Moderate</option>
            <option value="4">4 - Good</option>
            <option value="5">5 - Very Confident</option>
          </select>
        </div>

        <div className="feedback-field feedback-field-full">
          <label htmlFor="fb-text" className="feedback-label">
            Feedback Details
          </label>
          <textarea
            id="fb-text"
            rows="2"
            className="feedback-input"
            placeholder="Tell PrepMate AI how the questions, pace, or explanations felt..."
            value={feedback}
            onChange={(e) => {
              setFeedback(e.target.value);
              if (error) setError('');
            }}
          />
          {error && (
            <span className="feedback-error" role="alert">
              {error}
            </span>
          )}
        </div>

        <div className="feedback-actions">
          <button type="submit" className="pm-btn pm-btn-primary" disabled={isSubmitting}>
            <HiOutlineCheckCircle aria-hidden="true" />
            <span>{isSubmitting ? 'Submitting...' : 'Submit Feedback'}</span>
          </button>
        </div>
      </form>

      {resultNote && (
        <div className="feedback-success-note" role="status">
          {resultNote}
        </div>
      )}
    </section>
  );
}

export default FeedbackForm;
