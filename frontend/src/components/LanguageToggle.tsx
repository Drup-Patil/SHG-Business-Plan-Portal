import { useTranslation } from "react-i18next";
import { Languages } from "lucide-react";
import { patch } from "@/api/client";
import type { Lang, Me } from "@/api/types";
import { useAuth } from "@/features/auth/AuthContext";
import { cn } from "@/lib/utils";

export function LanguageToggle({ className }: { className?: string }) {
  const { t, i18n } = useTranslation();
  const { me, setMe } = useAuth();
  const next: Lang = i18n.language === "mr" ? "en" : "mr";

  const change = async () => {
    await i18n.changeLanguage(next);
    if (me?.consent_at) {
      try { setMe(await patch<Me>("/me", { language: next })); } catch { /* UI already switched */ }
    }
  };

  return (
    <button type="button" onClick={change} aria-label={t("lang.switch")}
      className={cn("flex min-h-touch items-center gap-2 rounded-2xl bg-white/70 px-3 font-semibold text-ink-soft ring-1 ring-stone-200 backdrop-blur transition hover:bg-white", className)}>
      <Languages className="h-5 w-5 text-brand-700" aria-hidden />
      <span>{t(`lang.${next}`)}</span>
    </button>
  );
}
