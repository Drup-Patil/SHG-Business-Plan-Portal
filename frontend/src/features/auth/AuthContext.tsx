import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { api, LOGOUT_EVENT, post, tokens } from "@/api/client";
import type { Me, TokenOut } from "@/api/types";

type AuthValue = {
  me: Me | null;
  loading: boolean;
  signIn: (t: TokenOut) => void;
  signOut: () => Promise<void>;
  setMe: (m: Me) => void;
};

const AuthCtx = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const { i18n } = useTranslation();
  const [hasToken, setHasToken] = useState(!!tokens.access);

  const meQuery = useQuery({
    queryKey: ["me"],
    queryFn: () => api<Me>("/me"),
    enabled: hasToken,
    retry: false,
    staleTime: Infinity,
  });
  const me = hasToken ? (meQuery.data ?? null) : null;

  useEffect(() => {
    const onLogout = () => { setHasToken(false); qc.removeQueries(); };
    window.addEventListener(LOGOUT_EVENT, onLogout);
    return () => window.removeEventListener(LOGOUT_EVENT, onLogout);
  }, [qc]);

  // After consent, the user's saved language wins over the device default.
  useEffect(() => {
    if (me?.consent_at && me.language !== i18n.language) i18n.changeLanguage(me.language);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [me?.id]);

  const signIn = useCallback((t: TokenOut) => {
    tokens.set(t.access_token, t.refresh_token);
    qc.setQueryData(["me"], t.user);
    setHasToken(true);
  }, [qc]);

  const signOut = useCallback(async () => {
    try { await post("/auth/logout"); } catch { /* token may already be invalid */ }
    tokens.clear();
    qc.removeQueries();
    setHasToken(false);
  }, [qc]);

  const setMe = useCallback((m: Me) => qc.setQueryData(["me"], m), [qc]);

  return (
    <AuthCtx.Provider value={{ me, loading: hasToken && meQuery.isPending, signIn, signOut, setMe }}>
      {children}
    </AuthCtx.Provider>
  );
}

export function useAuth() {
  const v = useContext(AuthCtx);
  if (!v) throw new Error("useAuth outside AuthProvider");
  return v;
}
