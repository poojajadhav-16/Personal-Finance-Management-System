import React, { createContext, useContext, useState } from 'react';
import { api } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('pfms_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem('pfms_token'));

  const saveSession = (data) => {
    localStorage.setItem('pfms_token', data.access_token);
    localStorage.setItem('pfms_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
  };

  const login = async (email, password) => {
    const data = await api.login({ email, password });
    saveSession(data);
    return data.user;
  };

  const register = async (payload) => {
    const data = await api.register(payload);
    saveSession(data);
    return data.user;
  };

  const loginAsDemo = async () => {
    const data = await api.demoLogin();
    saveSession(data);
    return data.user;
  };

  const logout = () => {
    localStorage.removeItem('pfms_token');
    localStorage.removeItem('pfms_user');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, login, register, loginAsDemo, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
