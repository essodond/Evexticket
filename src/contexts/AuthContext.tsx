import React, { createContext, useContext, useEffect, useState } from 'react';
import apiService, { AuthUser } from '../services/api';

type User = AuthUser;
export type AuthPortal = 'client' | 'company' | 'guichet' | 'admin';

interface AuthContextValue {
  user: User | null;
  isAuthenticated: boolean;
  loading: boolean;
  /** True when the backend is taking unusually long to respond (Render.com cold start). */
  serverStarting: boolean;
  login: (identifier: string, secret: string, portal?: AuthPortal) => Promise<User>;
  register: (payload: Parameters<typeof apiService.register>[0]) => Promise<User>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [serverStarting, setServerStarting] = useState(false);

  useEffect(() => {
    let mounted = true;

    // Preemptively wake the backend (fire-and-forget) so it's warm by the time the user logs in
    apiService.warmup();

    // Show "server is starting" banner after 3s if auth is still loading
    const serverStartTimer = setTimeout(() => {
      if (mounted) setServerStarting(true);
    }, 3000);

    const run = async () => {
      try {
        // Use sessionStorage (cleared on browser close) instead of localStorage for security
        // TODO: Migrate to httpOnly cookies + refresh tokens (backend support required)
        const token = typeof sessionStorage !== 'undefined' ? sessionStorage.getItem('authToken') : null;
        if (token) {
          apiService.setAuthToken(token);
          try {
            const me = await apiService.getMe();
            if (!mounted) return;
            setUser(me);
            try { sessionStorage.setItem('user', JSON.stringify(me)); } catch { /* Storage can be unavailable. */ }
          } catch {
            // Token invalid, expired, or server timed out — force clean logout
            apiService.setAuthToken(null);
            try { sessionStorage.removeItem('authToken'); sessionStorage.removeItem('user'); } catch { /* Storage can be unavailable. */ }
          }
        }
      } finally {
        clearTimeout(serverStartTimer);
        if (mounted) {
          setLoading(false);
          setServerStarting(false);
        }
      }
    };

    run();

    return () => {
      mounted = false;
      clearTimeout(serverStartTimer);
    };
  }, []);

  const login = async (identifier: string, secret: string, portal: AuthPortal = 'client') => {
    const resp = portal === 'admin'
      ? await apiService.loginSuperAdmin(identifier, secret)
      : portal === 'company'
        ? await apiService.loginCompanyAdmin(identifier, secret)
        : portal === 'guichet'
          ? await apiService.loginGuichetAgent(identifier, secret)
          : identifier.includes('@')
            ? await apiService.loginUnifiedEmail(identifier, secret)
            : await apiService.loginClient(identifier, secret);
    if (resp.token) {
      apiService.setAuthToken(resp.token);
      // Use sessionStorage instead of localStorage for security (cleared on browser close)
      try { sessionStorage.setItem('authToken', resp.token); } catch { /* Storage can be unavailable. */ }
    }
    const me = resp.user || await apiService.getMe();
    setUser(me);
    try { sessionStorage.setItem('user', JSON.stringify(me)); } catch { /* Storage can be unavailable. */ }
    return me;
  };

  const register = async (payload: Parameters<typeof apiService.register>[0]) => {
    const resp = await apiService.register(payload);
    if (resp.token) {
      apiService.setAuthToken(resp.token);
      // Use sessionStorage instead of localStorage for security
      try { sessionStorage.setItem('authToken', resp.token); } catch { /* Storage can be unavailable. */ }
    }
    const me = resp.user || await apiService.getMe();
    setUser(me);
    try { sessionStorage.setItem('user', JSON.stringify(me)); } catch { /* Storage can be unavailable. */ }
    return me;
  };

  const logout = () => {
    apiService.setAuthToken(null);
    setUser(null);
    try { sessionStorage.removeItem('authToken'); sessionStorage.removeItem('user'); } catch { /* Storage can be unavailable. */ }
  };

  return (
    <AuthContext.Provider value={{ user, isAuthenticated: !!user, loading, serverStarting, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
};

export default AuthContext;
