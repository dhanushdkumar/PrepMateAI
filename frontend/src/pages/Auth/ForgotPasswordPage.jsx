import { HiOutlineSparkles } from 'react-icons/hi2';
import { Link } from 'react-router-dom';
import './AuthPages.css';
import './ForgotPasswordPage.css';

function ForgotPasswordPage() {
  return (
    <main className="auth-page">
      <section className="auth-card" aria-labelledby="forgot-password-title">
        <Link className="auth-brand" to="/" aria-label="PrepMate AI home">
          <span className="auth-brand-mark" aria-hidden="true"><HiOutlineSparkles /></span>
          PrepMate AI
        </Link>
        <h1 className="auth-heading" id="forgot-password-title">Password help</h1>
        <p className="auth-description">
          Password reset emails are not configured for this project yet. Contact your PrepMate AI
          administrator to restore access.
        </p>
        <Link className="auth-submit forgot-back-link" to="/login">Back to sign in</Link>
      </section>
    </main>
  );
}

export default ForgotPasswordPage;
