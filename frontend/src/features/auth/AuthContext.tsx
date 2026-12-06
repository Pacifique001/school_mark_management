import React, { createContext, useContext, useState, useEffect } from 'react';
import type { User, RoleCode, AuthResponse } from '@/lib/types';
import { getStoredToken, getStoredUser, setAuthSession, clearAuthSession, apiRequest } from '@/lib/api';

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (username: string, password: string) => Promise<User>;
  logout: () => void;
  updateUser: (partial: Partial<User>) => void;
  hasPermission: (permission: string) => boolean;
  hasRole: (role: RoleCode) => boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(getStoredUser());
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    const token = getStoredToken();
    const storedUser = getStoredUser();
    if (token && storedUser) {
      setUser(storedUser);
    } else {
      setUser(null);
    }
    setIsLoading(false);

    const handleUnauthorized = () => {
      setUser(null);
    };

    window.addEventListener('auth:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('auth:unauthorized', handleUnauthorized);
  }, []);

  const login = async (username: string, password: string): Promise<User> => {
    const data = await apiRequest<AuthResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username_or_email: username, password }),
    });

    const resolvedUser: User = data.user ?? {
      id: data.user_id || '',
      username: data.username || username,
      email: data.email ?? null,
      phone: data.phone ?? null,
      full_name: data.full_name || username,
      avatar_url: data.avatar_url ?? null,
      must_change_password: Boolean(data.must_change_password),
      is_active: true,
      roles: data.roles || [],
      permissions: data.permissions || [],
    };

    setAuthSession(data.access_token, data.refresh_token || '', resolvedUser);
    setUser(resolvedUser);
    return resolvedUser;
  };

  const logout = () => {
    clearAuthSession();
    setUser(null);
  };

  const updateUser = (partial: Partial<User>) => {
    setUser((prev) => {
      if (!prev) return prev;
      const updated = { ...prev, ...partial };
      localStorage.setItem('ttc_user', JSON.stringify(updated));
      return updated;
    });
  };

  const hasPermission = (permission: string): boolean => {
    if (!user) return false;
    if (user.roles.includes('ADMIN') || user.roles.includes('PRINCIPAL')) return true;
    return user.permissions.includes(permission);
  };

  const hasRole = (role: RoleCode): boolean => {
    if (!user) return false;
    return user.roles.includes(role);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        isLoading,
        login,
        logout,
        updateUser,
        hasPermission,
        hasRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
