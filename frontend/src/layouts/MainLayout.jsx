import { useState } from 'react';
import { Outlet, useNavigate } from 'react-router-dom';
import Modal from '../components/Common/Modal';
import Navbar from '../components/Navbar/Navbar';
import Sidebar from '../components/Sidebar/Sidebar';
import { useAuth } from '../context/AuthContext';
import './MainLayout.css';

function MainLayout() {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [logoutModalOpen, setLogoutModalOpen] = useState(false);
  const [isLoggingOut, setIsLoggingOut] = useState(false);

  async function handleConfirmLogout() {
    setIsLoggingOut(true);
    const confirmed = await logout();
    setLogoutModalOpen(false);
    setMobileMenuOpen(false);
    setIsLoggingOut(false);
    navigate('/login', {
      replace: true,
      state: {
        notice: confirmed
          ? 'You have signed out successfully.'
          : 'You were signed out on this device, but the server could not confirm the session ended.',
      },
    });
  }

  return (
    <div className={`app-shell ${sidebarCollapsed ? 'sidebar-is-collapsed' : ''}`}>
      <Sidebar
        collapsed={sidebarCollapsed}
        mobileOpen={mobileMenuOpen}
        onToggleCollapse={() => setSidebarCollapsed((prev) => !prev)}
        onCloseMobile={() => setMobileMenuOpen(false)}
        onLogoutClick={() => setLogoutModalOpen(true)}
      />

      <div className="app-workspace">
        <Navbar
          onOpenMobileMenu={() => setMobileMenuOpen(true)}
          onLogoutClick={() => setLogoutModalOpen(true)}
        />

        <main className="app-content">
          <div className="app-content-inner">
            <Outlet />
          </div>
        </main>
      </div>

      <Modal
        isOpen={logoutModalOpen}
        title="Sign out of PrepMate AI?"
        subtitle="Your account data will remain saved and private."
        onClose={() => setLogoutModalOpen(false)}
        footer={
          <>
            <button
              type="button"
              className="pm-btn pm-btn-secondary"
              onClick={() => setLogoutModalOpen(false)}
              disabled={isLoggingOut}
            >
              Stay Here
            </button>
            <button
              type="button"
              className="pm-btn pm-btn-primary"
              onClick={handleConfirmLogout}
              disabled={isLoggingOut}
            >
              {isLoggingOut ? 'Signing out…' : 'Sign out'}
            </button>
          </>
        }
      >
        <p className="logout-modal-text">You can sign back in at any time to continue learning.</p>
      </Modal>
    </div>
  );
}

export default MainLayout;
