import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  HiOutlineBars3,
  HiOutlineBell,
  HiOutlineArrowLeftOnRectangle,
  HiOutlineMagnifyingGlass,
  HiOutlineMoon,
  HiOutlineSun,
  HiOutlineXMark,
} from 'react-icons/hi2';
import { useApp } from '../../context/AppContext';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import { ALL_NAV_ITEMS, getRouteMetadata } from '../../utils/navigation';
import './Navbar.css';

function getInitials(fullName = '') {
  return fullName
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('') || 'ST';
}

function Navbar({ onOpenMobileMenu, onLogoutClick }) {
  const location = useLocation();
  const navigate = useNavigate();
  const { theme, toggleTheme } = useTheme();
  const { user } = useAuth();
  const {
    profile,
    tasks,
    notifications,
    markNotificationRead,
    markAllNotificationsRead,
  } = useApp();

  const [searchQuery, setSearchQuery] = useState('');
  const [searchFocused, setSearchFocused] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);

  const searchRef = useRef(null);
  const notifRef = useRef(null);
  const profileRef = useRef(null);

  const routeMeta = getRouteMetadata(location.pathname);
  const unreadCount = notifications.filter((item) => !item.read).length;

  useEffect(() => {
    function handleOutsideClick(event) {
      if (searchRef.current && !searchRef.current.contains(event.target)) {
        setSearchFocused(false);
      }
      if (notifRef.current && !notifRef.current.contains(event.target)) {
        setNotifOpen(false);
      }
      if (profileRef.current && !profileRef.current.contains(event.target)) {
        setProfileMenuOpen(false);
      }
    }

    document.addEventListener('mousedown', handleOutsideClick);
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, []);

  const searchResults = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    if (!query) return [];

    const pageMatches = ALL_NAV_ITEMS.filter(
      (item) =>
        item.label.toLowerCase().includes(query) ||
        item.description.toLowerCase().includes(query)
    ).map((item) => ({
      id: `nav-${item.id}`,
      title: item.label,
      subtitle: `Page • ${item.section}`,
      path: item.path,
    }));

    const taskMatches = tasks
      .filter(
        (task) =>
          task.title.toLowerCase().includes(query) ||
          task.subject.toLowerCase().includes(query)
      )
      .slice(0, 4)
      .map((task) => ({
        id: `task-${task.id}`,
        title: task.title,
        subtitle: `Task • ${task.subject} (${task.status})`,
        path: '/learning-plans',
      }));

    return [...pageMatches, ...taskMatches].slice(0, 6);
  }, [searchQuery, tasks]);

  function handleSelectSearchResult(path) {
    setSearchQuery('');
    setSearchFocused(false);
    navigate(path);
  }

  function handleNotificationClick(notification) {
    markNotificationRead(notification.id);
    setNotifOpen(false);
    if (notification.targetPath) {
      navigate(notification.targetPath);
    }
  }

  return (
    <header className="navbar">
      <div className="navbar-left">
        <button
          type="button"
          className="navbar-icon-btn mobile-menu-btn"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
        >
          <HiOutlineBars3 />
        </button>

        <div className="navbar-breadcrumb">
          <span className="breadcrumb-section">{routeMeta.section}</span>
          <h1 className="breadcrumb-title">{routeMeta.title}</h1>
        </div>
      </div>

      <div className="navbar-right">
        <div className="navbar-search-wrap" ref={searchRef}>
          <div className="navbar-search-box">
            <HiOutlineMagnifyingGlass className="search-icon" aria-hidden="true" />
            <label htmlFor="global-search" className="sr-only">
              Search tasks or pages
            </label>
            <input
              id="global-search"
              type="search"
              className="navbar-search-input"
              placeholder="Search tasks, topics, pages..."
              value={searchQuery}
              onFocus={() => setSearchFocused(true)}
              onChange={(event) => {
                setSearchQuery(event.target.value);
                setSearchFocused(true);
              }}
            />
            {searchQuery && (
              <button
                type="button"
                className="search-clear-btn"
                onClick={() => setSearchQuery('')}
                aria-label="Clear search"
              >
                <HiOutlineXMark />
              </button>
            )}
          </div>

          {searchFocused && searchQuery.trim().length > 0 && (
            <div className="navbar-dropdown search-dropdown" role="listbox">
              {searchResults.length > 0 ? (
                searchResults.map((result) => (
                  <button
                    key={result.id}
                    type="button"
                    className="search-result-item"
                    onClick={() => handleSelectSearchResult(result.path)}
                  >
                    <span className="search-result-title">{result.title}</span>
                    <span className="search-result-sub">{result.subtitle}</span>
                  </button>
                ))
              ) : (
                <div className="dropdown-empty">No matching tasks or pages found.</div>
              )}
            </div>
          )}
        </div>

        <button
          type="button"
          className="navbar-icon-btn"
          onClick={toggleTheme}
          aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
          title={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
        >
          {theme === 'light' ? <HiOutlineMoon /> : <HiOutlineSun />}
        </button>

        <div className="navbar-notif-wrap" ref={notifRef}>
          <button
            type="button"
            className="navbar-icon-btn"
            onClick={() => setNotifOpen((prev) => !prev)}
            aria-label="Toggle notifications"
            aria-expanded={notifOpen}
          >
            <HiOutlineBell />
            {unreadCount > 0 && <span className="notif-badge">{unreadCount}</span>}
          </button>

          {notifOpen && (
            <div className="navbar-dropdown notif-dropdown">
              <div className="notif-header">
                <span className="notif-title">Notifications</span>
                {unreadCount > 0 && (
                  <button
                    type="button"
                    className="notif-mark-all"
                    onClick={markAllNotificationsRead}
                  >
                    Mark all read
                  </button>
                )}
              </div>

              <div className="notif-list">
                {notifications.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className={`notif-item ${item.read ? 'read' : 'unread'}`}
                    onClick={() => handleNotificationClick(item)}
                  >
                    <div className="notif-item-top">
                      <span className="notif-item-title">{item.title}</span>
                      <span className="notif-item-time">{item.time}</span>
                    </div>
                    <p className="notif-item-desc">{item.description}</p>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="navbar-profile-wrap" ref={profileRef}>
          <button
            type="button"
            className="navbar-profile"
            title="Open account menu"
            onClick={() => setProfileMenuOpen((open) => !open)}
            aria-expanded={profileMenuOpen}
          >
            <span className="profile-avatar" aria-hidden="true">
              {getInitials(user?.full_name || profile.fullName)}
            </span>
            <span className="profile-meta">
              <span className="profile-name">{user?.full_name || profile.fullName}</span>
              <span className="profile-role">{user?.email || `${profile.degree} Student`}</span>
            </span>
          </button>
          {profileMenuOpen && (
            <div className="navbar-dropdown profile-dropdown">
              <Link
                to="/profile"
                className="profile-menu-item"
                onClick={() => setProfileMenuOpen(false)}
              >
                View profile
              </Link>
              <button
                type="button"
                className="profile-menu-item profile-menu-logout"
                onClick={() => {
                  setProfileMenuOpen(false);
                  onLogoutClick();
                }}
              >
                <HiOutlineArrowLeftOnRectangle aria-hidden="true" />
                Sign out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

export default Navbar;
