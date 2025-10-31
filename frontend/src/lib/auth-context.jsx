import { createContext, useContext, useState, useEffect } from 'react';
import { loginUser, findUserByEmail } from './mock-data';

const AuthContext = createContext({
  user: null,
  token: null,
  login: async () => {},
  logout: () => {},
  isAuthenticated: false,
  isLoading: true,
});

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  // Initialize auth state from localStorage
  useEffect(() => {
    const storedToken = localStorage.getItem('nexdesk_token');
    if (storedToken) {
      setToken(storedToken);
      // Decode token to get user info
      const userData = findUserByEmail('dummy'); // This extracts from token
      setUser(userData);
    }
    setIsLoading(false);
  }, []);

  const login = async (email, password) => {
    try {
      const response = await loginUser(email, password);
      const { access_token } = response;
      
      // Store token
      localStorage.setItem('nexdesk_token', access_token);
      setToken(access_token);

      // Decode token to extract user data
      const payload = JSON.parse(atob(access_token.split('.')[1]));
      const userData = {
        email: payload.sub,
        name: payload.name,
        role: payload.role,
      };
      
      setUser(userData);
      return userData;
    } catch (error) {
      throw error;
    }
  };

  const logout = () => {
    localStorage.removeItem('nexdesk_token');
    setToken(null);
    setUser(null);
  };

  const value = {
    user,
    token,
    login,
    logout,
    isAuthenticated: !!token && !!user,
    isLoading,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
}
