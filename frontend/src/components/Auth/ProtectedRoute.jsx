import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import './ProtectedRoute.css';

export function ProtectedRoute({ children }) {
  const { status, user } = useAuth();
  const location = useLocation();

  if (status === 'loading') {
    return (
      <div className="auth-route-loading" role="status" aria-label="Checking your session">
        <span className="auth-route-spinner" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children || <Outlet />;
}

export function PublicOnlyRoute() {
  const { status, user } = useAuth();

  if (status === 'loading') {
    return (
      <div className="auth-route-loading" role="status" aria-label="Checking your session">
        <span className="auth-route-spinner" />
      </div>
    );
  }

  return user ? <Navigate to="/dashboard" replace /> : <Outlet />;
}
