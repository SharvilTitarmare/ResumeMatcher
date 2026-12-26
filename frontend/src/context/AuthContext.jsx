import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { TOKEN_KEY } from '../services/api';
import { authService } from '../services/authService';
import { profileService } from '../services/profileService';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY));
  const [avatarUrl, setAvatarUrl] = useState(null);
  const [loading, setLoading] = useState(true);

  const clearLocalSession = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setAvatarUrl((prev) => {
      if (prev) window.URL.revokeObjectURL(prev);
      return null;
    });
  }, []);

  const loadAvatar = useCallback(async (profilePicture) => {
    if (!profilePicture) {
      setAvatarUrl((prev) => {
        if (prev) window.URL.revokeObjectURL(prev);
        return null;
      });
      return;
    }
    try {
      const url = await profileService.getAvatarBlobUrl(profilePicture);
      setAvatarUrl((prev) => {
        if (prev) window.URL.revokeObjectURL(prev);
        return url;
      });
    } catch {
      setAvatarUrl(null);
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      await authService.logout();
    } catch {
      // ignore if token already expired
    }
    clearLocalSession();
  }, [clearLocalSession]);

  const refreshUser = useCallback(async () => {
    try {
      // Works via BOTH HttpOnly cookie AND Authorization header
      const profile = await authService.me();
      setUser(profile);
      await loadAvatar(profile.profile_picture);
    } catch {
      clearLocalSession();
    } finally {
      setLoading(false);
    }
  }, [clearLocalSession, loadAvatar]);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  useEffect(() => {
    const handleUnauth = () => clearLocalSession();
    window.addEventListener('skillmatch:unauthorized', handleUnauth);
    return () => window.removeEventListener('skillmatch:unauthorized', handleUnauth);
  }, [clearLocalSession]);

  const login = async (email, password, rememberMe = false) => {
    const data = await authService.login({ email, password, remember_me: rememberMe });
    localStorage.setItem(TOKEN_KEY, data.access_token);
    setToken(data.access_token);
    setUser(data.user);
    await loadAvatar(data.user.profile_picture);
    return data.user;
  };

  const register = async (formData) => {
    const data = await authService.register(formData);
    localStorage.setItem(TOKEN_KEY, data.access_token);
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        avatarUrl,
        loading,
        isAuthenticated: Boolean(user),
        login,
        register,
        logout,
        clearLocalSession,
        refreshUser,
        loadAvatar,
        setUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
