import { useState } from 'react';
import {
  HiOutlineArrowDownTray,
  HiOutlineArrowPath,
  HiOutlineBell,
  HiOutlineChatBubbleLeftRight,
  HiOutlineMoon,
  HiOutlineShieldCheck,
  HiOutlineSun,
} from 'react-icons/hi2';
import { useApp } from '../../context/AppContext';
import { useTheme } from '../../context/ThemeContext';
import { resetDemoScenario, seedDemoScenario } from '../../services/learningService';
import './SettingsPage.css';

function SettingToggle({ id, label, description, checked, onChange }) {
  return (
    <div className="setting-row">
      <div className="setting-row-copy">
        <label htmlFor={id} className="setting-row-label">
          {label}
        </label>
        <p className="setting-row-desc">{description}</p>
      </div>
      <input
        id={id}
        type="checkbox"
        className="pm-switch"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
      />
    </div>
  );
}

function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const { profile, settings, updateSettingsSection, resetDemoData } = useApp();
  const [feedback, setFeedback] = useState('');
  const [demoLoading, setDemoLoading] = useState(false);

  function handleExportPreferences() {
    const payload = JSON.stringify({ theme, profile, settings }, null, 2);
    const blob = new Blob([payload], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = 'prepmate-ai-preferences.json';
    anchor.click();
    URL.revokeObjectURL(url);
    setFeedback('Exported local preferences as prepmate-ai-preferences.json.');
  }

  function handleResetSampleData() {
    resetDemoData();
    setFeedback('Reset local sample tasks, profile, notifications, and settings to defaults.');
  }

  async function handleLoadBackendDemo() {
    setDemoLoading(true);
    try {
      const res = await seedDemoScenario();
      setFeedback(res.message);
    } catch (err) {
      setFeedback(err?.message || 'Unable to load backend demo scenario.');
    } finally {
      setDemoLoading(false);
    }
  }

  async function handleResetBackendDemo() {
    setDemoLoading(true);
    try {
      const res = await resetDemoScenario();
      setFeedback(res.message);
    } catch (err) {
      setFeedback(err?.message || 'Unable to reset backend demo data.');
    } finally {
      setDemoLoading(false);
    }
  }

  return (
    <div className="settings-page">
      {feedback && (
        <div className="pm-preview-banner" role="status">
          <span>{feedback}</span>
        </div>
      )}

      <section className="pm-card settings-card">
        <div className="pm-section-header">
          <div>
            <h2 className="pm-section-title">Appearance Settings</h2>
            <p className="pm-section-subtitle">
              Choose your preferred interface theme (persisted in localStorage)
            </p>
          </div>
        </div>

        <div className="theme-options-grid">
          <button
            type="button"
            className={`theme-option-card ${theme === 'light' ? 'active' : ''}`}
            onClick={() => setTheme('light')}
          >
            <div className="theme-option-icon" aria-hidden="true">
              <HiOutlineSun />
            </div>
            <div className="theme-option-copy">
              <strong>Light Mode</strong>
              <span>Crisp neutral workspace for daytime study</span>
            </div>
          </button>

          <button
            type="button"
            className={`theme-option-card ${theme === 'dark' ? 'active' : ''}`}
            onClick={() => setTheme('dark')}
          >
            <div className="theme-option-icon" aria-hidden="true">
              <HiOutlineMoon />
            </div>
            <div className="theme-option-copy">
              <strong>Dark Mode</strong>
              <span>Reduced glare palette for evening coding sessions</span>
            </div>
          </button>
        </div>
      </section>

      <div className="settings-two-col">
        <section className="pm-card settings-card">
          <div className="settings-card-heading">
            <HiOutlineBell aria-hidden="true" />
            <div>
              <h2 className="pm-section-title">Notification Preferences</h2>
              <p className="pm-section-subtitle">Saved locally in browser preferences</p>
            </div>
          </div>

          <div className="settings-list">
            <SettingToggle
              id="notif-daily"
              label="Daily Study Reminders"
              description="Highlight today's scheduled placement tasks in your workspace."
              checked={settings.notifications.dailyReminders}
              onChange={(val) => updateSettingsSection('notifications', 'dailyReminders', val)}
            />
            <SettingToggle
              id="notif-streak"
              label="Streak Alerts"
              description="Notify when your daily learning streak reaches a milestone."
              checked={settings.notifications.streakAlerts}
              onChange={(val) => updateSettingsSection('notifications', 'streakAlerts', val)}
            />
            <SettingToggle
              id="notif-weekly"
              label="Weekly Progress Digest"
              description="Prepare a weekly summary of completed tasks and study hours."
              checked={settings.notifications.weeklySummary}
              onChange={(val) => updateSettingsSection('notifications', 'weeklySummary', val)}
            />
          </div>
        </section>

        <section className="pm-card settings-card">
          <div className="settings-card-heading">
            <HiOutlineChatBubbleLeftRight aria-hidden="true" />
            <div>
              <h2 className="pm-section-title">Chat Preferences</h2>
              <p className="pm-section-subtitle">Controls AI Assistant UI behavior live</p>
            </div>
          </div>

          <div className="settings-list">
            <SettingToggle
              id="chat-timestamps"
              label="Show Message Timestamps"
              description="Display send/receive time below chat bubbles."
              checked={settings.chat.showTimestamps}
              onChange={(val) => updateSettingsSection('chat', 'showTimestamps', val)}
            />
            <SettingToggle
              id="chat-suggestions"
              label="Show Starter Suggestions"
              description="Show quick goal cards on the AI Assistant welcome screen."
              checked={settings.chat.showSuggestions}
              onChange={(val) => updateSettingsSection('chat', 'showSuggestions', val)}
            />
            <SettingToggle
              id="chat-autoscroll"
              label="Auto-Scroll Messages"
              description="Automatically scroll to the newest response in the thread."
              checked={settings.chat.autoScroll}
              onChange={(val) => updateSettingsSection('chat', 'autoScroll', val)}
            />
          </div>
        </section>
      </div>

      <section className="pm-card settings-card">
        <div className="settings-card-heading">
          <HiOutlineShieldCheck aria-hidden="true" />
          <div>
            <h2 className="pm-section-title">Account Settings</h2>
            <p className="pm-section-subtitle">
              Local workspace management (Authentication is deferred to a later milestone)
            </p>
          </div>
        </div>

        <div className="account-actions-row">
          <div className="account-status-box">
            <span className="pm-badge pm-badge-neutral">Local Workspace Account</span>
            <p className="account-status-text">
              Signed in locally as <strong>{profile.fullName}</strong> ({profile.email}).
              Authentication and password management are planned for a future release.
            </p>
          </div>

          <div className="account-buttons">
            <button
              type="button"
              className="pm-btn pm-btn-primary"
              onClick={handleLoadBackendDemo}
              disabled={demoLoading}
            >
              <span>{demoLoading ? 'Working...' : 'Load Hackathon Demo (Sessions 1–4)'}</span>
            </button>
            <button
              type="button"
              className="pm-btn pm-btn-secondary"
              onClick={handleResetBackendDemo}
              disabled={demoLoading}
            >
              <span>Reset Backend Demo Only</span>
            </button>
            <button
              type="button"
              className="pm-btn pm-btn-secondary"
              onClick={handleExportPreferences}
            >
              <HiOutlineArrowDownTray aria-hidden="true" />
              <span>Export Preferences</span>
            </button>
            <button
              type="button"
              className="pm-btn pm-btn-secondary"
              onClick={handleResetSampleData}
            >
              <HiOutlineArrowPath aria-hidden="true" />
              <span>Reset Local UI Defaults</span>
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}

export default SettingsPage;
