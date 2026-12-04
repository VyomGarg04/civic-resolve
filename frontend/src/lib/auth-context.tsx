"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { apiFetch } from "./api";
import type { TokenResponse, UserProfile } from "./types";

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<UserProfile>;
  register: (payload: Record<string, unknown>) => Promise<UserProfile>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = async () => {
    const token =
      typeof window !== "undefined" ? localStorage.getItem("cr_access_token") : null;
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiFetch<UserProfile>("/auth/me");
      setUser(me);
    } catch {
      localStorage.removeItem("cr_access_token");
      localStorage.removeItem("cr_refresh_token");
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const persistSession = (res: TokenResponse) => {
    localStorage.setItem("cr_access_token", res.access_token);
    localStorage.setItem("cr_refresh_token", res.refresh_token);
    setUser(res.user);
    return res.user;
  };

  const login = async (email: string, password: string) => {
    const res = await apiFetch<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    return persistSession(res);
  };

  const register = async (payload: Record<string, unknown>) => {
    const res = await apiFetch<TokenResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return persistSession(res);
  };

  const logout = () => {
    localStorage.removeItem("cr_access_token");
    localStorage.removeItem("cr_refresh_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
