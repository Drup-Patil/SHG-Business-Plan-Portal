import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import {
  Award, BadgeCheck, Banknote, BarChart3, CheckCircle2, Factory, FileText, Filter, HandCoins, Landmark, LineChart as LineIcon,
  RotateCcw, Store, Users,
} from "lucide-react";
import {
  Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { api } from "@/api/client";
import type { DashboardOut, Gp, Page, TemplateCard } from "@/api/types";
import { PageTitle } from "@/components/PageTitle";
import { Button } from "@/components/ui/button";
import { Card, CardSkeletons, SectionTitle, StatCard } from "@/components/ui/card";
import { ErrorBox, Field, inputCls } from "@/components/ui/form";
import { formatPaise } from "@/lib/format";
import { loc } from "@/lib/loc";

const rupee = (v: number) => `₹${new Intl.NumberFormat("en-IN", { notation: "compact", maximumFractionDigits: 1 }).format(v)}`;
// Viability colours are always shown with their word in the legend (CLAUDE.md rule 7).
const LEVEL_FILL = { green: "#16a34a", yellow: "#f59e0b", red: "#dc2626" } as const;

/** FR-12.1 - 12.4: officers' dashboard for their own area. */
export function DashboardPage() {
  const { t, i18n } = useTranslation();
  const L = i18n.language;
  const [gp, setGp] = useState("");
  const [tpl, setTpl] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const params = new URLSearchParams();
  if (gp) params.set("gp_id", gp);
  if (tpl) params.set("template_id", tpl);
  if (from) params.set("date_from", from);
  if (to) params.set("date_to", to);
  const qs = params.toString();

  const gps = useQuery({ queryKey: ["gps"], queryFn: () => api<Page<Gp>>("/gps?size=200") });
  const tpls = useQuery({ queryKey: ["templates", "all"], queryFn: () => api<Page<TemplateCard>>("/templates?size=100") });
  const q = useQuery({
    queryKey: ["dashboard", qs],
    queryFn: () => api<DashboardOut>(`/dashboard/summary${qs ? `?${qs}` : ""}`),
    placeholderData: (prev) => prev,
  });
  const reset = () => { setGp(""); setTpl(""); setFrom(""); setTo(""); };

  return (
    <section className="space-y-5">
      <PageTitle title={t("dash.title")} subtitle={t("dash.subtitle")}>
      </PageTitle>

      <Card className="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-[1fr_1fr_160px_160px_auto]">
        <Field label={t("dash.gp")}>
          <select className={inputCls} value={gp} onChange={(e) => setGp(e.target.value)}>
            <option value="">{t("dash.allGps")}</option>
            {gps.data?.items.map((g) => <option key={g.id} value={g.id}>{loc(g, "name", L)}</option>)}
          </select>
        </Field>
        <Field label={t("dash.type")}>
          <select className={inputCls} value={tpl} onChange={(e) => setTpl(e.target.value)}>
            <option value="">{t("dash.allTypes")}</option>
            {tpls.data?.items.map((x) => <option key={x.id} value={x.id}>{loc(x, "name", L)}</option>)}
          </select>
        </Field>
        <Field label={t("dash.from")}><input type="date" className={inputCls} value={from} max={to || undefined} onChange={(e) => setFrom(e.target.value)} /></Field>
        <Field label={t("dash.to")}><input type="date" className={inputCls} value={to} min={from || undefined} onChange={(e) => setTo(e.target.value)} /></Field>
        <div className="flex items-end">
          <Button variant="ghost" className="w-full" disabled={!qs} onClick={reset}>
            <RotateCcw className="h-5 w-5" aria-hidden /> {t("dash.reset")}
          </Button>
        </div>
      </Card>
      {qs && <p className="flex items-center gap-2 text-sm text-stone-600"><Filter className="h-4 w-4" aria-hidden /> {t("dash.filtered")}</p>}

      {q.isPending ? <CardSkeletons count={8} /> : q.isError ? <ErrorBox error={q.error} /> : <Body d={q.data} />}
    </section>
  );
}

function Body({ d }: { d: DashboardOut }) {
  const { t, i18n } = useTranslation();
  const L = i18n.language;
  const c = d.cards;
  const share = c.viable_share == null ? "—" : `${Math.round(c.viable_share * 100)}%`;
  const byGp = d.by_gp.map((g) => ({ name: loc(g, "name", L), green: g.green, yellow: g.yellow, red: g.red }));
  const byType = d.by_type.map((x) => ({ name: x.template_id ? loc(x as { name_mr: string; name_en: string }, "name", L) : t("dash.custom"), plans: x.plans }));
  const income = d.income.map((r) => ({ month: r.month, planned: r.planned_profit / 100, actual: r.actual_profit / 100 }));
  const top = Math.max(1, ...d.funnel.map((f) => f.count));

  return (
    <>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatCard icon={Users} tone="brand" label={t("dash.shgs")} value={c.shgs} />
        <StatCard icon={FileText} tone="sky" label={t("dash.plans")} value={c.plans} hint={t("dash.levels", { g: c.green, y: c.yellow, r: c.red })} />
        <StatCard icon={CheckCircle2} tone="emerald" label={t("dash.viableShare")} value={share} hint={t("dash.viableHint")} />
        <StatCard icon={HandCoins} tone="saffron" label={t("dash.requested")} value={formatPaise(c.requested)} />
        <StatCard icon={BadgeCheck} tone="teal" label={t("dash.sanctioned")} value={formatPaise(c.sanctioned)} />
        <StatCard icon={Banknote} tone="violet" label={t("dash.disbursed")} value={formatPaise(c.disbursed)} />
        <StatCard icon={Store} tone="brand" label={t("dash.active")} value={c.active} />
        <StatCard icon={Award} tone="rose" label={t("dash.lakhpati")} value={c.lakhpati} hint={t("dash.lakhpatiHint", { count: c.women_tracked })} />
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="p-4">
          <SectionTitle icon={Landmark} className="mb-1 text-lg">{t("dash.byGp")}</SectionTitle>
          <div className="h-80" role="img" aria-label={t("dash.byGp")}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={byGp} layout="vertical" margin={{ left: 8, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e7e5e4" />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12 }} />
                <YAxis type="category" dataKey="name" width={96} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                {(["green", "yellow", "red"] as const).map((k) => (
                  <Bar key={k} dataKey={k} stackId="v" name={`${t(`plan.viability.${k}`)}`} fill={LEVEL_FILL[k]} />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-4">
          <SectionTitle icon={Factory} className="mb-1 text-lg">{t("dash.byType")}</SectionTitle>
          {byType.length === 0 ? <p className="p-6 text-center text-stone-500">{t("dash.noData")}</p> : (
            <div className="h-80" role="img" aria-label={t("dash.byType")}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={byType} layout="vertical" margin={{ left: 8, right: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e7e5e4" />
                  <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12 }} />
                  <YAxis type="category" dataKey="name" width={110} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="plans" name={t("dash.plans")} fill="#15803d" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-5">
          <SectionTitle icon={BarChart3} className="mb-3 text-lg">{t("dash.funnel")}</SectionTitle>
          <ol className="space-y-2.5">
            {d.funnel.map((f, i) => (
              <li key={f.status}>
                <div className="mb-1 flex justify-between text-sm">
                  <span className="font-medium">{i + 1}. {t(`plan.status.${f.status}`)}</span>
                  <strong className="tabular-nums">{f.count}</strong>
                </div>
                <div className="h-4 overflow-hidden rounded-full bg-stone-100">
                  <div className="h-full rounded-full bg-brand-grad" style={{ width: `${(f.count / top) * 100}%` }} />
                </div>
              </li>
            ))}
          </ol>
          <p className="mt-3 text-xs text-stone-500">{t("dash.funnelHint")}</p>
        </Card>

        <Card className="p-4">
          <SectionTitle icon={LineIcon} className="mb-1 text-lg">{t("dash.income")}</SectionTitle>
          {income.length === 0 ? <p className="p-6 text-center text-stone-500">{t("dash.noActuals")}</p> : (
            <div className="h-72" role="img" aria-label={t("dash.income")}>
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={income} margin={{ left: 0, right: 12, top: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e7e5e4" />
                  <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                  <YAxis tickFormatter={rupee} width={56} tick={{ fontSize: 12 }} />
                  <Tooltip formatter={(v: number) => formatPaise(v * 100)} />
                  <Legend />
                  <Line dataKey="planned" name={t("act.plannedProfit")} stroke="#c2410c" strokeWidth={3} strokeDasharray="6 4" dot={false} />
                  <Line dataKey="actual" name={t("act.actualProfit")} stroke="#15803d" strokeWidth={3} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
      </div>
    </>
  );
}
