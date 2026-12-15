import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import {
  AlertTriangle, BarChart3, CalendarClock, Copy, Download, Factory, FileText, HandCoins, Loader2, Landmark, Lightbulb, Pencil, PiggyBank, Scale, ShieldCheck, Tag,
  TrendingUp, Wallet, type LucideIcon,
} from "lucide-react";
import { toast } from "sonner";
import { api, download, post } from "@/api/client";
import type { PlanOut, SchemeMatch } from "@/api/types";
import { SchemeBadge } from "@/components/plans/SchemesPanel";
import { errorText } from "@/lib/errors";
import { useAuth } from "@/features/auth/AuthContext";
import { PageTitle } from "@/components/PageTitle";
import { Messages } from "@/components/plans/steps";
import { Comments, Timeline, Versions, WorkflowActions } from "@/components/plans/Workflow";
import { StatusBadge, VIABILITY_STYLE, ViabilityBadge } from "@/components/plans/ViabilityBadge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, SectionTitle, StatCard } from "@/components/ui/card";
import { ErrorBox, Loading } from "@/components/ui/form";
import { formatPaise } from "@/lib/format";
import { loc } from "@/lib/loc";
import { canStartPlan } from "@/lib/permissions";
import { cn } from "@/lib/utils";

export function PlanSummaryPage() {
  const { id = "", version } = useParams();
  const { t, i18n } = useTranslation();
  const L = i18n.language;
  const { me } = useAuth();
  const navigate = useNavigate();
  const q = useQuery({
    queryKey: version ? ["plan", id, "v", version] : ["plan", id],
    queryFn: () => api<PlanOut>(version ? `/plans/${id}/versions/${version}` : `/plans/${id}`),
  });
  const schemes = useQuery({ queryKey: ["schemes", id, "summary"], queryFn: () => api<SchemeMatch[]>(`/plans/${id}/schemes`) });
  const [pdfBusy, setPdfBusy] = useState<string | null>(null);
  const getPdf = async (p: PlanOut, lang: "mr" | "en", kind: "full" | "summary") => {
    const k = `${lang}-${kind}`;
    setPdfBusy(k);
    try {
      await download(`/plans/${p.id}/pdf?lang=${lang}&kind=${kind}`, `${p.plan_no}_v${p.version_no}_${lang}_${kind}.pdf`);
    } catch (e) {
      toast.error(errorText(e, L, t));
    } finally {
      setPdfBusy(null);
    }
  };
  const copy = useMutation({
    mutationFn: (p: PlanOut) => post<PlanOut>("/plans", { shg_id: p.shg_id, copy_from_plan_id: p.id }),
    onSuccess: (p) => navigate(`/plans/${p.id}/step/details`),
  });

  if (q.isPending) return <Loading />;
  if (q.isError) return <ErrorBox error={q.error} />;
  const p = q.data;
  const r = p.results;
  const v = p.viability_detail;
  const unit = loc(p.data.production, "unit", L);
  const f = p.data.funding;

  const figures: [LucideIcon, string, string][] = [
    [Wallet, t("plan.r.projectCost"), formatPaise(r.total_project_cost)],
    [TrendingUp, t("plan.r.avgProfit"), formatPaise(r.avg_monthly_net_profit)],
    [Factory, t("plan.r.unitsY1"), `${r.units_per_month_y1} ${unit}`],
    [Tag, t("plan.r.priceVsCost"), `${formatPaise(r.selling_price)} / ${formatPaise(r.cost_per_unit)}`],
    [Scale, t("plan.r.breakeven"), r.breakeven_units_per_month == null ? "—" : `${r.breakeven_units_per_month} ${unit}`],
    [CalendarClock, t("plan.r.payback"), r.payback_months == null ? t("plan.never") : t("plan.monthsN", { count: Math.ceil(r.payback_months) })],
    [ShieldCheck, t("plan.r.dscr"), r.avg_dscr == null ? "—" : r.avg_dscr.toFixed(2)],
    [PiggyBank, t("plan.r.perMember"), r.profit_share_per_member == null ? "—" : formatPaise(r.profit_share_per_member)],
  ];
  const finance: [string, number, number | null][] = [
    [t("plan.f.own"), f.own_contribution, null],
    [t("plan.shgLoan"), f.shg_loan.amount, f.shg_loan.amount ? r.emi_shg : null],
    [t("plan.bankLoan"), f.bank_loan.amount, f.bank_loan.amount ? r.emi_bank : null],
    [t("plan.f.subsidy"), f.subsidy, null],
  ];
  const applied = schemes.data?.find((s) => s.applied);
  const eligible = schemes.data?.filter((s) => s.result === "eligible").length ?? 0;
  const pdfs: ["mr" | "en", "full" | "summary", string][] = [
    ["mr", "full", t("pdf.fullMr")], ["en", "full", t("pdf.fullEn")], ["mr", "summary", t("pdf.summaryMr")],
  ];

  return (
    <section className="space-y-5">
      <PageTitle title={p.title} subtitle={`${p.plan_no} · ${p.shg_name} · ${loc(p, "gp_name", L)}`} back="/plans">
        {p.editable && (
          <Link to={`/plans/${p.id}/step/details`} className={buttonVariants({ variant: "primary" })}>
            <Pencil className="h-5 w-5" aria-hidden /> {t("plan.edit")}
          </Link>
        )}
        {me && canStartPlan(me) && !version && (
          <Button variant="outline" disabled={copy.isPending} onClick={() => copy.mutate(p)}>
            <Copy className="h-5 w-5" aria-hidden /> {t("plan.copy")}
          </Button>
        )}
      </PageTitle>
      {copy.isError && <ErrorBox error={copy.error} />}
      {p.current_version_no != null && (
        <p className="flex flex-wrap items-center gap-2 rounded-2xl bg-amber-50 p-4 font-medium text-amber-900 ring-1 ring-amber-200">
          <AlertTriangle className="h-5 w-5 shrink-0" aria-hidden />
          {t("wf.oldVersion", { n: p.version_no, current: p.current_version_no })}
          <Link to={`/plans/${p.id}`} className="font-semibold underline">{t("wf.openCurrent")}</Link>
        </p>
      )}
      {p.current_version_no == null && <WorkflowActions plan={p} />}
      {p.current_version_no == null && ["disbursed", "active", "closed"].includes(p.status) && (
        <Link to={`/plans/${p.id}/actuals`} className={cn(buttonVariants({ variant: "accent", size: "lg" }), "w-full sm:w-auto")}>
          <BarChart3 className="h-5 w-5" aria-hidden /> {t("act.open")}
        </Link>
      )}

      {v && (
        <Card className={cn("space-y-4 p-5 ring-1", VIABILITY_STYLE[v.level].cls)}>
          <div className="flex flex-wrap items-center gap-3">
            <ViabilityBadge level={v.level} large className="bg-white" />
            <StatusBadge status={p.status} />
            <span className="text-sm text-stone-600">{t("plan.versionN", { n: p.version_no })}</span>
          </div>
          <p className="text-base font-semibold">{t(`plan.viabilityText.${v.level}`)}</p>
          <Messages items={v.reasons} tone="reason" />
          {v.suggestions.length > 0 && (
            <div className="space-y-2">
              <SectionTitle icon={Lightbulb} className="text-lg">{t("plan.suggestions")}</SectionTitle>
              <Messages items={v.suggestions} tone="suggestion" />
            </div>
          )}
        </Card>
      )}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {figures.map(([Icon, label, value], i) => (
          <StatCard key={label} icon={Icon} label={label} value={value} tone={(["brand", "emerald", "sky", "saffron", "violet", "teal", "rose", "brand"] as const)[i]} />
        ))}
      </div>

      <Card className="p-5">
        <SectionTitle icon={Landmark} className="mb-3">{t("plan.financeTitle")}</SectionTitle>
        <ul className="divide-y divide-stone-100">
          {finance.map(([label, amount, emi]) => (
            <li key={label} className="flex min-h-touch items-center justify-between gap-3 py-2">
              <span>{label}{emi != null && <span className="block text-sm text-stone-500">{t("plan.emi")}: {formatPaise(emi)} / {t("plan.month")}</span>}</span>
              <strong className="tabular-nums">{formatPaise(amount)}</strong>
            </li>
          ))}
          <li className="flex min-h-touch items-center justify-between py-2 font-bold">
            <span>{t("plan.r.means")}</span><span className="tabular-nums">{formatPaise(r.means_of_finance)}</span>
          </li>
        </ul>
        {r.funding_gap !== 0 && (
          <p className="mt-2 flex items-center gap-2 rounded-xl bg-amber-50 p-3 font-semibold text-amber-900">
            <AlertTriangle className="h-5 w-5 shrink-0" aria-hidden />
            {r.funding_gap > 0 ? t("plan.gapShort", { amount: formatPaise(r.funding_gap) }) : t("plan.gapExtra", { amount: formatPaise(-r.funding_gap) })}
          </p>
        )}
      </Card>

      <Card className="p-5">
        <SectionTitle icon={HandCoins} className="mb-2">{t("scheme.title")}</SectionTitle>
        {applied ? (
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-semibold">{L === "en" ? applied.name_en : applied.name_mr}</span>
            <SchemeBadge result={applied.result} />
          </div>
        ) : (
          <p className="text-stone-600">{t("scheme.noneApplied")}</p>
        )}
        {schemes.data && <p className="mt-1 text-sm text-stone-500">{t("scheme.eligibleN", { count: eligible })}</p>}
        {p.editable && (
          <Link to={`/plans/${p.id}/step/funding`} className={cn(buttonVariants({ variant: "outline" }), "mt-3")}>
            {t("scheme.see")}
          </Link>
        )}
      </Card>

      {!version && <Card className="p-5">
        <SectionTitle icon={FileText} className="mb-1">{t("pdf.title")}</SectionTitle>
        <p className="mb-3 text-sm text-stone-600">{t(["draft", "submitted", "returned"].includes(p.status) ? "pdf.draftHint" : "pdf.hint")}</p>
        <div className="grid gap-2 sm:grid-cols-3">
          {pdfs.map(([lang, kind, label]) => {
            const busy = pdfBusy === `${lang}-${kind}`;
            return (
              <Button key={label} variant={kind === "summary" ? "accent" : "outline"} disabled={!!pdfBusy} onClick={() => getPdf(p, lang, kind)}>
                {busy ? <Loader2 className="h-5 w-5 animate-spin" aria-hidden /> : <Download className="h-5 w-5" aria-hidden />} {label}
              </Button>
            );
          })}
        </div>
      </Card>}
      {!version && (
        <div className="grid gap-5 lg:grid-cols-2">
          <Timeline planId={p.id} />
          <div className="space-y-5">
            <Comments plan={p} />
            <Versions planId={p.id} />
          </div>
        </div>
      )}
    </section>
  );
}
