import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  HiOutlineAcademicCap,
  HiOutlineArrowLeft,
  HiOutlineArrowRight,
  HiOutlineCheckCircle,
  HiOutlineClipboardDocumentCheck,
  HiOutlineSparkles,
  HiOutlineXCircle,
} from 'react-icons/hi2';
import Modal from '../../components/Common/Modal';
import FeedbackForm from '../../components/Feedback/FeedbackForm';
import { generateQuiz, submitQuiz } from '../../services/learningService';
import './QuizPage.css';

const TOPIC_PRESETS = [
  'Java Basics',
  'String Manipulation',
  'Arrays & Two Pointers',
  'Object-Oriented Programming',
  'SQL Joins & Queries',
  'Quantitative Aptitude',
];

function QuizPage() {
  const [topic, setTopic] = useState('String Manipulation');
  const [difficulty, setDifficulty] = useState('auto');
  const [questionType, setQuestionType] = useState('mixed');
  const [numQuestions, setNumQuestions] = useState('4');

  const [activeQuiz, setActiveQuiz] = useState(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [quizResult, setQuizResult] = useState(null);
  const [startedAt, setStartedAt] = useState(null);

  const [isGenerating, setIsGenerating] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  async function handleGenerateQuiz(event) {
    event.preventDefault();
    const cleanedTopic = topic.trim();
    if (cleanedTopic.length < 2) {
      setErrorMessage('Please enter or select a valid topic (at least 2 characters).');
      return;
    }

    setIsGenerating(true);
    setErrorMessage('');
    setQuizResult(null);
    try {
      const quiz = await generateQuiz({
        topic: cleanedTopic,
        difficulty,
        question_type: questionType,
        num_questions: Number(numQuestions),
      });
      setActiveQuiz(quiz);
      setCurrentIndex(0);
      setSelectedAnswers({});
      setStartedAt(Date.now());
    } catch (err) {
      setErrorMessage(err?.message || 'Unable to generate quiz right now.');
    } finally {
      setIsGenerating(false);
    }
  }

  function handleSelectOption(questionId, optionText) {
    setSelectedAnswers((prev) => ({ ...prev, [questionId]: optionText }));
  }

  async function handleConfirmSubmit() {
    if (!activeQuiz) return;
    setIsSubmitting(true);
    setErrorMessage('');
    try {
      const elapsedSeconds = startedAt ? Math.max(1, Math.round((Date.now() - startedAt) / 1000)) : 60;
      const answersPayload = activeQuiz.questions.map((q) => ({
        question_id: q.id,
        selected_answer: selectedAnswers[q.id] || '',
        time_taken: Math.max(1, Math.round(elapsedSeconds / activeQuiz.questions.length)),
      }));

      const result = await submitQuiz(activeQuiz.quiz_id, {
        answers: answersPayload,
        time_taken: elapsedSeconds,
      });
      setConfirmOpen(false);
      setQuizResult(result);
    } catch (err) {
      setConfirmOpen(false);
      setErrorMessage(err?.message || 'Unable to evaluate quiz submission.');
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleResetToSetup(nextTopic = null) {
    if (nextTopic) setTopic(nextTopic);
    setActiveQuiz(null);
    setQuizResult(null);
    setSelectedAnswers({});
    setCurrentIndex(0);
    setErrorMessage('');
  }

  const questions = activeQuiz?.questions || [];
  const currentQuestion = questions[currentIndex] || null;
  const answeredCount = questions.filter((q) => Boolean(selectedAnswers[q.id])).length;
  const allAnswered = questions.length > 0 && answeredCount === questions.length;

  return (
    <div className="quiz-page">
      {errorMessage && (
        <div className="quiz-error-banner" role="alert">
          <span>{errorMessage}</span>
        </div>
      )}

      {!activeQuiz && !quizResult && (
        <section className="pm-card quiz-setup-card">
          <div className="quiz-setup-header">
            <div className="quiz-setup-icon" aria-hidden="true">
              <HiOutlineAcademicCap />
            </div>
            <div>
              <h2 className="pm-section-title">Adaptive Practice Quiz</h2>
              <p className="pm-section-subtitle">
                Questions are tailored to your placement goals, previous topic accuracy, and
                learning feedback. Answers are evaluated securely on the backend.
              </p>
            </div>
          </div>

          <div className="quiz-topic-presets">
            <span className="quiz-field-label">Quick Topics</span>
            <div className="quiz-presets-row">
              {TOPIC_PRESETS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  className={`quiz-preset-pill ${topic === preset ? 'active' : ''}`}
                  onClick={() => setTopic(preset)}
                >
                  {preset}
                </button>
              ))}
            </div>
          </div>

          <form className="quiz-setup-form" onSubmit={handleGenerateQuiz}>
            <div className="quiz-form-field">
              <label htmlFor="quiz-topic-input" className="quiz-field-label">
                Topic
              </label>
              <input
                id="quiz-topic-input"
                type="text"
                className="quiz-input"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="e.g., String Manipulation"
              />
            </div>

            <div className="quiz-form-field">
              <label htmlFor="quiz-difficulty-select" className="quiz-field-label">
                Difficulty
              </label>
              <select
                id="quiz-difficulty-select"
                className="quiz-input"
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
              >
                <option value="auto">Adaptive (Auto-Recommended)</option>
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>

            <div className="quiz-form-field">
              <label htmlFor="quiz-type-select" className="quiz-field-label">
                Question Type
              </label>
              <select
                id="quiz-type-select"
                className="quiz-input"
                value={questionType}
                onChange={(e) => setQuestionType(e.target.value)}
              >
                <option value="mixed">Mixed Placement Questions</option>
                <option value="mcq">Multiple Choice (MCQ)</option>
                <option value="programming_concept">Programming Concepts</option>
                <option value="output_prediction">Output Prediction</option>
                <option value="debugging">Debugging Questions</option>
                <option value="aptitude">Placement Aptitude</option>
              </select>
            </div>

            <div className="quiz-form-field">
              <label htmlFor="quiz-count-select" className="quiz-field-label">
                Question Count
              </label>
              <select
                id="quiz-count-select"
                className="quiz-input"
                value={numQuestions}
                onChange={(e) => setNumQuestions(e.target.value)}
              >
                <option value="3">3 Questions (Quick Check)</option>
                <option value="4">4 Questions</option>
                <option value="5">5 Questions (Standard)</option>
                <option value="7">7 Questions (Deep Drill)</option>
              </select>
            </div>

            <div className="quiz-setup-actions">
              <button type="submit" className="pm-btn pm-btn-primary" disabled={isGenerating}>
                <HiOutlineSparkles aria-hidden="true" />
                <span>{isGenerating ? 'Generating Adaptive Quiz...' : 'Generate Quiz'}</span>
              </button>
            </div>
          </form>
        </section>
      )}

      {activeQuiz && !quizResult && currentQuestion && (
        <section className="pm-card quiz-runner-card" aria-label="Active Quiz">
          <div className="quiz-runner-header">
            <div>
              <h2 className="pm-section-title">{activeQuiz.title}</h2>
              <p className="pm-section-subtitle">
                Topic: {activeQuiz.topic} &bull; Difficulty: {activeQuiz.difficulty}
              </p>
              {activeQuiz.recommended_difficulty_reason && (
                <p className="quiz-adaptive-reason">{activeQuiz.recommended_difficulty_reason}</p>
              )}
            </div>
            <span className="pm-badge pm-badge-primary">
              {answeredCount}/{questions.length} Answered
            </span>
          </div>

          <div className="quiz-nav-pills" role="navigation" aria-label="Question navigation">
            {questions.map((q, idx) => (
              <button
                key={q.id}
                type="button"
                className={`quiz-nav-pill ${idx === currentIndex ? 'current' : ''} ${
                  selectedAnswers[q.id] ? 'answered' : ''
                }`}
                onClick={() => setCurrentIndex(idx)}
              >
                Q{idx + 1}
              </button>
            ))}
          </div>

          <article className="quiz-question-box">
            <div className="quiz-question-meta">
              <span className="pm-badge pm-badge-neutral">
                Question {currentIndex + 1} of {questions.length}
              </span>
              <span className="pm-badge pm-badge-primary">
                {currentQuestion.question_type.replace('_', ' ')}
              </span>
            </div>

            <h3 className="quiz-question-text">{currentQuestion.question_text}</h3>

            <div className="quiz-options-list" role="radiogroup" aria-label="Answer options">
              {currentQuestion.options.map((optionText, idx) => {
                const isSelected = selectedAnswers[currentQuestion.id] === optionText;
                return (
                  <button
                    key={optionText}
                    type="button"
                    role="radio"
                    aria-checked={isSelected}
                    className={`quiz-option-btn ${isSelected ? 'selected' : ''}`}
                    onClick={() => handleSelectOption(currentQuestion.id, optionText)}
                  >
                    <span className="quiz-option-letter">{String.fromCharCode(65 + idx)}</span>
                    <span className="quiz-option-text">{optionText}</span>
                  </button>
                );
              })}
            </div>
          </article>

          <div className="quiz-runner-footer">
            <div className="quiz-step-buttons">
              <button
                type="button"
                className="pm-btn pm-btn-secondary"
                onClick={() => setCurrentIndex((prev) => Math.max(0, prev - 1))}
                disabled={currentIndex === 0}
              >
                <HiOutlineArrowLeft aria-hidden="true" />
                <span>Previous</span>
              </button>

              {currentIndex < questions.length - 1 ? (
                <button
                  type="button"
                  className="pm-btn pm-btn-secondary"
                  onClick={() => setCurrentIndex((prev) => Math.min(questions.length - 1, prev + 1))}
                >
                  <span>Next</span>
                  <HiOutlineArrowRight aria-hidden="true" />
                </button>
              ) : null}
            </div>

            <div className="quiz-submit-wrap">
              <button
                type="button"
                className="pm-btn pm-btn-ghost"
                onClick={() => handleResetToSetup()}
              >
                Cancel Quiz
              </button>
              <button
                type="button"
                className="pm-btn pm-btn-primary"
                onClick={() => setConfirmOpen(true)}
                disabled={!allAnswered || isSubmitting}
                title={!allAnswered ? 'Answer all questions before submitting' : 'Submit quiz'}
              >
                <HiOutlineClipboardDocumentCheck aria-hidden="true" />
                <span>Submit Quiz</span>
              </button>
            </div>
          </div>
        </section>
      )}

      {quizResult && (
        <div className="quiz-results-stack">
          <section className="pm-card quiz-result-summary-card">
            <div className="quiz-result-top">
              <div>
                <span className="pm-badge pm-badge-primary">Backend Verified Result</span>
                <h2 className="quiz-result-title">{quizResult.quiz_title}</h2>
                <p className="quiz-result-summary-text">{quizResult.summary}</p>
              </div>
              <div className="quiz-score-circle">
                <strong>{Math.round(quizResult.percentage)}%</strong>
                <span>
                  {quizResult.score}/{quizResult.total_questions}
                </span>
              </div>
            </div>

            <div className="quiz-result-meta">
              {quizResult.topic_breakdown.map((tb) => (
                <span
                  key={tb.topic}
                  className={`pm-badge ${tb.accuracy >= 70 ? 'pm-badge-success' : 'pm-badge-warning'}`}
                >
                  {tb.topic}: {tb.correct}/{tb.total} ({tb.accuracy}%)
                </span>
              ))}
            </div>

            <div className="pm-preview-banner">
              <span>
                <strong>Adaptive Engine Update:</strong> {quizResult.adaptive_update_note}
              </span>
            </div>

            <div className="quiz-result-actions">
              <button
                type="button"
                className="pm-btn pm-btn-primary"
                onClick={() =>
                  handleResetToSetup(quizResult.weak_topics_identified[0] || topic)
                }
              >
                <HiOutlineSparkles aria-hidden="true" />
                <span>
                  {quizResult.weak_topics_identified.length > 0
                    ? `Practice ${quizResult.weak_topics_identified[0]}`
                    : 'Take Another Quiz'}
                </span>
              </button>
              <Link to="/progress" className="pm-btn pm-btn-secondary">
                View My Progress
              </Link>
              <Link to="/learning-plans" className="pm-btn pm-btn-secondary">
                Adapt Learning Plan
              </Link>
            </div>
          </section>

          <section className="pm-card quiz-explanations-card">
            <h2 className="pm-section-title">Answer Review &amp; Explanations</h2>
            <div className="quiz-review-list">
              {quizResult.question_results.map((item, idx) => (
                <article
                  key={item.question_id}
                  className={`quiz-review-item ${item.is_correct ? 'correct' : 'incorrect'}`}
                >
                  <div className="quiz-review-head">
                    <span className="quiz-review-status">
                      {item.is_correct ? (
                        <HiOutlineCheckCircle className="icon-correct" aria-hidden="true" />
                      ) : (
                        <HiOutlineXCircle className="icon-wrong" aria-hidden="true" />
                      )}
                      <strong>
                        Q{idx + 1}: {item.is_correct ? 'Correct' : 'Incorrect'}
                      </strong>
                    </span>
                    <span className="pm-badge pm-badge-neutral">{item.topic}</span>
                  </div>

                  <p className="quiz-review-question">{item.question_text}</p>
                  <p className="quiz-review-answer">
                    <strong>Your answer:</strong> {item.selected_answer} &bull;{' '}
                    <strong>Correct answer:</strong> {item.correct_answer}
                  </p>
                  <p className="quiz-review-explanation">{item.explanation}</p>
                </article>
              ))}
            </div>
          </section>

          <FeedbackForm defaultTopic={activeQuiz?.topic || topic} />
        </div>
      )}

      <Modal
        isOpen={confirmOpen}
        title="Submit Quiz for Evaluation?"
        subtitle="Your answers will be scored on the backend and used to update your topic mastery."
        onClose={() => setConfirmOpen(false)}
        footer={
          <>
            <button
              type="button"
              className="pm-btn pm-btn-secondary"
              onClick={() => setConfirmOpen(false)}
              disabled={isSubmitting}
            >
              Review Answers
            </button>
            <button
              type="button"
              className="pm-btn pm-btn-primary"
              onClick={handleConfirmSubmit}
              disabled={isSubmitting}
            >
              {isSubmitting ? 'Evaluating...' : 'Confirm & Submit'}
            </button>
          </>
        }
      >
        <p className="quiz-modal-copy">
          You have answered {answeredCount} out of {questions.length} questions for{' '}
          <strong>{activeQuiz?.topic}</strong>.
        </p>
      </Modal>
    </div>
  );
}

export default QuizPage;
