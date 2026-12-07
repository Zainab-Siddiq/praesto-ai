import { createContext, useContext, useState } from 'react';
import { TOKEN_KEY, USER_KEY, login as apiLogin, registerUser as apiRegister } from './api';

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

const readStoredUser = () => {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null');
  } catch {
    return null;
  }
};

export function AuthProvider({ children }) {
  const [token, setToken] = useState(localStorage.getItem(TOKEN_KEY));
  const [email, setEmail] = useState(localStorage.getItem('praesto_email') || '');
  const [user, setUser] = useState(readStoredUser);

  const persistSession = (data, fallbackEmail) => {
    const em = data?.user?.email || fallbackEmail || '';
    localStorage.setItem(TOKEN_KEY, data.access_token);
    localStorage.setItem('praesto_email', em);
    if (data?.user) localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    setToken(data.access_token);
    setEmail(em);
    setUser(data?.user || null);
    return data;
  };

  const login = async (em) => {
    const data = await apiLogin(em);
    return persistSession(data, em);
  };

  const register = async (payload) => {
    const data = await apiRegister(payload);
    return persistSession(data, payload.email);
  };

  const logout = () => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem('praesto_email');
    localStorage.removeItem(USER_KEY);
    setToken(null);
    setEmail('');
    setUser(null);
  };

  return (
    <Ctx.Provider value={{ token, email, user, login, register, logout }}>
      {children}
    </Ctx.Provider>
  );
}
