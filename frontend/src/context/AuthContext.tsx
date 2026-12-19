import React, { createContext, useContext, useState, useEffect } from 'react';
import type { AuthLoginType, User } from '../types';
import { api } from '../services/api';

interface AuthContextType {
  currentUser: User | null;
  isLoading: boolean;
  login: (loginType: AuthLoginType, email: string, password: string, rememberMe: boolean) => Promise<User>;
  logout: () => Promise<void>;
  greeting: string;
  allUsers: User[];
  refreshUsers: () => Promise<void>;
  liveRevision: number;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [allUsers, setAllUsers] = useState<User[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [liveRevision, setLiveRevision] = useState(0);

  useEffect(() => {
    if (!currentUser) return;
    const close = api.subscribeToLiveUpdates(() => {
      setLiveRevision((revision) => revision + 1);
    });
    return () => {
      close?.();
    };
  }, [currentUser]);

  const calculateGreeting = (name: string): string => {
    const hour = new Date().getHours();
    let timeOfDay = 'Morning';
    if (hour >= 12 && hour < 17) {
      timeOfDay = 'Afternoon';
    } else if (hour >= 17) {
      timeOfDay = 'Evening';
    }
    // Extract first name
    const firstName = name.split(' ')[0] || name;
    return `Good ${timeOfDay}, ${firstName}`;
  };

  useEffect(() => {
    let isMounted = true;
    api.getCurrentUser()
      .then(async (user) => {
        if (!isMounted) return;
        setCurrentUser(user);

        let users: User[] = [];
        if (user && user.role !== 'recruiter') {
          try {
            users = await api.getAllUsers(user.role);
          } catch (error) {
            console.error('Failed to load employee directory', error);
          }
        }
        if (isMounted) setAllUsers(users);
      })
      .catch((error: unknown) => {
        console.error('Failed to initialize auth state', error);
      })
      .finally(() => {
        if (isMounted) setIsLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, []);

  const login = async (
    loginType: AuthLoginType,
    email: string,
    password: string,
    rememberMe: boolean,
  ): Promise<User> => {
    setIsLoading(true);
    try {
      const user = await api.login(loginType, email, password, rememberMe);
      setCurrentUser(user);
      if (user.role === 'recruiter') {
        setAllUsers([]);
      } else {
        try {
          setAllUsers(await api.getAllUsers(user.role));
        } catch (error) {
          console.error('Failed to load employee directory', error);
          setAllUsers([]);
        }
      }
      return user;
    } finally {
      setIsLoading(false);
    }
  };

  const logout = async () => {
    try {
      await api.logout();
    } finally {
      setCurrentUser(null);
      setAllUsers([]);
      setIsLoading(false);
    }
  };

  const refreshUsers = async () => {
    if (!currentUser || currentUser.role === 'recruiter') return;
    const users = await api.getAllUsers(currentUser.role);
    setAllUsers(users);
  };

  const greeting = currentUser ? calculateGreeting(currentUser.name) : 'Welcome';

  return (
    <AuthContext.Provider
      value={{
        currentUser,
        isLoading,
        login,
        logout,
        greeting,
        allUsers,
        refreshUsers,
        liveRevision,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

// Context hooks are intentionally exported alongside their provider.
// eslint-disable-next-line react-refresh/only-export-components
export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
