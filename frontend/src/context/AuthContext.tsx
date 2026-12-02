import React, { createContext, useContext, useState, useEffect } from 'react';
import api from '../api/client';
import { User } from '../types';

interface AuthContextType {
  user: User | null;
  token: string | null;
  login: (token: string, userData: User) => void;
  logout: () => void;
  hasRole: (role: string) => boolean;
  trackModule: (moduleName: string) => void;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const savedToken = localStorage.getItem('riskia_token');
    const savedUser = localStorage.getItem('riskia_user');
    if (savedToken && savedUser) {
      setToken(savedToken);
      try {
        setUser(JSON.parse(savedUser));
      } catch (e) {
        localStorage.removeItem('riskia_user');
      }
    }
    setIsLoading(false);
  }, []);

  const login = (newToken: string, userData: User) => {
    setToken(newToken);
    setUser(userData);
    localStorage.setItem('riskia_token', newToken);
    localStorage.setItem('riskia_user', JSON.stringify(userData));
  };

  const logout = async () => {
    try {
      if (token) {
        await api.post('/auth/logout');
      }
    } catch (e) {
      // Ignore network errors on logout
    } finally {
      setToken(null);
      setUser(null);
      localStorage.removeItem('riskia_token');
      localStorage.removeItem('riskia_user');
      window.location.href = '/login';
    }
  };

  const hasRole = (role: string): boolean => {
    if (!user) return false;
    if (user.is_superuser) return true;
    return user.roles.some((r) => r.name.toLowerCase() === role.toLowerCase());
  };

  const trackModule = async (moduleName: string) => {
    if (!token) return;
    try {
      await api.post('/auth/heartbeat', { module: moduleName });
    } catch (e) {
      // non-blocking heartbeat
    }
  };

  return (
    <AuthContext.Provider value={{ user, token, login, logout, hasRole, trackModule, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
