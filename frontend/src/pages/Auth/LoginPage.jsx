import { useState } from 'react';
import { HiOutlineEye, HiOutlineEyeSlash, HiOutlineSparkles } from 'react-icons/hi2';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import './AuthPages.css';
import './LoginPage.css';

function LoginPage() {
  const { login } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(false);
  const [passwordVisible, setPasswordVisible] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [emailError, setEmailError] = useState('');
  const [passwordError, setPasswordError] = useState('');

  async function handleSubmit(event) {
    event.preventDefault();
    setErrorMessage('');
    setEmailError('');
    setPasswordError('');

    const normalizedEmail = email.trim();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalizedEmail)) {
      setEmailError('Enter a valid email address.');
      return;
    }
    if (!password) {
      setPasswordError('Enter your password.');
      return;
    }

    setIsSubmitting(true);
    try {
      await login({
        email: normalizedEmail,
        password,
        remember_me: rememberMe,
      });
      const requestedPath = location.state?.from?.pathname;
      navigate(requestedPath?.startsWith('/') ? requestedPath : '/dashboard', { replace: true });
    } catch (error) {
      if (error?.field === 'email') setEmailError(error.message);
      else if (error?.field === 'password') setPasswordError(error.message);
      else setErrorMessage(error?.message || 'Unable to sign in. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-card" aria-labelledby="login-title">
        <Link className="auth-brand" to="/" aria-label="PrepMate AI home">
          <span className="auth-brand-mark" aria-hidden="true"><HiOutlineSparkles /></span>
          PrepMate AI
        </Link>
        <h1 className="auth-heading" id="login-title">Welcome back</h1>
        <p className="auth-description">Sign in to pick up where your preparation left off.</p>

        {location.state?.notice && (
          <p className="auth-info" role="status">{location.state.notice}</p>
        )}
        {errorMessage && <p className="auth-error" role="alert">{errorMessage}</p>}

        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          <div className="auth-field">
            <label className="auth-label" htmlFor="login-email">Email address</label>
            <input
              className={`auth-input ${emailError ? 'is-invalid' : ''}`}
              id="login-email"
              type="email"
              name="email"
              autoComplete="email"
              autoCapitalize="none"
              placeholder="you@example.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              aria-invalid={Boolean(emailError)}
              aria-describedby={emailError ? 'login-email-error' : undefined}
              required
            />
            {emailError && <span className="auth-field-error" id="login-email-error">{emailError}</span>}
          </div>

          <div className="auth-field">
            <label className="auth-label" htmlFor="login-password">Password</label>
            <div className="auth-input-wrap">
              <input
                className={`auth-input has-toggle ${passwordError ? 'is-invalid' : ''}`}
                id="login-password"
                type={passwordVisible ? 'text' : 'password'}
                name="password"
                autoComplete="current-password"
                placeholder="Enter your password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                aria-invalid={Boolean(passwordError)}
                aria-describedby={passwordError ? 'login-password-error' : undefined}
                required
              />
              <button
                className="auth-password-toggle"
                type="button"
                onClick={() => setPasswordVisible((visible) => !visible)}
                aria-label={passwordVisible ? 'Hide password' : 'Show password'}
              >
                {passwordVisible ? <HiOutlineEyeSlash /> : <HiOutlineEye />}
              </button>
            </div>
            {passwordError && <span className="auth-field-error" id="login-password-error">{passwordError}</span>}
          </div>

          <div className="auth-login-options">
            <label className="auth-checkbox-label" htmlFor="remember-me">
              <input
                className="auth-checkbox"
                id="remember-me"
                type="checkbox"
                checked={rememberMe}
                onChange={(event) => setRememberMe(event.target.checked)}
              />
              Remember me
            </label>
            <Link className="auth-link" to="/forgot-password">Forgot password?</Link>
          </div>

          <button className="auth-submit" type="submit" disabled={isSubmitting}>
            <span className="auth-submit-content">
              {isSubmitting && <span className="auth-button-spinner" aria-hidden="true" />}
              {isSubmitting ? 'Signing in…' : 'Sign in'}
            </span>
          </button>
        </form>

        <p className="auth-footer">
          New to PrepMate AI? <Link className="auth-link" to="/register">Create an account</Link>
        </p>
      </section>
    </main>
  );
}

export default LoginPage;
