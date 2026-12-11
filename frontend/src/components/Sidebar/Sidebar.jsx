import { NavLink } from 'react-router-dom';
import {
  HiOutlineArrowLeftOnRectangle,
  HiOutlineChevronLeft,
  HiOutlineChevronRight,
  HiOutlineSparkles,
  HiOutlineXMark,
} from 'react-icons/hi2';
import { NAVIGATION_SECTIONS } from '../../utils/navigation';
import './Sidebar.css';

function Sidebar({ collapsed, mobileOpen, onToggleCollapse, onCloseMobile, onLogoutClick }) {
  return (
    <>
      {mobileOpen && (
        <div
          className="sidebar-backdrop"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}

      <aside
        className={`sidebar ${collapsed ? 'collapsed' : ''} ${mobileOpen ? 'mobile-open' : ''}`}
        aria-label="Primary Sidebar"
      >
        <div className="sidebar-top">
          <NavLink
            to="/dashboard"
            className="sidebar-logo"
            onClick={onCloseMobile}
            title="PrepMate AI"
          >
            <span className="sidebar-logo-mark" aria-hidden="true">
              <HiOutlineSparkles />
            </span>
            {!collapsed && <span className="sidebar-logo-text">PrepMate AI</span>}
          </NavLink>

          <button
            type="button"
            className="sidebar-collapse-btn desktop-only"
            onClick={onToggleCollapse}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <HiOutlineChevronRight /> : <HiOutlineChevronLeft />}
          </button>

          <button
            type="button"
            className="sidebar-collapse-btn mobile-only"
            onClick={onCloseMobile}
            aria-label="Close navigation menu"
          >
            <HiOutlineXMark />
          </button>
        </div>

        <nav className="sidebar-nav" aria-label="Dashboard Navigation">
          {NAVIGATION_SECTIONS.map((section) => (
            <div key={section.id} className="sidebar-section">
              {!collapsed && <div className="sidebar-section-label">{section.label}</div>}
              <ul className="sidebar-list">
                {section.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <li key={item.id}>
                      <NavLink
                        to={item.path}
                        onClick={onCloseMobile}
                        title={collapsed ? item.label : undefined}
                        className={({ isActive }) =>
                          `sidebar-link ${isActive ? 'active' : ''}`
                        }
                      >
                        <Icon className="sidebar-link-icon" aria-hidden="true" />
                        {!collapsed && <span className="sidebar-link-text">{item.label}</span>}
                      </NavLink>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          <button
            type="button"
            className="sidebar-logout-btn"
            onClick={onLogoutClick}
            title={collapsed ? 'Logout' : undefined}
          >
            <HiOutlineArrowLeftOnRectangle className="sidebar-link-icon" aria-hidden="true" />
            {!collapsed && <span>Logout</span>}
          </button>
        </div>
      </aside>
    </>
  );
}

export default Sidebar;
