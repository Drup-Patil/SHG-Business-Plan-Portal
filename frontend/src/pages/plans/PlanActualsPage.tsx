import { useState } from "react";
import { useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import {
  AlertTriangle, Award, CalendarPlus, CheckCircle2, Coins, Lock, MinusCircle, Pencil, Save, Trash2, TrendingDown,
  TrendingUp, Users,
} from "lucide-react";
import {
  Bar, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { api } from "@/api/client";
import type { ActualRow, ActualsOut, PlanOut } from "@/api/types";
import { PageTitle } from "@/components/PageTitle";
import { MoneyInput, NumInput } from "@/components/plans/inputs";
import { Button } from "@/components/ui/button";
import { Card, SectionTitle, StatCard } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/dialog";
import { ErrorBox, Field, inputCls, Loading } from "@/components/ui/form";
import { errorText } from "@/lib/errors";
import { formatPaise } from "@/lib/format";
import { cn } from "@/lib/utils";

const thisMonth = () => new Date().toISOString().slice(0, 7);
const rupee = (v: number) => `₹${new Intl.NumberFormat("en-IN", { notation: "compact", maximumFractionDigits: 1 }).format(v)}`;

/** FR-11: monthly figures after disbursement, plan vs actual, alerts, Lakhpati Didi. */
export function PlanActualsPage() {
  const { id = "" } = useParams();
  const { t } = useTranslation();
  const plan = useQuery({ queryKey: ["plan", id], queryFn: () => api<PlanOut>(`/plans/${id}`) });
  const q = useQuery({ queryKey: ["actuals", id], queryFn: () => api<ActualsOut>(`/plans/${id}/actuals`) });
  const [editing, setEditing] = useState<ActualRow | null>(null);
  const [formKey, setFormKey] = useState(0);

  if (q.isPending || plan.isPending) return <Loading />;
  if (q.isError) return <ErrorBox error={q.error} />;
  if (plan.isError) return <ErrorBox error={plan.error} />;
  const a = q.data;
  const p = plan.data;
  const diff = a.total_actual_profit - a.total_planned_profit;

  return (
    <section className="space-y-5">
      <PageTitle title={t("act.title")} subtitle={`${p.plan_no} · ${p.title}`} back={`/plans/${id}`}>
      </PageTitle>

      {!a.open && (
        <Card className="flex items-start gap-3 p-5">
          <Lock className="mt-0.5 h-6 w-6 shrink-0 text-stone-500" aria-hidden />
          <p className="text-stone-700">{t("act.notOpen")}</p>
        </Card>
      )}

      {a.alert && (
        <div role="alert" className="flex items-start gap-3 rounded-2xl bg-red-50 p-4 text-red-900 ring-1 ring-red-200">
          <AlertTriangle className="mt-0.5 h-6 w-6 shrink-0" aria-hidden />
          <div>
            <p className="font-bold">{t("act.alertTitle")}</p>
            <p className="text-sm">{t("act.alertText", { pct: Math.round(a.alert_profit_pct * 100), months: a.alert_months.join(", ") })}</p>
          </div>
        </div>
      )}

      {a.rows.length > 0 && (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <StatCard icon={CalendarPlus} tone="sky" label={t("act.monthsRecorded")} value={a.rows.length} />
          <StatCard icon={Coins} tone="brand" label={t("act.plannedProfit")} value={formatPaise(a.total_planned_profit)} />
          <StatCard icon={TrendingUp} tone="emerald" label={t("act.actualProfit")} value={formatPaise(a.total_actual_profit)} />
          <StatCard icon={diff < 0 ? TrendingDown : TrendingUp} tone={diff < 0 ? "rose" : "teal"} label={t("act.difference")}
            value={`${diff < 0 ? "−" : "+"}${formatPaise(Math.abs(diff))}`} />
        </div>
      )}

      {a.can_edit && (
        <EntryForm key={formKey} planId={id} plan={p} actuals={a} editing={editing}
          onDone={() => { setEditing(null); setFormKey((k) => k + 1); }} />
      )}

      {a.rows.length > 0 && <ActualChart rows={a.rows} />}
      {a.rows.length > 0 && (
        <MonthTable rows={a.rows} canEdit={a.can_edit} planId={id}
          onEdit={(r) => { setEditing(r); setFormKey((k) => k + 1); window.scrollTo({ top: 0, behavior: "smooth" }); }} />
      )}
      {a.members.length > 0 && <Members a={a} />}
    </section>
  );
}

function EntryForm({ planId, plan, actuals, editing, onDone }: {
  planId: string; plan: PlanOut; actuals: ActualsOut; editing: ActualRow | null; onDone: () => void;
}) {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [month, setMonth] = useState(editing?.month ?? thisMonth());
  const [revenue, setRevenue] = useState(editing?.actual_revenue ?? 0);
  const [expenses, setExpenses] = useState(editing?.actual_expenses ?? 0);
  const [units, setUnits] = useState(editing?.actual_units ?? 0);
  const [own, setOwn] = useState(false); // enter each woman's income by hand
  const [incomes, setIncomes] = useState<Record<string, number>>(editing?.member_incomes ?? {});
  const exists = actuals.rows.some((r) => r.month === month);
  const save = useMutation({
    mutationFn: () => api<ActualsOut>(`/plans/${planId}/actuals/${month}`, {
      method: "PUT",
      body: JSON.stringify({
        units_produced: Math.round(units), revenue, expenses,
        member_incomes: own ? Object.fromEntries(actuals.members.map((m) => [m.shg_member_id, incomes[m.shg_member_id] ?? 0])) : null,
      }),
    }),
    onSuccess: (out) => {
      qc.setQueryData(["actuals", planId], out);
      qc.invalidateQueries({ queryKey: ["plan", planId] });
      qc.invalidateQueries({ queryKey: ["plans"] });
      toast.success(t("act.saved", { month }));
      onDone();
    },
    onError: (e) => toast.error(errorText(e, i18n.language, t)),
  });
  const profit = revenue - expenses;

  return (
    <Card className="space-y-4 p-5">
      <SectionTitle icon={editing ? Pencil : CalendarPlus}>{editing ? t("act.editMonth", { month }) : t("act.addMonth")}</SectionTitle>
      <p className="text-sm text-stone-600">{t("act.formHint")}</p>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label={t("act.month")}>
          <input type="month" className={inputCls} value={month} max={thisMonth()} disabled={!!editing}
            onChange={(e) => e.target.value && setMonth(e.target.value)} />
        </Field>
        <Field label={t("act.units", { unit: plan.data.production[i18n.language === "en" ? "unit_en" : "unit_mr"] })}>
          <NumInput decimals={0} value={units} onChange={setUnits} />
        </Field>
        <Field label={t("act.revenue")}><MoneyInput value={revenue} onChange={setRevenue} /></Field>
        <Field label={t("act.expenses")} hint={t("act.expensesHint")}><MoneyInput value={expenses} onChange={setExpenses} /></Field>
      </div>
      <p className={cn("flex items-center gap-2 rounded-xl p-3 font-semibold",
        profit < 0 ? "bg-red-50 text-red-800" : "bg-emerald-50 text-emerald-800")}>
        {profit < 0 ? <TrendingDown className="h-5 w-5" aria-hidden /> : <TrendingUp className="h-5 w-5" aria-hidden />}
        {profit < 0 ? t("act.lossIs", { amount: formatPaise(-profit) }) : t("act.profitIs", { amount: formatPaise(profit) })}
      </p>
      {actuals.members.length > 0 && (
        <div className="space-y-3">
          <label className="flex min-h-touch cursor-pointer items-center gap-3 rounded-xl bg-stone-50 px-3 font-medium">
            <input type="checkbox" className="h-6 w-6 accent-brand-700" checked={own} onChange={() => setOwn(!own)} />
            {t("act.ownIncomes")}
          </label>
          {!own && <p className="text-sm text-stone-600">{t("act.autoIncomes")}</p>}
          {own && (
            <div className="grid gap-3 sm:grid-cols-2">
              {actuals.members.map((m) => (
                <Field key={m.shg_member_id} label={m.name}>
                  <MoneyInput value={incomes[m.shg_member_id] ?? 0}
                    onChange={(v) => setIncomes((x) => ({ ...x, [m.shg_member_id]: v }))} />
                </Field>
              ))}
            </div>
          )}
        </div>
      )}
      {exists && !editing && <p className="text-sm font-medium text-amber-800">{t("act.willReplace", { month })}</p>}
      <div className="flex flex-wrap gap-2">
        <Button size="lg" disabled={save.isPending || revenue + expenses === 0} onClick={() => save.mutate()}>
          <Save className="h-5 w-5" aria-hidden /> {t("common.save")}
        </Button>
        {editing && <Button variant="outline" size="lg" onClick={onDone}>{t("common.cancel")}</Button>}
      </div>
    </Card>
  );
}

function ActualChart({ rows }: { rows: ActualRow[] }) {
  const { t } = useTranslation();
  const data = rows.map((r) => ({
    month: r.month,
    actual: r.actual_profit / 100,
    planned: r.planned_profit == null ? null : r.planned_profit / 100,
  }));
  return (
    <Card className="p-3">
      <SectionTitle className="mb-2 px-1 text-lg">{t("act.chartTitle")}</SectionTitle>
      <div className="h-72" role="img" aria-label={t("act.chartTitle")}>
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={data} margin={{ left: 0, right: 8, top: 8 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e7e5e4" />
            <XAxis dataKey="month" tick={{ fontSize: 12 }} />
            <YAxis tickFormatter={rupee} width={56} tick={{ fontSize: 12 }} />
            <Tooltip formatter={(v: number) => formatPaise(v * 100)} />
            <Legend />
            <Bar dataKey="actual" name={t("act.actualProfit")} fill="#86c5a0" radius={[3, 3, 0, 0]} />
            <Line dataKey="planned" name={t("act.plannedProfit")} stroke="#c2410c" strokeWidth={3} strokeDasharray="6 4" connectNulls />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}

function MonthTable({ rows, canEdit, planId, onEdit }: {
  rows: ActualRow[]; canEdit: boolean; planId: string; onEdit: (r: ActualRow) => void;
}) {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [removing, setRemoving] = useState<string | null>(null);
  const remove = useMutation({
    mutationFn: (m: string) => api<ActualsOut>(`/plans/${planId}/actuals/${m}`, { method: "DELETE" }),
    onSuccess: (out) => qc.setQueryData(["actuals", planId], out),
    onError: (e) => toast.error(errorText(e, i18n.language, t)),
  });
  return (
    <Card className="overflow-x-auto">
      <table className="w-full min-w-[620px] text-right tabular-nums">
        <thead className="bg-stone-50 text-sm text-stone-600">
          <tr>
            <th className="p-3 text-left">{t("act.month")}</th><th className="p-3">{t("act.revenue")}</th>
            <th className="p-3">{t("act.plannedProfit")}</th><th className="p-3">{t("act.actualProfit")}</th>
            <th className="p-3">{t("act.variance")}</th><th className="p-3 text-left">{t("act.result")}</th>
            {canEdit && <th className="p-3"><span className="sr-only">{t("common.edit")}</span></th>}
          </tr>
        </thead>
        <tbody>
          {[...rows].reverse().map((r) => (
            <tr key={r.month} className={cn("border-t border-stone-100", r.below && "bg-red-50/50")}>
              <td className="p-3 text-left font-semibold">{r.month}</td>
              <td className="p-3">{formatPaise(r.actual_revenue)}</td>
              <td className="p-3">{r.planned_profit == null ? "—" : formatPaise(r.planned_profit)}</td>
              <td className={cn("p-3 font-bold", r.actual_profit < 0 && "text-red-700")}>{formatPaise(r.actual_profit)}</td>
              <td className="p-3">{r.variance == null ? "—" : `${r.variance < 0 ? "−" : "+"}${formatPaise(Math.abs(r.variance))}${r.variance_pct == null ? "" : ` (${r.variance_pct}%)`}`}</td>
              <td className="p-3 text-left text-sm font-semibold">
                {r.planned_profit == null ? (
                  <span className="inline-flex items-center gap-1 text-stone-500"><MinusCircle className="h-4 w-4" aria-hidden /> {t("act.noPlan")}</span>
                ) : r.below ? (
                  <span className="inline-flex items-center gap-1 text-red-700"><AlertTriangle className="h-4 w-4" aria-hidden /> {t("act.below")}</span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-emerald-700"><CheckCircle2 className="h-4 w-4" aria-hidden /> {t("act.onTrack")}</span>
                )}
              </td>
              {canEdit && (
                <td className="whitespace-nowrap p-1">
                  <Button variant="ghost" size="icon" aria-label={t("common.edit")} onClick={() => onEdit(r)}><Pencil className="h-5 w-5" aria-hidden /></Button>
                  <Button variant="ghost" size="icon" aria-label={t("common.delete")} onClick={() => setRemoving(r.month)}><Trash2 className="h-5 w-5 text-red-600" aria-hidden /></Button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
      <ConfirmDialog open={!!removing} onOpenChange={(o) => !o && setRemoving(null)}
        title={t("act.confirmDelete", { month: removing ?? "" })} confirmLabel={t("common.delete")}
        onConfirm={() => removing && remove.mutate(removing)} />
    </Card>
  );
}

function Members({ a }: { a: ActualsOut }) {
  const { t } = useTranslation();
  return (
    <Card className="p-5">
      <SectionTitle icon={Users} className="mb-1">{t("act.womenIncome")}</SectionTitle>
      <p className="mb-3 text-sm text-stone-600">{t("act.womenHint", { months: a.window_months, amount: formatPaise(a.lakhpati_income) })}</p>
      <ul className="space-y-3">
        {a.members.map((m) => {
          const pct = Math.min(100, Math.round((m.last_window_income / a.lakhpati_income) * 100));
          return (
            <li key={m.shg_member_id} className="rounded-xl p-3 ring-1 ring-stone-100">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <strong>{m.name}</strong>
                {m.lakhpati ? (
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-saffron-grad px-3 py-1 text-sm font-bold text-white">
                    <Award className="h-4 w-4" aria-hidden /> {t("act.lakhpati")}
                  </span>
                ) : (
                  <span className="text-sm text-stone-500">{t("act.progress", { pct })}</span>
                )}
              </div>
              <div className="mt-2 h-2.5 overflow-hidden rounded-full bg-stone-100" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
                <div className={cn("h-full rounded-full", m.lakhpati ? "bg-saffron-grad" : "bg-brand-grad")} style={{ width: `${pct}%` }} />
              </div>
              <p className="mt-1 text-sm text-stone-600">
                {t("act.incomeLine", { amount: formatPaise(m.last_window_income), count: m.months_recorded })}
                {m.planned_monthly != null && ` · ${t("act.plannedMonthly", { amount: formatPaise(m.planned_monthly) })}`}
              </p>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}
