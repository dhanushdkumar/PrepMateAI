import { useState } from 'react';
import {
  HiOutlineCheckCircle,
  HiOutlinePencilSquare,
  HiOutlineXMark,
} from 'react-icons/hi2';
import { useApp } from '../../context/AppContext';
import './ProfilePage.css';

const PROGRAMMING_LANGUAGES = ['Java', 'Python', 'C++', 'JavaScript', 'TypeScript'];

function getInitials(name) {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('') || 'ST';
}

function validateProfile(formData) {
  const nextErrors = {};

  if (!formData.fullName.trim()) nextErrors.fullName = 'Full name is required.';
  if (!formData.email.trim()) {
    nextErrors.email = 'Email address is required.';
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email.trim())) {
    nextErrors.email = 'Please enter a valid email address.';
  }
  if (!formData.college.trim()) nextErrors.college = 'College name is required.';
  if (!formData.degree.trim()) nextErrors.degree = 'Degree is required.';
  if (!formData.department.trim()) nextErrors.department = 'Department is required.';

  const gradYear = Number(formData.graduationYear);
  if (!Number.isInteger(gradYear) || gradYear < 2020 || gradYear > 2035) {
    nextErrors.graduationYear = 'Enter a valid year between 2020 and 2035.';
  }

  if (!formData.careerGoal.trim()) nextErrors.careerGoal = 'Career goal is required.';

  const hours = Number(formData.dailyStudyHours);
  if (Number.isNaN(hours) || hours < 1 || hours > 16) {
    nextErrors.dailyStudyHours = 'Daily study hours must be between 1 and 16.';
  }

  return nextErrors;
}

