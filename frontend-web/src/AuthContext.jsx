import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { hospitalApi } from './api/client';

const AuthContext = createContext(null);

function storeUser(user) {
  if (user) sessionStorage.setItem('user', JSON.stringify(user));
  else sessionStorage.removeItem('user');
}

export function AuthProvider({ children }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState(null);
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    let active = true;

    async function restoreSession() {
      sessionStorage.removeItem('access_token');
      try {
        const session = await hospitalApi.authSession();
        const restoredUser = { ...session.item, userType: session.userType };
        storeUser(restoredUser);
        if (active) setUser(restoredUser);
      } catch {
        storeUser(null);
        if (active) setUser(null);
      } finally {
        if (active) setIsReady(true);
      }
    }

    restoreSession().finally(() => {
      if (active) setIsReady(true);
    });
    return () => { active = false; };
  }, []);

  const login = useCallback((userData, userType) => {
    const nextUser = { ...userData, userType };
    sessionStorage.removeItem('access_token');
    storeUser(nextUser);
    setUser(nextUser);
    setIsReady(true);
  }, []);

  const updateUser = useCallback((userData) => {
    setUser((currentUser) => {
      if (!currentUser) return currentUser;
      const nextUser = { ...currentUser, ...userData, userType: currentUser.userType };
      storeUser(nextUser);
      return nextUser;
    });
  }, []);

  const logout = useCallback(async () => {
    try {
      await hospitalApi.logout();
    } catch {
      // Clear the local route state even if the server is unreachable.
    } finally {
      storeUser(null);
      sessionStorage.removeItem('access_token');
      queryClient.clear();
      setUser(null);
      setIsReady(true);
    }
  }, [queryClient, user]);

  const value = useMemo(
  () => ({
    user,
    userType: user?.userType ?? null,
    isReady,
    login,
    updateUser,
    logout,
  }),
  [user, isReady, login, updateUser, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth phải nằm trong <AuthProvider>');
  return ctx;
}