import { createContext, useContext, useEffect, useState } from 'react';
import {
  DEFAULT_PROFILE,
  DEFAULT_SETTINGS,
  INITIAL_NOTIFICATIONS,
  INITIAL_TASKS,
} from '../data/mockData';

const AppContext = createContext(null);

function readStoredJson(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return fallback;
    return JSON.parse(raw);
  } catch {
    return fallback;
  }
}

function writeStoredJson(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Ignore storage write errors
  }
}

export function AppProvider({ children, user }) {
  const scope = user?.id || 'guest';
  const storageKeys = {
    profile: `prepmate_${scope}_profile`,
    tasks: `prepmate_${scope}_tasks`,
    settings: `prepmate_${scope}_settings`,
    notifications: `prepmate_${scope}_notifications`,
  };
  const defaultProfile = {
    ...DEFAULT_PROFILE,
    fullName: user?.full_name || DEFAULT_PROFILE.fullName,
    email: user?.email || DEFAULT_PROFILE.email,
  };
  const [profile, setProfile] = useState(() => readStoredJson(storageKeys.profile, defaultProfile));
  const [tasks, setTasks] = useState(() => readStoredJson(storageKeys.tasks, INITIAL_TASKS));
  const [settings, setSettings] = useState(() => readStoredJson(storageKeys.settings, DEFAULT_SETTINGS));
  const [notifications, setNotifications] = useState(() =>
    readStoredJson(storageKeys.notifications, INITIAL_NOTIFICATIONS)
  );

  useEffect(() => {
    writeStoredJson(storageKeys.profile, profile);
  }, [storageKeys.profile, profile]);

  useEffect(() => {
    writeStoredJson(storageKeys.tasks, tasks);
  }, [storageKeys.tasks, tasks]);

  useEffect(() => {
    writeStoredJson(storageKeys.settings, settings);
  }, [storageKeys.settings, settings]);

  useEffect(() => {
    writeStoredJson(storageKeys.notifications, notifications);
  }, [storageKeys.notifications, notifications]);

  function toggleTaskCompletion(taskId) {
    setTasks((prev) =>
      prev.map((task) => {
        if (task.id !== taskId) return task;
        const nextStatus = task.status === 'completed' ? 'pending' : 'completed';
        return { ...task, status: nextStatus };
      })
    );
  }

  function startTask(taskId) {
    setTasks((prev) =>
      prev.map((task) => {
        if (task.id !== taskId) return task;
        if (task.status === 'completed') return task;
        return { ...task, status: 'in-progress' };
      })
    );
  }

  function updateTaskStatus(taskId, nextStatus) {
    setTasks((prev) =>
      prev.map((task) => (task.id === taskId ? { ...task, status: nextStatus } : task))
    );
  }

  function importRoadmapTasks(roadmap) {
    if (!roadmap?.phases?.length) return 0;

    const existingTitles = new Set(tasks.map((t) => t.title.toLowerCase()));
    const imported = [];

    roadmap.phases.forEach((phase) => {
      (phase.daily_tasks || []).forEach((item, idx) => {
        if (!item.title || existingTitles.has(item.title.toLowerCase())) {
          return;
        }
        existingTitles.add(item.title.toLowerCase());
        imported.push({
          id: `ai-${Date.now()}-${phase.phase_number}-${idx}`,
          title: item.title,
          subject: item.subject || 'General',
          durationMinutes: item.estimated_duration_minutes || 45,
          difficulty: item.difficulty || 'Medium',
          priority: item.priority || 'Medium',
          status: 'pending',
          phaseId: `phase-${Math.min(4, phase.phase_number || 1)}`,
          isToday: imported.length < 2,
          description: item.description || '',
          subtopics: phase.topics?.slice(0, 3) || [],
        });
      });
    });

    if (imported.length > 0) {
      setTasks((prev) => [...imported, ...prev]);
    }
    return imported.length;
  }

  function updateSettingsSection(section, key, value) {
    setSettings((prev) => ({
      ...prev,
      [section]: {
        ...prev[section],
        [key]: value,
      },
    }));
  }

  function markNotificationRead(notificationId) {
    setNotifications((prev) =>
      prev.map((item) => (item.id === notificationId ? { ...item, read: true } : item))
    );
  }

  function markAllNotificationsRead() {
    setNotifications((prev) => prev.map((item) => ({ ...item, read: true })));
  }

  function resetDemoData() {
    setProfile(defaultProfile);
    setTasks(INITIAL_TASKS);
    setSettings(DEFAULT_SETTINGS);
    setNotifications(INITIAL_NOTIFICATIONS);
  }

  const completedTasksCount = tasks.filter((task) => task.status === 'completed').length;
  const totalTasksCount = tasks.length;
  const overallProgressPercent =
    totalTasksCount > 0 ? Math.round((completedTasksCount / totalTasksCount) * 100) : 0;

  return (
    <AppContext.Provider
      value={{
        profile,
        setProfile,
        tasks,
        toggleTaskCompletion,
        startTask,
        updateTaskStatus,
        importRoadmapTasks,
        settings,
        updateSettingsSection,
        notifications,
        markNotificationRead,
        markAllNotificationsRead,
        resetDemoData,
        completedTasksCount,
        totalTasksCount,
        overallProgressPercent,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
}
