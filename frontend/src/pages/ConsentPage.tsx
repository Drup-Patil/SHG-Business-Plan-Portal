import { Navigate, useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { CheckCircle2, Loader2, LogOut, ShieldCheck } from "lucide-react";
import { post } from "@/api/client";
import type { Me } from "@/api/types";
import { useAuth } from "@/features/auth/AuthContext";
import { LanguagePicker } from "@/components/LanguagePicker";
import { Logo } from "@/components/illustrations/Logo";
import { Button } from "@/components/ui/button";
import { ErrorBox } from "@/components/ui/form";

export function ConsentPage() {
  const { t, i18n } = useTranslation();
  const { me, setMe, signOut } = useAuth();
  const nav = useNavigate();
  const accept = useMutation({
    mutationFn: () => post<Me>("/me/consent", { language: i18n.language }),
    onSuccess: (m) => { setMe(m); nav("/", { replace: true }); },
  });

  if (me?.consent_at) return <Navigate to="/" replace />;
  const points = t("consent.points", { returnObjects: true }) as string[];

  return (
    <div className="relative isolate flex min-h-screen items-start justify-center px-4 py-8 sm:items-center">
      <img src="/images/group.webp" alt="" className="fixed inset-0 -z-20 h-full w-full object-cover" />
      <div className="fixed inset-0 -z-10 bg-brand-950/75 backdrop-blur-sm" aria-hidden />
      <div className="w-full max-w-lg space-y-5 animate-fade-up">
        <div className="flex items-center gap-3"><Logo className="h-11 w-11" /><span className="font-display text-lg font-bold text-white">{t("app.name")}</span></div>
        <LanguagePicker compact />
        <div className="overflow-hidden rounded-4xl bg-white shadow-2xl">
          <div className="relative isolate flex items-center gap-4 bg-brand-grad p-6 text-white">
            <div className="bg-rangoli absolute inset-0 -z-10" aria-hidden />
            <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-white/15 ring-1 ring-white/25">
              <ShieldCheck className="h-8 w-8 text-marigold-300" aria-hidden />
            </span>
            <div>
              <h1 className="font-display text-xl font-bold">{t("consent.title")}</h1>
              <p className="text-brand-100">{t("home.hello", { name: me?.name ?? "" })}</p>
            </div>
          </div>
          <ul className="space-y-3 p-6">
            {points.map((p) => (
              <li key={p} className="flex items-start gap-3 text-lg">
                <CheckCircle2 className="mt-1 h-5 w-5 shrink-0 text-brand-600" aria-hidden /> {p}
              </li>
            ))}
          </ul>
          <div className="space-y-3 border-t border-stone-100 p-6">
            {accept.error && <ErrorBox error={accept.error} />}
            <Button size="lg" className="w-full" onClick={() => accept.mutate()} disabled={accept.isPending}>
              {accept.isPending ? <Loader2 className="h-5 w-5 animate-spin" aria-hidden /> : <CheckCircle2 className="h-5 w-5" aria-hidden />}
              {t("consent.accept")}
            </Button>
            <Button variant="ghost" className="w-full" onClick={signOut}>
              <LogOut className="h-5 w-5" aria-hidden /> {t("consent.decline")}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
