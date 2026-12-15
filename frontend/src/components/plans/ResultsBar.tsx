import { useTranslation } from "react-i18next";
import { Check, CloudOff, Loader2, Scale, TrendingUp, Wallet } from "lucide-react";
import type { CalcOut } from "@/api/types";
import { Card } from "@/components/ui/card";
import { formatPaise } from "@/lib/format";
import { cn } from "@/lib/utils";
import { ViabilityBadge } from "./ViabilityBadge";
import { Messages } from "./steps";

export type SaveState = "idle" | "saving" | "saved" | "error";

/** Live results: a bar above the bottom nav on phones, a sticky side panel on desktop. */
export function ResultsBar({ live, save, unit }: { live: CalcOut | null; save: SaveState; unit: string }) {
  const { t } = useTranslation();
  const r = live?.results;
  const figures = r ? [
    { icon: Wallet, label: t("plan.r.investment"), value: formatPaise(r.total_project_cost) },
    { icon: TrendingUp, label: t("plan.r.monthlyProfit"), value: formatPaise(r.avg_monthly_net_profit), bad: r.avg_monthly_net_profit < 0 },
    { icon: Scale, label: t("plan.r.breakevenShort"), value: r.breakeven_units_per_month == null ? "—" : `${r.breakeven_units_per_month} ${unit}` },
  ] : [];
  const saveInfo = {
    idle: null,
    saving: <><Loader2 className="h-4 w-4 animate-spin" aria-hidden /> {t("plan.saving")}</>,
    saved: <><Check className="h-4 w-4" aria-hidden /> {t("common.saved")}</>,
    error: <><CloudOff className="h-4 w-4" aria-hidden /> {t("plan.saveFailed")}</>,
  }[save];

  return (
    <aside aria-live="polite" className="fixed inset-x-0 bottom-[64px] z-30 md:bottom-0 lg:sticky lg:top-24 lg:z-auto lg:self-start">
      <Card className="rounded-b-none border-x-0 border-b-0 bg-white/95 p-3 shadow-[0_-8px_24px_-12px_rgba(0,0,0,0.25)] backdrop-blur lg:rounded-4xl lg:border lg:p-5 lg:shadow-lift">
        <div className="flex items-center justify-between gap-2 lg:mb-4">
          <h2 className="hidden font-display text-lg font-bold lg:block">{t("plan.resultsTitle")}</h2>
          {live && <ViabilityBadge level={live.viability.level} />}
          <span className={cn("flex items-center gap-1 text-xs font-medium", save === "error" ? "text-red-700" : "text-stone-500")}>{saveInfo}</span>
        </div>
        <dl className="mt-2 grid grid-cols-3 gap-2 lg:mt-0 lg:grid-cols-1 lg:gap-3">
          {figures.map((f) => (
            <div key={f.label} className="rounded-xl bg-stone-50 px-2 py-1.5 text-center lg:flex lg:items-center lg:gap-3 lg:p-3 lg:text-left">
              <f.icon className="mx-auto hidden h-6 w-6 text-brand-700 lg:mx-0 lg:block" aria-hidden />
              <div>
                <dt className="truncate text-[11px] leading-tight text-stone-600 lg:text-sm">{f.label}</dt>
                <dd className={cn("text-sm font-bold tabular-nums sm:text-base lg:text-xl", f.bad && "text-red-700")}>{f.value}</dd>
              </div>
            </div>
          ))}
        </dl>
        {live && live.viability.reasons.length > 0 && (
          <div className="mt-4 hidden space-y-3 lg:block">
            <Messages items={live.viability.reasons} tone="reason" />
            <Messages items={live.viability.suggestions} tone="suggestion" />
          </div>
        )}
      </Card>
    </aside>
  );
}
