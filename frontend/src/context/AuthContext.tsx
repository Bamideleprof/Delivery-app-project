import { createContext, useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { fetchMe, fetchWallet, login as loginRequest, signup as signupRequest } from '@/api/auth';
import type { LoginPayload, SignupPayload } from '@/types/auth';
import { getStoredToken, setStoredToken, setUnauthorizedHandler } from '@/api/client';
import type { User } from '@/types/user';
import type { Wallet } from '@/types/wallet';
import { useQueryClient } from '@tanstack/react-query';

export interface AuthContextValue {
  user: User | null;
  wallet: Wallet | null;
  loading: boolean;
  login: (payload: LoginPayload) => Promise<User>;
  signup: (payload: SignupPayload) => Promise<User>;
  logout: () => void;
  refreshWallet: () => Promise<void>;
  updateUser: (updatedUser: User) => void; // ✅ ADDED
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [wallet, setWallet] = useState<Wallet | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const queryClient = useQueryClient();

  const clearSession = useCallback((): void => {
    setStoredToken(null);
    setUser(null);
    setWallet(null);
    queryClient.clear();
  }, [queryClient]);

  useEffect(() => {
    setUnauthorizedHandler(clearSession);
    return () => setUnauthorizedHandler(null);
  }, [clearSession]);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setLoading(false);
      return;
    }

    let cancelled = false;

    async function bootstrap(): Promise<void> {
      try {
        const [me, w] = await Promise.all([fetchMe(), fetchWallet()]);
        if (cancelled) return;
        setUser(me);
        setWallet(w);
      } catch {
        if (cancelled) return;
        clearSession();
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    void bootstrap();
    return () => {
      cancelled = true;
    };
  }, [clearSession]);

  const login = useCallback(async (payload: LoginPayload): Promise<User> => {
    const res = await loginRequest(payload);
    queryClient.clear();
    setStoredToken(res.access_token);
    setUser(res.user);
    setWallet(res.wallet);
    return res.user;
  }, [queryClient]);

  const signup = useCallback(async (payload: SignupPayload): Promise<User> => {
    const res = await signupRequest(payload);
    queryClient.clear();
    setStoredToken(res.access_token);
    setUser(res.user);
    setWallet(res.wallet);
    return res.user;
  }, [queryClient]);

  const logout = useCallback((): void => {
    clearSession();
  }, [clearSession]);

  const refreshWallet = useCallback(async (): Promise<void> => {
    const w = await fetchWallet();
    setWallet(w);
  }, []);

  // ✅ NEW: Update user state from anywhere (e.g., after profile edit)
  const updateUser = useCallback((updatedUser: User): void => {
    setUser(updatedUser);
  }, []);

  const value: AuthContextValue = useMemo(
    () => ({ user, wallet, loading, login, signup, logout, refreshWallet, updateUser }),
    [user, wallet, loading, login, signup, logout, refreshWallet, updateUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}