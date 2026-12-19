import { createContext, useContext, useState, ReactNode } from "react";
import api, { session } from "../services/api";
import { Role, User } from "../types";

interface Ctx { user: User | null; login(role: Role, email: string, password: string): Promise<User>; logout(): Promise<void> }
const AuthCtx = createContext<Ctx>(null as any);
export const useAuth = () => useContext(AuthCtx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(session.get()?.user ?? null);
  const login = async (role: Role, email: string, password: string) => {
    const { data } = await api.post(`/auth/${role}/login`, { email, password });
    session.set(data); setUser(data.user); return data.user as User;
  };
  const logout = async () => {
    try { await api.post("/auth/logout"); } catch { /* token may already be invalid */ }
    session.clear(); setUser(null);
  };
  return <AuthCtx.Provider value={{ user, login, logout }}>{children}</AuthCtx.Provider>;
}
