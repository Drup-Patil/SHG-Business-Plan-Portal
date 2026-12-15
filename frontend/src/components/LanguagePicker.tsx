import { useTranslation } from "react-i18next";
import { Check } from "lucide-react";
import { cn } from "@/lib/utils";

/** Two big buttons for the language choice (S1, FR-1.4). */
export function LanguagePicker({ compact = false }: { compact?: boolean }) {
  const { t, i18n } = useTranslation();
  return (
    <div className="grid grid-cols-2 gap-2 rounded-2xl bg-stone-100 p-1" role="group" aria-label={t("lang.choose")}>
      {(["mr", "en"] as const).map((l) => {
        const active = i18n.language === l;
        return (
          <button key={l} type="button" onClick={() => i18n.changeLanguage(l)} aria-pressed={active}
            className={cn("flex items-center justify-center gap-2 rounded-xl font-semibold transition",
              compact ? "min-h-touch text-base" : "min-h-[52px] text-lg",
              active ? "bg-white text-brand-800 shadow-sm" : "text-stone-500 hover:text-stone-800")}>
            {active && <Check className="h-5 w-5" aria-hidden />}
            {t(`lang.${l}`)}
          </button>
        );
      })}
    </div>
  );
}
