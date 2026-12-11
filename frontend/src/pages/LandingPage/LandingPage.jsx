import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  HiOutlineAcademicCap,
  HiOutlineArrowRight,
  HiOutlineChartBar,
  HiOutlineCheckCircle,
  HiOutlineClipboardDocumentList,
  HiOutlineExclamationCircle,
  HiOutlineMoon,
  HiOutlineSparkles,
  HiOutlineSun,
} from 'react-icons/hi2';
import { useTheme } from '../../context/ThemeContext';
import { fetchHealthStatus } from '../../services/api';
import './LandingPage.css';

function LandingPage() {
  const { theme, toggleTheme } = useTheme();
  const [health, setHealth] = useState({
    status: 'checking',
    message: 'Checking backend connection...',
  });

  useEffect(() => {
    let isMounted = true;

    async function checkBackend() {
      try {
        const data = await fetchHealthStatus();
        if (isMounted) {
          setHealth({
            status: data.status === 'success' ? 'connected' : 'error',
            message: data.message || 'Backend responded',
          });
        }
      } catch {
        if (isMounted) {
          setHealth({
            status: 'error',
            message: 'Backend unavailable (Frontend running standalone)',
          });
        }
      }
    }

    checkBackend();
    return () => {
      isMounted = false;
    };
  }, []);

  return (
    <div className="landing-page">
      <header className="landing-topbar">
        <div className="landing-container landing-topbar-inner">
          <div className="landing-brand">
            <span className="landing-brand-mark" aria-hidden="true">
              <HiOutlineSparkles />
            </span>
            <span className="landing-brand-name">PrepMate AI</span>
          </div>

          <div className="landing-topbar-actions">
            <button
              type="button"
              className="landing-theme-btn"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
            >
              {theme === 'light' ? <HiOutlineMoon /> : <HiOutlineSun />}
            </button>
            <Link to="/dashboard" className="pm-btn pm-btn-primary">
              <span>Open Dashboard</span>
              <HiOutlineArrowRight aria-hidden="true" />
            </Link>
          </div>
        </div>
      </header>

      <main className="landing-main">
        <div className="landing-container">
          <section className="landing-hero pm-card">
            <div className="landing-badge">
              <HiOutlineAcademicCap aria-hidden="true" />
              <span>Adaptive AI Placement Preparation Sidekick</span>
            </div>

            <h1 className="landing-title">PrepMate AI</h1>
            <p className="landing-subtitle">Your Personal AI Placement Preparation Assistant</p>
            <p className="landing-description">
              Organize your interview preparation with personalised study roadmaps, interactive AI
              coaching, daily task tracking, and subject-level readiness analytics.
            </p>

            <div className="landing-cta-group">
              <Link to="/dashboard" className="pm-btn pm-btn-primary">
                <span>Launch Student Dashboard</span>
                <HiOutlineArrowRight aria-hidden="true" />
              </Link>
              <Link to="/assistant" className="pm-btn pm-btn-secondary">
                <HiOutlineSparkles aria-hidden="true" />
                <span>Try AI Assistant Preview</span>
              </Link>
            </div>

            <div className={`landing-health health-${health.status}`} role="status" aria-live="polite">
              {health.status === 'connected' && (
                <HiOutlineCheckCircle className="landing-health-icon" aria-hidden="true" />
              )}
              {health.status === 'error' && (
                <HiOutlineExclamationCircle className="landing-health-icon" aria-hidden="true" />
              )}
              <span>{health.message}</span>
            </div>
          </section>

          <section className="landing-highlights" aria-label="Platform Capabilities">
            <article className="highlight-card pm-card pm-card-interactive">
              <div className="highlight-icon" aria-hidden="true">
                <HiOutlineSparkles />
              </div>
              <h2>Adaptive Study Companion</h2>
              <p>Clarifies your placement goals and builds actionable preparation strategies.</p>
            </article>

            <article className="highlight-card pm-card pm-card-interactive">
              <div className="highlight-icon" aria-hidden="true">
                <HiOutlineClipboardDocumentList />
              </div>
              <h2>Structured Learning Plans</h2>
              <p>Breaks down Java, DSA, SQL, and Aptitude into focused daily milestones.</p>
            </article>

            <article className="highlight-card pm-card pm-card-interactive">
              <div className="highlight-icon" aria-hidden="true">
                <HiOutlineChartBar />
              </div>
              <h2>Progress &amp; Streak Analytics</h2>
              <p>Visualizes weekly consistency, subject proficiency, and performance trends.</p>
            </article>
          </section>
        </div>
      </main>
    </div>
  );
}

export default LandingPage;
