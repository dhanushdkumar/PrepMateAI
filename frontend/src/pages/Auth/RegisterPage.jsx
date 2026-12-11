import { useMemo, useState } from 'react';
import { HiOutlineEye, HiOutlineEyeSlash, HiOutlineSparkles } from 'react-icons/hi2';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import './AuthPages.css';
import './RegisterPage.css';

const initialValues = {
  fullName: '',
  email: '',
  username: '',
  password: '',
  confirmPassword: '',
};

function getPasswordStrength(password) {
  if (!password) return { score: 0, label: 'Use 12+ characters with mixed character types.' };
  const score = [
    password.length >= 12,
    /[a-z]/.test(password) && /[A-Z]/.test(password),
    /\d/.test(password),
    /[^A-Za-z0-9]/.test(password),
  ].filter(Boolean).length;
  const labels = ['Needs work', 'Fair', 'Good', 'Strong'];
  return { score, label: labels[score - 1] || labels[0] };
}

function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [values, setValues] = useState(initialValues);
  const [errors, setErrors] = useState({});
  const [errorMessage, setErrorMessage] = useState('');
  const [passwordVisible, setPasswordVisible] = useState(false);
  const [confirmVisible, setConfirmVisible] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const strength = useMemo(() => getPasswordStrength(values.password), [values.password]);

  function updateField(event) {
    const { name, value } = event.target;
    setValues((current) => ({ ...current, [name]: value }));
    setErrors((current) => ({ ...current, [name]: '' }));
    setErrorMessage('');
  }

  function validate() {
    const nextErrors = {};
    if (values.fullName.trim().length < 2) nextErrors.fullName = 'Enter your full name.';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email.trim())) {
      nextErrors.email = 'Enter a valid email address.';
    }
    if (!/^[a-zA-Z0-9_]{3,30}$/.test(values.username.trim())) {
      nextErrors.username = 'Use 3–30 letters, numbers, or underscores.';
    }
    const passwordChecks = [
      [values.password.length >= 12, 'Use at least 12 characters.'],
      [/[a-z]/.test(values.password), 'Include a lowercase letter.'],
      [/[A-Z]/.test(values.password), 'Include an uppercase letter.'],
      [/\d/.test(values.password), 'Include a number.'],
      [/[^A-Za-z0-9]/.test(values.password), 'Include a symbol.'],
    ];
    const failedPasswordCheck = passwordChecks.find(([passed]) => !passed);
    if (failedPasswordCheck) nextErrors.password = failedPasswordCheck[1];
    if (!values.confirmPassword) nextErrors.confirmPassword = 'Confirm your password.';
    else if (values.password !== values.confirmPassword) {
      nextErrors.confirmPassword = 'Passwords do not match.';
    }
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setErrorMessage('');
    if (!validate()) return;

    setIsSubmitting(true);
    try {
      await register({
        full_name: values.fullName.trim(),
        email: values.email.trim(),
        username: values.username.trim(),
        password: values.password,
        confirm_password: values.confirmPassword,
      });
      navigate('/login', {
        replace: true,
        state: { notice: 'Account created successfully. Sign in to get started.' },
      });
    } catch (error) {
      if (error?.field === 'email' || error?.field === 'username') {
        setErrors((current) => ({ ...current, [error.field]: error.message }));
      } else if (error?.field === 'password') {
        setErrors((current) => ({ ...current, password: error.message }));
      } else {
        setErrorMessage(error?.message || 'Unable to create your account. Please try again.');
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-card auth-card-wide" aria-labelledby="register-title">
        <Link className="auth-brand" to="/" aria-label="PrepMate AI home">
          <span className="auth-brand-mark" aria-hidden="true"><HiOutlineSparkles /></span>
          PrepMate AI
        </Link>
        <h1 className="auth-heading" id="register-title">Create your account</h1>
        <p className="auth-description">A more personal, focused path to your next opportunity.</p>
        {errorMessage && <p className="auth-error" role="alert">{errorMessage}</p>}

        <form className="auth-form register-form" onSubmit={handleSubmit} noValidate>
          <div className="auth-field">
            <label className="auth-label" htmlFor="register-full-name">Full name</label>
            <input
              className={`auth-input ${errors.fullName ? 'is-invalid' : ''}`}
              id="register-full-name"
              name="fullName"
              type="text"
              autoComplete="name"
              placeholder="Your full name"
              value={values.fullName}
              onChange={updateField}
              aria-invalid={Boolean(errors.fullName)}
              required
            />
            {errors.fullName && <span className="auth-field-error">{errors.fullName}</span>}
          </div>

          <div className="auth-field">
            <label className="auth-label" htmlFor="register-email">Email address</label>
            <input
              className={`auth-input ${errors.email ? 'is-invalid' : ''}`}
              id="register-email"
              name="email"
              type="email"
              autoComplete="email"
              autoCapitalize="none"
              placeholder="you@example.com"
              value={values.email}
              onChange={updateField}
              aria-invalid={Boolean(errors.email)}
              required
            />
            {errors.email && <span className="auth-field-error">{errors.email}</span>}
          </div>

          <div className="auth-field">
            <label className="auth-label" htmlFor="register-username">Username</label>
            <input
              className={`auth-input ${errors.username ? 'is-invalid' : ''}`}
              id="register-username"
              name="username"
              type="text"
              autoComplete="username"
              autoCapitalize="none"
              placeholder="Choose a username"
              value={values.username}
              onChange={updateField}
              aria-invalid={Boolean(errors.username)}
              required
            />
            {errors.username && <span className="auth-field-error">{errors.username}</span>}
          </div>

          <div className="auth-field">
            <label className="auth-label" htmlFor="register-password">Password</label>
            <div className="auth-input-wrap">
              <input
                className={`auth-input has-toggle ${errors.password ? 'is-invalid' : ''}`}
                id="register-password"
                name="password"
                type={passwordVisible ? 'text' : 'password'}
                autoComplete="new-password"
                placeholder="Create a strong password"
                value={values.password}
                onChange={updateField}
                aria-invalid={Boolean(errors.password)}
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
            <div className="password-strength" aria-live="polite">
              <div
                className="password-strength-track"
                role="meter"
                aria-label="Password strength"
                aria-valuemin="0"
                aria-valuemax="4"
                aria-valuenow={strength.score}
              >
                <div
                    className={`password-strength-fill strength-${strength.score}`}
                />
              </div>
              <span className="password-strength-label">{strength.label}</span>
            </div>
            {errors.password && <span className="auth-field-error">{errors.password}</span>}
          </div>

          <div className="auth-field">
            <label className="auth-label" htmlFor="register-confirm-password">Confirm password</label>
            <div className="auth-input-wrap">
              <input
                className={`auth-input has-toggle ${errors.confirmPassword ? 'is-invalid' : ''}`}
                id="register-confirm-password"
                name="confirmPassword"
                type={confirmVisible ? 'text' : 'password'}
                autoComplete="new-password"
                placeholder="Enter your password again"
                value={values.confirmPassword}
                onChange={updateField}
                aria-invalid={Boolean(errors.confirmPassword)}
                required
              />
              <button
                className="auth-password-toggle"
                type="button"
                onClick={() => setConfirmVisible((visible) => !visible)}
                aria-label={confirmVisible ? 'Hide confirmation password' : 'Show confirmation password'}
              >
                {confirmVisible ? <HiOutlineEyeSlash /> : <HiOutlineEye />}
              </button>
            </div>
            {errors.confirmPassword && <span className="auth-field-error">{errors.confirmPassword}</span>}
          </div>

          <button className="auth-submit" type="submit" disabled={isSubmitting}>
            <span className="auth-submit-content">
              {isSubmitting && <span className="auth-button-spinner" aria-hidden="true" />}
              {isSubmitting ? 'Creating account…' : 'Create account'}
            </span>
          </button>
        </form>

        <p className="auth-footer">
          Already have an account? <Link className="auth-link" to="/login">Sign in</Link>
        </p>
      </section>
    </main>
  );
}

export default RegisterPage;
