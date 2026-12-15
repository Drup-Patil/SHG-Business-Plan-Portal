import { Link, useParams, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import {
  ArrowLeft, CalendarDays, Factory, FileCheck2, IndianRupee, Lightbulb, Package, PlayCircle, ShieldAlert,
  ShieldCheck, Tag, Wrench, type LucideIcon,
} from "lucide-react";
import { api } from "@/api/client";
import type { TemplateDetail } from "@/api/types";
import { useAuth } from "@/features/auth/AuthContext";
import { CategoryArt } from "@/components/illustrations/CategoryArt";
import { DifficultyBadge } from "@/components/DifficultyBadge";
import { buttonVariants } from "@/components/ui/button";
import { Card, SectionTitle } from "@/components/ui/card";
import { ErrorBox, Loading } from "@/components/ui/form";
import { formatPaise } from "@/lib/format";
import { loc } from "@/lib/loc";
import { canStartPlan } from "@/lib/permissions";

export function TemplateDetailPage() {
  const { id = "" } = useParams();
  const [sp] = useSearchParams();
  const shg = sp.get("shg");
  const { t, i18n } = useTranslation();
  const L = i18n.language;
  const { me } = useAuth();
  const q = useQuery({ queryKey: ["template", id], queryFn: () => api<TemplateDetail>(`/templates/${id}`) });

  if (q.isPending) return <Loading />;
  if (q.isError) return <ErrorBox error={q.error} />;
  const tp = q.data;
  const d = tp.defaults;
  const unit = loc(d, "unit", L);
  const facts: [LucideIcon, string, string, string][] = [
    [IndianRupee, t("template.investment"), formatPaise(tp.typical_investment), "bg-marigold-100 text-marigold-700"],
    [Factory, t("template.outputPerDay"), `${d.units_per_day} ${unit}`, "bg-brand-100 text-brand-700"],
    [CalendarDays, t("template.workingDays"), String(d.working_days), "bg-sky-100 text-sky-700"],
    [Tag, t("template.marketPrice"), `${formatPaise(d.market_price)} / ${unit}`, "bg-violet-100 text-violet-700"],
  ];
  const start = me && canStartPlan(me) && (
    <Link to={`/plans/new?template=${tp.id}${shg ? `&shg=${shg}` : ""}`} className={buttonVariants({ variant: "accent", size: "lg" })}>
      <PlayCircle className="h-6 w-6" aria-hidden /> {t("template.startPlan")}
    </Link>
  );

  return (
    <div className="space-y-6">
      <Link to={`/templates${shg ? `?shg=${shg}` : ""}`} className="-ml-2 inline-flex min-h-touch items-center gap-1 rounded-xl px-2 font-medium text-brand-800 hover:bg-brand-50">
        <ArrowLeft className="h-5 w-5" aria-hidden /> {t("common.back")}
      </Link>

      <Card className="overflow-hidden md:grid md:grid-cols-[320px_1fr]">
        <CategoryArt category={tp.category} code={tp.code} large className="h-48 md:h-full" />
        <div className="space-y-3 p-6">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-stone-100 px-3 py-0.5 text-sm font-medium text-stone-700">{t(`template.categories.${tp.category}`)}</span>
            <DifficultyBadge level={tp.difficulty} />
          </div>
          <h1 className="font-display text-xl font-bold leading-tight sm:text-2xl">{loc(tp, "name", L)}</h1>
          <p className="text-base text-stone-700">{loc(tp, "description", L)}</p>
          <div className="pt-2">{start}</div>
        </div>
      </Card>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {facts.map(([Icon, k, v, tone]) => (
          <Card key={k} className="p-4">
            <span className={`mb-2 flex h-10 w-10 items-center justify-center rounded-xl ${tone}`}><Icon className="h-5 w-5" aria-hidden /></span>
            <p className="text-sm text-stone-500">{k}</p>
            <p className="font-display text-base font-bold">{v}</p>
          </Card>
        ))}
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="p-5">
          <SectionTitle icon={Wrench} className="mb-3">{t("template.capitalItems")}</SectionTitle>
          <ul className="divide-y divide-stone-100">
            {d.capital_items.map((c, i) => (
              <li key={i} className="flex justify-between gap-3 py-2.5">
                <span>{loc(c, "name", L)}{c.qty !== 1 ? <span className="text-stone-500"> × {c.qty}</span> : null}</span>
                <strong className="whitespace-nowrap">{formatPaise(Math.round(c.qty * c.rate))}</strong>
              </li>
            ))}
          </ul>
          <p className="mt-2 flex justify-between rounded-xl bg-marigold-50 px-3 py-2 font-semibold text-marigold-900">
            <span>{t("template.total")}</span><span>{formatPaise(tp.typical_investment)}</span>
          </p>
        </Card>

        <Card className="p-5">
          <SectionTitle icon={Package} className="mb-3">{t("template.rawMaterials", { unit })}</SectionTitle>
          <ul className="divide-y divide-stone-100">
            {d.raw_materials.map((r, i) => (
              <li key={i} className="flex justify-between gap-3 py-2.5">
                <span>{loc(r, "name", L)} <span className="text-stone-500">· {r.qty_per_unit} {loc(r, "unit", L)}</span></span>
                <span className="whitespace-nowrap">{formatPaise(r.rate)} / {loc(r, "unit", L)}</span>
              </li>
            ))}
          </ul>
        </Card>

        <Card className="p-5">
          <SectionTitle icon={FileCheck2} className="mb-3">{t("template.licences")}</SectionTitle>
          <ul className="space-y-2">
            {tp.licences.map((l, i) => (
              <li key={i} className="flex items-center gap-2"><ShieldCheck className="h-5 w-5 shrink-0 text-brand-600" aria-hidden />
                {loc(l, "name", L)}{l.cost ? <span className="text-stone-500"> ({formatPaise(l.cost)})</span> : null}
              </li>
            ))}
          </ul>
        </Card>

        <Card className="p-5">
          <SectionTitle icon={ShieldAlert} className="mb-3">{t("template.risks")}</SectionTitle>
          <ul className="space-y-3">
            {tp.risks.map((r, i) => (
              <li key={i} className="rounded-xl bg-stone-50 p-3">
                <p className="font-semibold text-stone-800">{loc(r, "risk", L)}</p>
                <p className="mt-1 flex items-start gap-1 text-brand-800"><ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" aria-hidden /> {loc(r, "solution", L)}</p>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      {loc(tp, "market_tips", L) && (
        <Card className="flex items-start gap-4 border-marigold-200 bg-gradient-to-r from-marigold-50 to-white p-5">
          <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-marigold-100 text-marigold-700"><Lightbulb className="h-6 w-6" aria-hidden /></span>
          <div><h2 className="font-display text-lg font-bold">{t("template.marketTips")}</h2><p className="mt-1 text-base">{loc(tp, "market_tips", L)}</p></div>
        </Card>
      )}

      {start && <div className="flex justify-center pb-4">{start}</div>}
    </div>
  );
}
