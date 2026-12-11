import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import {
  fetchCurrentAccount,
  loginAccount,
  logoutAccount,
  registerAccount,
} from '../services/authService';
import { setCsrfToken } from '../services/httpClient';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [status, setStatus] = useState('loading');

  useEffect(() => {
    let active = true;

    fetchCurrentAccount()
      .then((result) => {
        if (!active) return;
        setCsrfToken(result.csrf_token);
        setUser(result.user);
        setStatus('authenticated');
      })
      .catch(() => {
        if (!active) return;
        setCsrfToken('');
        setUser(null);
        setStatus('unauthenticated');
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    function handleUnauthorized() {
      setCsrfToken('');
      setUser(null);
      setStatus('unauthenticated');
    }

    window.addEventListener('prepmate:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('prepmate:unauthorized', handleUnauthorized);
  }, []);

  const register = useCallback((payload) => registerAccount(payload), []);

  const login = useCallback(async (payload) => {
    const result = await loginAccount(payload);
    setCsrfToken(result.csrf_token);
    setUser(result.user);
    setStatus('authenticated');
    return result.user;
  }, []);

  const logout = useCallback(async () => {
    let confirmed = true;
    try {
      await logoutAccount();
    } catch {
      confirmed = false;
    } finally {
      setCsrfToken('');
      setUser(null);
      setStatus('unauthenticated');
    }
    return confirmed;
  }, []);

  const value = useMemo(
    () => ({ user, status, register, login, logout }),
    [user, status, register, login, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
