import { useDeferredValue, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { FileText, Plus, Search, SearchX, TrendingUp, Wallet } from "lucide-react";
import { api } from "@/api/client";
import type { Page, PlanCard, PlanStatus, Viability } from "@/api/types";
import { useAuth } from "@/features/auth/AuthContext";
import { PageTitle } from "@/components/PageTitle";
import { Pager } from "@/components/Pager";
import { StatusBadge, ViabilityBadge } from "@/components/plans/ViabilityBadge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardSkeletons, GoArrow } from "@/components/ui/card";
import { ErrorBox, inputCls } from "@/components/ui/form";
import { formatDate, formatPaise } from "@/lib/format";
import { loc } from "@/lib/loc";
import { canStartPlan } from "@/lib/permissions";
import { cn } from "@/lib/utils";

const SIZE = 20;
export const PLAN_STATUSES: PlanStatus[] = ["draft", "submitted", "returned", "crp_approved", "sent_to_bank",
  "bank_review", "bank_query", "sanctioned", "rejected", "disbursed", "active", "closed"];
const LEVELS: Viability[] = ["green", "yellow", "red"];
/** Work queues (FR-10): CRP review queue and bank branch inbox. */
const QUEUES: Record<"review" | "bank", PlanStatus[]> = {
  review: ["submitted", "crp_approved", "bank_query", "returned"],
  bank: ["sent_to_bank", "bank_review", "bank_query", "sanctioned", "disbursed", "rejected"],
};
const RAIL: Record<Viability | "none", string> = {
  green: "bg-emerald-500", yellow: "bg-amber-400", red: "bg-red-500", none: "bg-stone-200",
};

export function PlanListPage({ queue }: { queue?: "review" | "bank" }) {
  const { t, i18n } = useTranslation();
  const { me } = useAuth();
  const [q, setQ] = useState("");
  const [status, setStatus] = useState<string>(queue ? QUEUES[queue][0] : "");
  const [viability, setViability] = useState("");
  const [page, setPage] = useState(1);
  const dq = useDeferredValue(q);

  const filter = new URLSearchParams();
  if (dq.trim()) filter.set("q", dq.trim());
  if (status) filter.set("status", status);
  if (viability) filter.set("viability", viability);
  const params = new URLSearchParams(filter);
  params.set("page", String(page));
  params.set("size", String(SIZE));
  const plans = useQuery({ queryKey: ["plans", params.toString()], queryFn: () => api<Page<PlanCard>>(`/plans?${params}`) });

  return (
    <section>
      <PageTitle title={queue ? t(`queue.${queue}Title`) : t("plan.listTitle")} subtitle={plans.data ? t("plan.count", { count: plans.data.total }) : undefined}>
        {!queue && me && canStartPlan(me) && (
          <Link to="/templates" className={buttonVariants({ variant: "accent" })}>
            <Plus className="h-5 w-5" aria-hidden /> {t("plan.new")}
          </Link>
        )}
      </PageTitle>

      {queue && (
        <div className="-mx-4 mb-3 overflow-x-auto px-4 pb-1">
          <div role="tablist" className="flex min-w-max gap-1.5">
            {QUEUES[queue].map((s) => (
              <button key={s} role="tab" aria-selected={status === s} onClick={() => { setStatus(s); setPage(1); }}
                className={cn("min-h-touch rounded-full px-4 text-sm font-semibold transition",
                  status === s ? "bg-brand-grad text-white shadow-glow-brand" : "bg-white text-stone-700 ring-1 ring-stone-200 hover:bg-stone-50")}>
                {t(`plan.status.${s}`)}
              </button>
            ))}
          </div>
        </div>
      )}
      <Card className="mb-5 grid gap-3 p-3 sm:grid-cols-[1fr_220px_200px]">
        <label className="relative block">
          <span className="sr-only">{t("common.search")}</span>
          <Search className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-stone-400" aria-hidden />
          <input className={cn(inputCls, "pl-12")} placeholder={t("plan.searchPlaceholder")} value={q}
            onChange={(e) => { setQ(e.target.value); setPage(1); }} />
        </label>
        <select aria-label={t("plan.statusLabel")} className={inputCls} value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
          <option value="">{t("plan.allStatuses")}</option>
          {PLAN_STATUSES.map((s) => <option key={s} value={s}>{t(`plan.status.${s}`)}</option>)}
        </select>
        <select aria-label={t("plan.viabilityLabel")} className={inputCls} value={viability} onChange={(e) => { setViability(e.target.value); setPage(1); }}>
          <option value="">{t("plan.allViability")}</option>
          {LEVELS.map((v) => <option key={v} value={v}>{t(`plan.viability.${v}`)}</option>)}
        </select>
      </Card>

      {plans.isPending ? <CardSkeletons count={4} /> : plans.isError ? <ErrorBox error={plans.error} /> : plans.data.total === 0 ? (
        <Card className="flex flex-col items-center gap-3 p-10 text-center">
          <SearchX className="h-12 w-12 text-stone-400" aria-hidden />
          <p className="text-base text-stone-600">{t("plan.none")}</p>
        </Card>
      ) : (
        <>
          <ul className="grid gap-4 sm:grid-cols-2">
            {plans.data.items.map((p) => (
              <li key={p.id}>
                <Link to={`/plans/${p.id}`} className="group block h-full">
                  <Card interactive className="flex h-full flex-col overflow-hidden">
                    <span className={cn("absolute inset-y-0 left-0 w-1.5", RAIL[p.viability ?? "none"])} aria-hidden />
                    <div className="flex items-start gap-3 p-4 pl-5">
                      <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-brand-700 text-white shadow-md">
                        <FileText className="h-5 w-5" aria-hidden />
                      </span>
                      <div className="min-w-0 flex-1">
                        <h2 className="truncate font-display text-lg font-bold leading-tight">{p.title}</h2>
                        <p className="truncate text-sm text-ink-mute">{p.shg_name} · {loc(p, "gp_name", i18n.language)}</p>
                      </div>
                      <span className="shrink-0 rounded-lg bg-stone-100 px-2 py-0.5 font-mono text-[11px] text-ink-mute">{p.plan_no}</span>
                    </div>
                    <div className="flex flex-wrap gap-1.5 px-5"><StatusBadge status={p.status} /><ViabilityBadge level={p.viability} /></div>
                    <div className="mx-4 mt-4 grid grid-cols-2 divide-x divide-stone-100 rounded-xl bg-stone-50/80 ring-1 ring-stone-100">
                      <span className="flex items-center gap-2 p-3">
                        <Wallet className="h-5 w-5 shrink-0 text-marigold-600" aria-hidden />
                        <span className="min-w-0"><span className="block text-[11px] text-ink-mute">{t("plan.r.investment")}</span><strong className="block truncate tabular-nums">{p.total_project_cost == null ? "—" : formatPaise(p.total_project_cost)}</strong></span>
                      </span>
                      <span className="flex items-center gap-2 p-3">
                        <TrendingUp className="h-5 w-5 shrink-0 text-brand-600" aria-hidden />
                        <span className="min-w-0"><span className="block text-[11px] text-ink-mute">{t("plan.r.monthlyProfit")}</span><strong className={cn("block truncate tabular-nums", (p.avg_monthly_profit ?? 0) < 0 && "text-red-700")}>{p.avg_monthly_profit == null ? "—" : formatPaise(p.avg_monthly_profit)}</strong></span>
                      </span>
                    </div>
                    <div className="mt-auto flex items-center justify-between px-5 py-3">
                      <span className="text-xs text-ink-mute">{t("plan.updated", { date: formatDate(p.updated_at) })}</span>
                      <GoArrow />
                    </div>
                  </Card>
                </Link>
              </li>
            ))}
          </ul>
          <Pager page={page} size={SIZE} total={plans.data.total} onPage={setPage} />
        </>
      )}
    </section>
  );
}
