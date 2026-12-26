"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiRequest, getStoredToken, setStoredToken } from "@/lib/api";
import type { AuthResponse, Gym, IntegrationFlags, User } from "@/lib/types";

interface AuthContextValue {
  user: User | null;
  gym: Gym | null;
  integrations: IntegrationFlags | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: {
    gym_name: string;
    city: string;
    currency: "INR" | "USD" | "EUR" | "GBP";
    full_name: string;
    email: string;
    password: string;
  }) => Promise<User>;
  registerMember: (payload: {
    gym_slug: string;
    full_name: string;
    email: string;
    phone: string;
    goal: string;
    password: string;
  }) => Promise<User>;
  logout: () => void;
  refreshSession: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [gym, setGym] = useState<Gym | null>(null);
  const [integrations, setIntegrations] = useState<IntegrationFlags | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshSession = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setGym(null);
      setLoading(false);
      return;
    }
    try {
      const data = await apiRequest<{
        user: User;
        gym: Gym;
        integrations: IntegrationFlags;
      }>("/api/v1/auth/me");
      setUser(data.user);
      setGym(data.gym);
      setIntegrations(data.integrations);
    } catch {
      setStoredToken(null);
      setUser(null);
      setGym(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshSession();
  }, [refreshSession]);

  const login = useCallback(
    async (email: string, password: string) => {
      const res = await apiRequest<AuthResponse>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setStoredToken(res.access_token);
      setUser(res.user);
      setGym(res.gym);
      await refreshSession();
      return res.user;
    },
    [refreshSession]
  );

  const register = useCallback(
    async (payload: {
      gym_name: string;
      city: string;
      currency: "INR" | "USD" | "EUR" | "GBP";
      full_name: string;
      email: string;
      password: string;
    }) => {
      const res = await apiRequest<AuthResponse>("/api/v1/auth/register", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setStoredToken(res.access_token);
      setUser(res.user);
      setGym(res.gym);
      await refreshSession();
      return res.user;
    },
    [refreshSession]
  );

  const registerMember = useCallback(
    async (payload: {
      gym_slug: string;
      full_name: string;
      email: string;
      phone: string;
      goal: string;
      password: string;
    }) => {
      const res = await apiRequest<AuthResponse>("/api/v1/auth/register-member", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setStoredToken(res.access_token);
      setUser(res.user);
      setGym(res.gym);
      await refreshSession();
      return res.user;
    },
    [refreshSession]
  );

  const logout = useCallback(() => {
    setStoredToken(null);
    setUser(null);
    setGym(null);
    setIntegrations(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, gym, integrations, loading, login, register, registerMember, logout, refreshSession }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}