function ProfilePage() {
  const { profile, setProfile } = useApp();
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState(profile);
  const [errors, setErrors] = useState({});
  const [savedNotice, setSavedNotice] = useState('');

  function handleStartEdit() {
    setFormData(profile);
    setErrors({});
    setSavedNotice('');
    setIsEditing(true);
  }

  function handleCancelEdit() {
    setFormData(profile);
    setErrors({});
    setIsEditing(false);
  }

  function handleFieldChange(field, value) {
    setFormData((prev) => ({ ...prev, [field]: value }));
    if (errors[field]) {
      setErrors((prev) => ({ ...prev, [field]: '' }));
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    const validationErrors = validateProfile(formData);
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors);
      return;
    }

    const cleaned = {
      ...formData,
      fullName: formData.fullName.trim(),
      email: formData.email.trim(),
      college: formData.college.trim(),
      degree: formData.degree.trim(),
      department: formData.department.trim(),
      careerGoal: formData.careerGoal.trim(),
    };

    setProfile(cleaned);
    setFormData(cleaned);
    setIsEditing(false);
    setSavedNotice('Profile preferences saved locally.');
  }

  return (
    <div className="profile-page">
      <section className="pm-card profile-hero-card">
        <div className="profile-hero-left">
          <div className="profile-hero-avatar" aria-hidden="true">
            {getInitials(profile.fullName)}
          </div>
          <div>
            <h2 className="profile-hero-name">{profile.fullName}</h2>
            <p className="profile-hero-sub">
              {profile.degree} &bull; {profile.department} &bull; Class of {profile.graduationYear}
            </p>
            <p className="profile-hero-college">{profile.college}</p>
          </div>
        </div>

        <div className="profile-hero-actions">
          {!isEditing ? (
            <button type="button" className="pm-btn pm-btn-primary" onClick={handleStartEdit}>
              <HiOutlinePencilSquare aria-hidden="true" />
              <span>Edit Profile</span>
            </button>
          ) : (
            <span className="pm-badge pm-badge-primary">Editing Mode</span>
          )}
        </div>
      </section>

      {savedNotice && (
        <div className="pm-preview-banner profile-saved-banner" role="status">
          <span className="saved-notice-text">
            <HiOutlineCheckCircle aria-hidden="true" />
            {savedNotice}
          </span>
        </div>
      )}

      <form className="pm-card profile-form-card" onSubmit={handleSubmit} noValidate>
        <div className="pm-section-header">
          <div>
            <h2 className="pm-section-title">Student Details &amp; Preparation Preferences</h2>
            <p className="pm-section-subtitle">
              Stored locally in your browser during Milestone 2 (backend sync coming in a later
              milestone)
            </p>
          </div>
        </div>

        <div className="profile-form-grid">
          <div className="form-field">
            <label htmlFor="profile-fullName" className="form-label">
              Full Name
            </label>
            <input
              id="profile-fullName"
              type="text"
              className={`form-input ${errors.fullName ? 'has-error' : ''}`}
              value={formData.fullName}
              onChange={(e) => handleFieldChange('fullName', e.target.value)}
              disabled={!isEditing}
            />
            {errors.fullName && <span className="form-error">{errors.fullName}</span>}
          </div>

          <div className="form-field">
            <label htmlFor="profile-email" className="form-label">
              Email
            </label>
            <input
              id="profile-email"
              type="email"
              className={`form-input ${errors.email ? 'has-error' : ''}`}
              value={formData.email}
              onChange={(e) => handleFieldChange('email', e.target.value)}
              disabled={!isEditing}
            />
            {errors.email && <span className="form-error">{errors.email}</span>}
          </div>

          <div className="form-field">
            <label htmlFor="profile-college" className="form-label">
              College
            </label>
            <input
              id="profile-college"
              type="text"
              className={`form-input ${errors.college ? 'has-error' : ''}`}
              value={formData.college}
              onChange={(e) => handleFieldChange('college', e.target.value)}
              disabled={!isEditing}
            />
            {errors.college && <span className="form-error">{errors.college}</span>}
          </div>

          <div className="form-field">
            <label htmlFor="profile-degree" className="form-label">
              Degree
            </label>
            <input
              id="profile-degree"
              type="text"
              className={`form-input ${errors.degree ? 'has-error' : ''}`}
              value={formData.degree}
              onChange={(e) => handleFieldChange('degree', e.target.value)}
              disabled={!isEditing}
            />
            {errors.degree && <span className="form-error">{errors.degree}</span>}
          </div>

          <div className="form-field">
            <label htmlFor="profile-department" className="form-label">
              Department
            </label>
            <input
              id="profile-department"
              type="text"
              className={`form-input ${errors.department ? 'has-error' : ''}`}
              value={formData.department}
              onChange={(e) => handleFieldChange('department', e.target.value)}
              disabled={!isEditing}
            />
            {errors.department && <span className="form-error">{errors.department}</span>}
          </div>

          <div className="form-field">
            <label htmlFor="profile-graduationYear" className="form-label">
              Graduation Year
            </label>
            <input
              id="profile-graduationYear"
              type="number"
              className={`form-input ${errors.graduationYear ? 'has-error' : ''}`}
              value={formData.graduationYear}
              onChange={(e) => handleFieldChange('graduationYear', e.target.value)}
              disabled={!isEditing}
            />
            {errors.graduationYear && <span className="form-error">{errors.graduationYear}</span>}
          </div>

          <div className="form-field form-field-full">
            <label htmlFor="profile-careerGoal" className="form-label">
              Career Goal
            </label>
            <input
              id="profile-careerGoal"
              type="text"
              className={`form-input ${errors.careerGoal ? 'has-error' : ''}`}
              value={formData.careerGoal}
              onChange={(e) => handleFieldChange('careerGoal', e.target.value)}
              disabled={!isEditing}
            />
            {errors.careerGoal && <span className="form-error">{errors.careerGoal}</span>}
          </div>

          <div className="form-field">
            <label htmlFor="profile-dailyStudyHours" className="form-label">
              Daily Available Study Hours
            </label>
            <input
              id="profile-dailyStudyHours"
              type="number"
              min="1"
              max="16"
              className={`form-input ${errors.dailyStudyHours ? 'has-error' : ''}`}
              value={formData.dailyStudyHours}
              onChange={(e) => handleFieldChange('dailyStudyHours', e.target.value)}
              disabled={!isEditing}
            />
            {errors.dailyStudyHours && <span className="form-error">{errors.dailyStudyHours}</span>}
          </div>

          <div className="form-field">
            <label htmlFor="profile-preferredLanguage" className="form-label">
              Preferred Programming Language
            </label>
            <select
              id="profile-preferredLanguage"
              className="form-input"
              value={formData.preferredLanguage}
              onChange={(e) => handleFieldChange('preferredLanguage', e.target.value)}
              disabled={!isEditing}
            >
              {PROGRAMMING_LANGUAGES.map((lang) => (
                <option key={lang} value={lang}>
                  {lang}
                </option>
              ))}
            </select>
          </div>
        </div>

        {isEditing && (
          <div className="profile-form-actions">
            <button type="button" className="pm-btn pm-btn-secondary" onClick={handleCancelEdit}>
              <HiOutlineXMark aria-hidden="true" />
              <span>Cancel Changes</span>
            </button>
            <button type="submit" className="pm-btn pm-btn-primary">
              <HiOutlineCheckCircle aria-hidden="true" />
              <span>Save Changes</span>
            </button>
          </div>
        )}
      </form>
    </div>
  );
}

export default ProfilePage;
