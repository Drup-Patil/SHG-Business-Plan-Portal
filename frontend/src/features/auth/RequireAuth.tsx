import { Navigate, Outlet, useLocation } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { useAuth } from "./AuthContext";

export function RequireAuth() {
  const { me, loading } = useAuth();
  const loc = useLocation();
  if (loading) return <Loader2 className="mx-auto mt-16 h-8 w-8 animate-spin" aria-hidden />;
  if (!me) return loc.pathname === "/" ? <Navigate to="/welcome" replace />
    : <Navigate to="/login" replace state={{ from: loc.pathname }} />;
  if (!me.consent_at && loc.pathname !== "/consent") return <Navigate to="/consent" replace />;
  return <Outlet />;
}
