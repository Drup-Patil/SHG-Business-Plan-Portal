import type { ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import {
  AlertTriangle, BadgeCheck, CheckCircle2, Clock, Coins, FileWarning, Lightbulb, Plus, Sparkles, Trash2, Users,
  Wand2, XCircle,
} from "lucide-react";
import {
  Bar, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { api } from "@/api/client";
import {
  BUYERS, type ApplicantType, type CalcOut, type CapitalKind, type FixedKey, type LicenceStatus, type Loan,
  type Member, type Page, type PlanData, type PlanOut, type UnitStatus, type ViabilityItem,
} from "@/api/types";
import { Avatar } from "@/components/Avatar";
import { Button } from "@/components/ui/button";
import { Card, SectionTitle } from "@/components/ui/card";
import { Field, inputCls } from "@/components/ui/form";
import { formatPaise } from "@/lib/format";
import { loc } from "@/lib/loc";
import { cn } from "@/lib/utils";
import { MoneyInput, NumInput, PctInput } from "./inputs";
import { SchemesPanel } from "./SchemesPanel";

export type StepProps = {
  data: PlanData;
  update: <K extends keyof PlanData>(key: K, value: PlanData[K]) => void;
  live: CalcOut | null;
  shgId: string;
  planId: string;
  /** Saves pending edits now; resolves false if saving failed. */
  flush: () => Promise<boolean>;
  /** Takes a plan the server changed (e.g. scheme applied) as the new local state. */
  replace: (p: PlanOut) => void;
};

const CAPITAL_KINDS: CapitalKind[] = ["machinery", "setup", "licence", "other"];
const FIXED_KEYS: FixedKey[] = ["electricity", "rent", "wages", "transport", "maintenance", "other"];

// ---------- small shared pieces ----------
function useLang() {
  const { t, i18n } = useTranslation();
  const L = i18n.language === "en" ? "en" : "mr";
  return { t, L, other: L === "en" ? "mr" : "en" } as const;
}

/** Edits the current-language name; keeps the other language in step while it matched. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
function setBi<T extends Record<string, any>>(obj: T, field: string, L: string, other: string, v: string): T {
  const cur = obj[`${field}_${L}`];
  return { ...obj, [`${field}_${L}`]: v, ...(obj[`${field}_${other}`] === cur ? { [`${field}_${other}`]: v } : {}) };
}

function RowCard({ children, onDelete, n }: { children: ReactNode; onDelete: () => void; n: number }) {
  const { t } = useTranslation();
  return (
    <Card className="relative space-y-3 p-4">
      <div className="flex items-center justify-between">
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-50 font-bold text-brand-800">{n}</span>
        <Button type="button" variant="danger" size="md" onClick={onDelete} aria-label={t("common.delete")}>
          <Trash2 className="h-5 w-5" aria-hidden /> {t("common.delete")}
        </Button>
      </div>
      {children}
    </Card>
  );
}

function AddButton({ onClick, label }: { onClick: () => void; label: string }) {
  return (
    <Button type="button" variant="outline" className="w-full border-dashed border-brand-300 text-brand-800" onClick={onClick}>
      <Plus className="h-5 w-5" aria-hidden /> {label}
    </Button>
  );
}

function TotalLine({ label, value, big }: { label: string; value: string; big?: boolean }) {
  return (
    <div className={cn("flex items-center justify-between rounded-2xl px-4 py-3", big ? "bg-brand-800 text-white" : "bg-brand-50 text-brand-900")}>
      <span className="font-semibold">{label}</span>
      <strong className={cn("tabular-nums", big ? "text-xl" : "text-lg")}>{value}</strong>
    </div>
  );
}

export function Messages({ items, tone }: { items: ViabilityItem[]; tone: "reason" | "suggestion" }) {
  const { L } = useLang();
  if (!items.length) return null;
  return (
    <ul className="space-y-2">
      {items.map((x) => (
        <li key={x.code} className={cn("flex items-start gap-2 rounded-xl p-3 font-medium",
          tone === "suggestion" ? "bg-sky-50 text-sky-900" : "bg-amber-50 text-amber-900")}>
          {tone === "suggestion"
            ? <Sparkles className="mt-0.5 h-5 w-5 shrink-0" aria-hidden />
            : <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden />}
          {L === "en" ? x.message_en : x.message_mr}
        </li>
      ))}
    </ul>
  );
}

const grid2 = "grid gap-3 sm:grid-cols-2";
const APPLICANTS: ApplicantType[] = ["shg", "individual_woman", "group"];
const UNITS: UnitStatus[] = ["new", "existing"];

// ---------- 1. Details ----------
export function StepDetails({ data, update, shgId }: StepProps) {
  const { t } = useLang();
  const d = data.details;
  const set = (patch: Partial<typeof d>) => update("details", { ...d, ...patch });
  const members = useQuery({ queryKey: ["members", shgId], queryFn: () => api<Page<Member>>(`/shgs/${shgId}/members?size=100`) });
  const chosen = new Map(d.members.map((m) => [m.shg_member_id, m]));
  const toggle = (id: string) => set({
    members: chosen.has(id) ? d.members.filter((m) => m.shg_member_id !== id)
      : [...d.members, { shg_member_id: id, role_in_business: null, monthly_wage: 0 }],
  });
  const setMember = (id: string, patch: object) =>
    set({ members: d.members.map((m) => (m.shg_member_id === id ? { ...m, ...patch } : m)) });

  return (
    <div className="space-y-4">
      <Field label={t("plan.f.title")}>
        <input className={inputCls} value={d.title} onChange={(e) => set({ title: e.target.value })} />
      </Field>
      <Field label={t("plan.f.products")} hint={t("plan.f.productsHint")}>
        <input className={inputCls} value={d.products ?? ""} onChange={(e) => set({ products: e.target.value || null })} />
      </Field>
      <Field label={t("plan.f.place")}>
        <input className={inputCls} value={d.place ?? ""} onChange={(e) => set({ place: e.target.value || null })} />
      </Field>
      <Field label={t("plan.f.startMonth")}>
        <input type="month" className={inputCls} value={d.start_month} onChange={(e) => e.target.value && set({ start_month: e.target.value })} />
      </Field>
      <div className={grid2}>
        <Field label={t("plan.f.applicantType")} hint={t("plan.f.applicantHint")}>
          <select className={inputCls} value={d.applicant_type ?? "shg"} onChange={(e) => set({ applicant_type: e.target.value as ApplicantType })}>
            {APPLICANTS.map((a) => <option key={a} value={a}>{t(`plan.applicant.${a}`)}</option>)}
          </select>
        </Field>
        <Field label={t("plan.f.unitStatus")}>
          <select className={inputCls} value={d.unit_status ?? "new"} onChange={(e) => set({ unit_status: e.target.value as UnitStatus })}>
            {UNITS.map((u) => <option key={u} value={u}>{t(`plan.unit.${u}`)}</option>)}
          </select>
        </Field>
      </div>

      <SectionTitle icon={Users} className="pt-2">{t("plan.f.members")}</SectionTitle>
      <p className="text-stone-600">{t("plan.f.membersHint")}</p>
      <ul className="space-y-3">
        {members.data?.items.map((m) => {
          const pm = chosen.get(m.id);
          return (
            <li key={m.id}>
              <Card className={cn("p-3 transition", pm && "ring-2 ring-brand-500")}>
                <label className="flex min-h-touch cursor-pointer items-center gap-3">
                  <input type="checkbox" className="h-6 w-6 accent-brand-700" checked={!!pm} onChange={() => toggle(m.id)} />
                  <Avatar name={m.name} className="h-10 w-10" />
                  <span className="flex-1 font-semibold">{m.name}</span>
                  {pm && <CheckCircle2 className="h-6 w-6 text-brand-700" aria-hidden />}
                </label>
                {pm && (
                  <div className={cn(grid2, "mt-3")}>
                    <Field label={t("plan.f.workRole")}>
                      <input className={inputCls} value={pm.role_in_business ?? ""}
                        onChange={(e) => setMember(m.id, { role_in_business: e.target.value || null })} />
                    </Field>
                    <Field label={t("plan.f.wage")} hint={t("plan.f.wageHint")}>
                      <MoneyInput value={pm.monthly_wage} onChange={(v) => setMember(m.id, { monthly_wage: v })} />
                    </Field>
                  </div>
                )}
              </Card>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

// ---------- 2. Capital ----------
export function StepCapital({ data, update, live }: StepProps) {
  const { t, L, other } = useLang();
  const items = data.capital.items;
  const set = (i: number, it: (typeof items)[number]) => update("capital", { items: items.map((x, j) => (j === i ? it : x)) });
  return (
    <div className="space-y-3">
      <p className="text-stone-600">{t("plan.hint.capital")}</p>
      {items.map((it, i) => (
        <RowCard key={i} n={i + 1} onDelete={() => update("capital", { items: items.filter((_, j) => j !== i) })}>
          <Field label={t("plan.f.itemName")}>
            <input className={inputCls} value={loc(it, "name", L)} onChange={(e) => set(i, setBi(it, "name", L, other, e.target.value))} />
          </Field>
          <Field label={t("plan.f.kind")}>
            <select className={inputCls} value={it.kind} onChange={(e) => set(i, { ...it, kind: e.target.value as CapitalKind })}>
              {CAPITAL_KINDS.map((k) => <option key={k} value={k}>{t(`plan.kind.${k}`)}</option>)}
            </select>
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label={t("plan.f.qty")}><NumInput value={it.qty} onChange={(v) => set(i, { ...it, qty: v })} /></Field>
            <Field label={t("plan.f.rate")}><MoneyInput value={it.rate} onChange={(v) => set(i, { ...it, rate: v })} /></Field>
          </div>
          <p className="text-right text-stone-700">{t("plan.lineTotal")}: <strong className="tabular-nums">{formatPaise(Math.round(it.qty * it.rate))}</strong></p>
        </RowCard>
      ))}
      <AddButton label={t("plan.addItem")} onClick={() => update("capital", {
        items: [...items, { name_mr: "", name_en: "", kind: "machinery", qty: 1, rate: 0 }],
      })} />
      {live && <TotalLine big label={t("plan.r.capital")} value={formatPaise(live.results.total_capital_cost)} />}
    </div>
  );
}

// ---------- 3. Running costs ----------
export function StepRunning({ data, update, live }: StepProps) {
  const { t, L, other } = useLang();
  const r = data.running;
  const unit = loc(data.production, "unit", L);
  const set = (patch: Partial<typeof r>) => update("running", { ...r, ...patch });
  return (
    <div className="space-y-4">
      <SectionTitle icon={Coins}>{t("plan.rawTitle", { unit })}</SectionTitle>
      {r.raw_materials.map((m, i) => {
        const put = (x: typeof m) => set({ raw_materials: r.raw_materials.map((y, j) => (j === i ? x : y)) });
        return (
          <RowCard key={i} n={i + 1} onDelete={() => set({ raw_materials: r.raw_materials.filter((_, j) => j !== i) })}>
            <div className={grid2}>
              <Field label={t("plan.f.material")}>
                <input className={inputCls} value={loc(m, "name", L)} onChange={(e) => put(setBi(m, "name", L, other, e.target.value))} />
              </Field>
              <Field label={t("plan.f.matUnit")}>
                <input className={inputCls} value={loc(m, "unit", L)} onChange={(e) => put(setBi(m, "unit", L, other, e.target.value))} />
              </Field>
              <Field label={t("plan.f.qtyPerUnit", { unit })}>
                <NumInput decimals={4} value={m.qty_per_unit} onChange={(v) => put({ ...m, qty_per_unit: v })} />
              </Field>
              <Field label={t("plan.f.ratePer", { unit: loc(m, "unit", L) })}>
                <MoneyInput value={m.rate} onChange={(v) => put({ ...m, rate: v })} />
              </Field>
            </div>
            <p className="text-right text-stone-700">{t("plan.perUnitCost", { unit })}: <strong>{formatPaise(Math.round(m.qty_per_unit * m.rate))}</strong></p>
          </RowCard>
        );
      })}
      <AddButton label={t("plan.addMaterial")} onClick={() => set({
        raw_materials: [...r.raw_materials, { name_mr: "", name_en: "", unit_mr: "किलो", unit_en: "kg", qty_per_unit: 0, rate: 0 }],
      })} />
      <Field label={t("plan.f.packaging", { unit })}>
        <MoneyInput value={r.packaging_per_unit} onChange={(v) => set({ packaging_per_unit: v })} />
      </Field>
      {live && <TotalLine label={t("plan.r.variablePerUnit", { unit })} value={formatPaise(live.results.variable_cost_per_unit)} />}

      <SectionTitle icon={Coins} className="pt-4">{t("plan.fixedTitle")}</SectionTitle>
      {r.fixed_costs.map((f, i) => {
        const put = (x: typeof f) => set({ fixed_costs: r.fixed_costs.map((y, j) => (j === i ? x : y)) });
        return (
          <RowCard key={i} n={i + 1} onDelete={() => set({ fixed_costs: r.fixed_costs.filter((_, j) => j !== i) })}>
            <div className={grid2}>
              <Field label={t("plan.f.costType")}>
                <select className={inputCls} value={f.key} onChange={(e) => {
                  const key = e.target.value as FixedKey;
                  put({ ...f, key, name_mr: t(`plan.fixed.${key}`, { lng: "mr" }), name_en: t(`plan.fixed.${key}`, { lng: "en" }) });
                }}>
                  {FIXED_KEYS.map((k) => <option key={k} value={k}>{t(`plan.fixed.${k}`)}</option>)}
                </select>
              </Field>
              <Field label={t("plan.f.monthly")}><MoneyInput value={f.monthly} onChange={(v) => put({ ...f, monthly: v })} /></Field>
            </div>
          </RowCard>
        );
      })}
      <AddButton label={t("plan.addFixed")} onClick={() => set({
        fixed_costs: [...r.fixed_costs, { key: "other", name_mr: t("plan.fixed.other", { lng: "mr" }), name_en: t("plan.fixed.other", { lng: "en" }), monthly: 0 }],
      })} />
      {live && <TotalLine big label={t("plan.r.fixedMonthly")} value={formatPaise(live.results.fixed_monthly_costs)} />}
      {live && live.results.member_wages > 0 && <p className="text-sm text-stone-600">{t("plan.wagesIncluded", { amount: formatPaise(live.results.member_wages) })}</p>}
    </div>
  );
}

// ---------- 4. Production & pricing ----------
export function StepProduction({ data, update, live }: StepProps) {
  const { t, L, other } = useLang();
  const p = data.production;
  const set = (patch: Partial<typeof p>) => update("production", { ...p, ...patch });
  const unit = loc(p, "unit", L);
  const months = Array.from({ length: 12 }, (_, i) =>
    new Intl.DateTimeFormat(L === "en" ? "en-IN" : "mr-IN", { month: "short" }).format(new Date(2027, i, 1)));
  const priceWarnings = live?.viability.reasons.filter((x) => x.code.startsWith("price_")) ?? [];
  const res = live?.results;

  return (
    <div className="space-y-4">
      <div className={grid2}>
        <Field label={t("plan.f.unit")}>
          <input className={inputCls} value={unit} onChange={(e) => set(setBi(p, "unit", L, other, e.target.value))} />
        </Field>
        <Field label={t("plan.f.perDay", { unit })}><NumInput value={p.units_per_day} onChange={(v) => set({ units_per_day: v })} /></Field>
        <Field label={t("plan.f.days")}><NumInput decimals={0} value={p.working_days} onChange={(v) => set({ working_days: Math.round(v) })} /></Field>
        <Field label={t("plan.f.wcMonths")}>
          <select className={inputCls} value={p.working_capital_months} onChange={(e) => set({ working_capital_months: Number(e.target.value) })}>
            {[1, 2, 3].map((n) => <option key={n} value={n}>{t("plan.monthsN", { count: n })}</option>)}
          </select>
        </Field>
      </div>

      <Card className="space-y-3 p-4">
        <SectionTitle>{t("plan.f.utilisation")}</SectionTitle>
        <p className="text-sm text-stone-600">{t("plan.hint.utilisation")}</p>
        <div className="grid grid-cols-3 gap-2">
          {p.capacity_utilisation.map((u, i) => (
            <Field key={i} label={t("plan.yearN", { n: i + 1 })}>
              <PctInput value={u} onChange={(v) => set({ capacity_utilisation: p.capacity_utilisation.map((x, j) => (j === i ? Math.min(v, 1) : x)) })} />
            </Field>
          ))}
        </div>
        {res && <p className="font-medium text-brand-900">{t("plan.unitsMonthY1", { n: res.units_per_month_y1, unit })}</p>}
      </Card>

      <details className="rounded-2xl border border-stone-200 bg-white p-4">
        <summary className="min-h-touch cursor-pointer content-center font-semibold">{t("plan.f.seasonal")}</summary>
        <p className="mb-3 text-sm text-stone-600">{t("plan.hint.seasonal")}</p>
        <div className="grid grid-cols-3 gap-2 sm:grid-cols-4">
          {p.seasonal_factors.map((f, i) => (
            <Field key={i} label={months[i]}>
              <PctInput value={f} onChange={(v) => set({ seasonal_factors: p.seasonal_factors.map((x, j) => (j === i ? v : x)) })} />
            </Field>
          ))}
        </div>
      </details>

      <Card className="space-y-3 p-4">
        <SectionTitle icon={Coins}>{t("plan.priceTitle")}</SectionTitle>
        <div className={grid2}>
          <Field label={t("plan.f.marketPrice", { unit })}><MoneyInput value={p.market_price} onChange={(v) => set({ market_price: v })} /></Field>
          <Field label={t("plan.f.margin")}><PctInput value={p.target_margin} onChange={(v) => set({ target_margin: v })} /></Field>
        </div>
        {res && (
          <div className="grid grid-cols-2 gap-2 text-center">
            <div className="rounded-xl bg-stone-50 p-3"><span className="block text-sm text-stone-600">{t("plan.r.costPerUnit", { unit })}</span><strong className="text-xl">{formatPaise(res.cost_per_unit)}</strong></div>
            <div className="rounded-xl bg-marigold-50 p-3"><span className="block text-sm text-stone-600">{t("plan.r.suggested")}</span><strong className="text-xl text-marigold-700">{formatPaise(res.suggested_price)}</strong></div>
          </div>
        )}
        {res && res.suggested_price !== p.selling_price && (
          <Button type="button" variant="accent" className="w-full" onClick={() => set({ selling_price: res.suggested_price })}>
            <Wand2 className="h-5 w-5" aria-hidden /> {t("plan.useSuggested", { price: formatPaise(res.suggested_price) })}
          </Button>
        )}
        <Field label={t("plan.f.sellingPrice", { unit })}><MoneyInput value={p.selling_price} onChange={(v) => set({ selling_price: v })} /></Field>
        {priceWarnings.length ? <Messages items={priceWarnings} tone="reason" /> : res && (
          <p className="flex items-center gap-2 rounded-xl bg-emerald-50 p-3 font-medium text-emerald-800"><CheckCircle2 className="h-5 w-5" aria-hidden /> {t("plan.priceOk")}</p>
        )}
      </Card>
    </div>
  );
}

// ---------- 5. Sales & profit ----------
export function StepSales({ live }: StepProps) {
  const { t } = useLang();
  if (!live) return null;
  const r = live.results;
  const rows = r.months.map((m) => ({
    name: m.month, ym: m.ym,
    revenue: m.revenue / 100, cost: (m.running_cost + m.interest) / 100, profit: m.net_profit / 100,
  }));
  const rupee = (v: number) => `₹${new Intl.NumberFormat("en-IN", { notation: "compact", maximumFractionDigits: 1 }).format(v)}`;
  const facts: [string, string][] = [
    [t("plan.r.avgProfit"), formatPaise(r.avg_monthly_net_profit)],
    [t("plan.r.breakeven"), r.breakeven_units_per_month == null ? "—" : t("plan.unitsPerMonth", { n: r.breakeven_units_per_month })],
    [t("plan.r.payback"), r.payback_months == null ? t("plan.never") : t("plan.monthsN", { count: Math.ceil(r.payback_months) })],
    [t("plan.r.perMember"), r.profit_share_per_member == null ? "—" : formatPaise(r.profit_share_per_member)],
  ];
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-2">
        {facts.map(([k, v]) => (
          <Card key={k} className="p-3 text-center"><span className="block text-sm text-stone-600">{k}</span><strong className="text-xl tabular-nums">{v}</strong></Card>
        ))}
      </div>
      <Card className="p-3">
        <SectionTitle className="mb-2 px-1 text-lg">{t("plan.chartTitle")}</SectionTitle>
        <div className="h-72" role="img" aria-label={t("plan.chartTitle")}>
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={rows} margin={{ left: 0, right: 8, top: 8 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e7e5e4" />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} interval={5} />
              <YAxis tickFormatter={rupee} width={56} tick={{ fontSize: 12 }} />
              <Tooltip formatter={(v: number) => formatPaise(v * 100)} labelFormatter={(_, p) => p?.[0]?.payload?.ym ?? ""} />
              <Legend />
              <Bar dataKey="revenue" name={t("plan.r.revenue")} fill="#86c5a0" radius={[3, 3, 0, 0]} />
              <Bar dataKey="cost" name={t("plan.r.cost")} fill="#f6c58f" radius={[3, 3, 0, 0]} />
              <Line dataKey="profit" name={t("plan.r.netProfit")} stroke="#14532d" strokeWidth={3} dot={false} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </Card>
      <Card className="overflow-x-auto">
        <table className="w-full min-w-[480px] text-right tabular-nums">
          <thead className="bg-stone-50 text-sm text-stone-600">
            <tr><th className="p-3 text-left">{t("plan.year")}</th><th className="p-3">{t("plan.r.units")}</th><th className="p-3">{t("plan.r.revenue")}</th><th className="p-3">{t("plan.r.cost")}</th><th className="p-3">{t("plan.r.netProfit")}</th></tr>
          </thead>
          <tbody>
            {r.years.map((y) => (
              <tr key={y.year} className="border-t border-stone-100">
                <td className="p-3 text-left font-semibold">{t("plan.yearN", { n: y.year })}</td>
                <td className="p-3">{new Intl.NumberFormat("en-IN").format(y.units)}</td>
                <td className="p-3">{formatPaise(y.revenue)}</td>
                <td className="p-3">{formatPaise(y.running_cost + y.depreciation + y.interest)}</td>
                <td className={cn("p-3 font-bold", y.net_profit < 0 ? "text-red-700" : "text-emerald-800")}>
                  {y.net_profit < 0 && <XCircle className="mr-1 inline h-4 w-4" aria-label={t("plan.loss")} />}{formatPaise(y.net_profit)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
      <p className="text-sm text-stone-600">{t("plan.hint.sales")}</p>
    </div>
  );
}

// ---------- 6. Funding ----------
function LoanCard({ title, loan, onChange, emi }: { title: string; loan: Loan; onChange: (l: Loan) => void; emi?: number }) {
  const { t } = useLang();
  return (
    <Card className="space-y-3 p-4">
      <SectionTitle className="text-lg">{title}</SectionTitle>
      <Field label={t("plan.f.amount")}><MoneyInput value={loan.amount} onChange={(v) => onChange({ ...loan, amount: v })} /></Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label={t("plan.f.rate")}><PctInput value={loan.annual_rate} onChange={(v) => onChange({ ...loan, annual_rate: Math.min(v, 0.5) })} /></Field>
        <Field label={t("plan.f.tenure")}><NumInput decimals={0} value={loan.tenure_months} onChange={(v) => onChange({ ...loan, tenure_months: Math.max(1, Math.round(v)) })} /></Field>
      </div>
      {loan.amount > 0 && emi != null && <p className="rounded-xl bg-sky-50 p-3 font-semibold text-sky-900">{t("plan.emi")}: {formatPaise(emi)} / {t("plan.month")}</p>}
    </Card>
  );
}

export function StepFunding(props: StepProps) {
  return (
    <div className="space-y-6">
      <FundingForm {...props} />
      <SchemesPanel planId={props.planId} data={props.data} flush={props.flush} replace={props.replace} />
    </div>
  );
}

function FundingForm({ data, update, live }: StepProps) {
  const { t } = useLang();
  const f = data.funding;
  const set = (patch: Partial<typeof f>) => update("funding", { ...f, ...patch });
  const r = live?.results;
  const gap = r?.funding_gap ?? 0;
  return (
    <div className="space-y-4">
      {r && <TotalLine big label={t("plan.r.projectCost")} value={formatPaise(r.total_project_cost)} />}
      {r && <p className="text-sm text-stone-600">{t("plan.projectCostSplit", { capital: formatPaise(r.total_capital_cost), wc: formatPaise(r.working_capital) })}</p>}
      <Field label={t("plan.f.own")} hint={t("plan.hint.own")}><MoneyInput value={f.own_contribution} onChange={(v) => set({ own_contribution: v })} /></Field>
      <LoanCard title={t("plan.shgLoan")} loan={f.shg_loan} onChange={(l) => set({ shg_loan: l })} emi={r?.emi_shg} />
      <LoanCard title={t("plan.bankLoan")} loan={f.bank_loan} onChange={(l) => set({ bank_loan: l })} emi={r?.emi_bank} />
      <Field label={t("plan.f.subsidy")} hint={t("plan.hint.subsidy")}>
        <MoneyInput value={f.subsidy} onChange={(v) => set({ subsidy: v })} />
      </Field>
      {r && <TotalLine label={t("plan.r.means")} value={formatPaise(r.means_of_finance)} />}
      {r && (gap === 0 ? (
        <p className="flex items-center gap-2 rounded-xl bg-emerald-50 p-3 font-semibold text-emerald-800"><CheckCircle2 className="h-5 w-5" aria-hidden /> {t("plan.gapNone")}</p>
      ) : (
        <div className="space-y-2 rounded-xl bg-amber-50 p-3 text-amber-900">
          <p className="flex items-center gap-2 font-semibold"><AlertTriangle className="h-5 w-5" aria-hidden />
            {gap > 0 ? t("plan.gapShort", { amount: formatPaise(gap) }) : t("plan.gapExtra", { amount: formatPaise(-gap) })}</p>
          <Button type="button" variant="accent" className="w-full"
            onClick={() => set({ bank_loan: { ...f.bank_loan, amount: Math.max(0, f.bank_loan.amount + gap) } })}>
            <Wand2 className="h-5 w-5" aria-hidden /> {gap > 0 ? t("plan.fillGap") : t("plan.reduceLoan")}
          </Button>
        </div>
      ))}
    </div>
  );
}

// ---------- 7. Market ----------
export function StepMarket({ data, update }: StepProps) {
  const { t } = useLang();
  const m = data.market;
  const set = (patch: Partial<typeof m>) => update("market", { ...m, ...patch });
  const toggle = (b: (typeof BUYERS)[number]) =>
    set({ buyers: m.buyers.includes(b) ? m.buyers.filter((x) => x !== b) : [...m.buyers, b] });
  return (
    <div className="space-y-4">
      {m.tips && (
        <p className="flex items-start gap-2 rounded-2xl bg-sky-50 p-4 font-medium text-sky-900">
          <Lightbulb className="mt-0.5 h-5 w-5 shrink-0" aria-hidden />
          <span><strong className="block">{t("plan.market.tips")}</strong>{m.tips}</span>
        </p>
      )}
      <SectionTitle className="text-lg">{t("plan.market.buyers")}</SectionTitle>
      <p className="text-stone-600">{t("plan.market.buyersHint")}</p>
      <div className="grid gap-2 sm:grid-cols-2">
        {BUYERS.map((b) => {
          const on = m.buyers.includes(b);
          return (
            <label key={b} className={cn("flex min-h-touch cursor-pointer items-center gap-3 rounded-xl px-3 font-medium ring-1 transition",
              on ? "bg-brand-50 text-brand-900 ring-brand-500" : "bg-white ring-stone-200 hover:bg-stone-50")}>
              <input type="checkbox" className="h-6 w-6 accent-brand-700" checked={on} onChange={() => toggle(b)} />
              {t(`plan.buyer.${b}`)}
            </label>
          );
        })}
      </div>
      <Field label={t("plan.market.sellingPlan")} hint={t("plan.market.sellingHint")}>
        <textarea rows={3} className={cn(inputCls, "py-3")} value={m.selling_plan ?? ""}
          onChange={(e) => set({ selling_plan: e.target.value || null })} />
      </Field>
      <Field label={t("plan.market.competition")} hint={t("plan.market.competitionHint")}>
        <textarea rows={3} className={cn(inputCls, "py-3")} value={m.competition ?? ""}
          onChange={(e) => set({ competition: e.target.value || null })} />
      </Field>
    </div>
  );
}

// ---------- 8. Risks ----------
export function StepRisks({ data, update }: StepProps) {
  const { t, L, other } = useLang();
  const items = data.risks.items;
  const setItems = (next: typeof items) => update("risks", { items: next });
  const setAt = (i: number, v: (typeof items)[number]) => setItems(items.map((x, j) => (j === i ? v : x)));
  return (
    <div className="space-y-3">
      <p className="text-stone-600">{t("plan.risk.hint")}</p>
      {items.map((r, i) => (
        <RowCard key={i} n={i + 1} onDelete={() => setItems(items.filter((_, j) => j !== i))}>
          <Field label={t("plan.risk.risk")}>
            <input className={inputCls} value={r[`risk_${L}`]} onChange={(e) => setAt(i, setBi(r, "risk", L, other, e.target.value))} />
          </Field>
          <Field label={t("plan.risk.solution")}>
            <textarea rows={2} className={cn(inputCls, "py-3")} value={r[`solution_${L}`]}
              onChange={(e) => setAt(i, setBi(r, "solution", L, other, e.target.value))} />
          </Field>
          <label className={cn("flex min-h-touch cursor-pointer items-center gap-3 rounded-xl px-3 font-semibold",
            r.checked ? "bg-emerald-50 text-emerald-800" : "bg-stone-50 text-stone-700")}>
            <input type="checkbox" className="h-6 w-6 accent-brand-700" checked={r.checked} onChange={() => setAt(i, { ...r, checked: !r.checked })} />
            {r.checked ? <CheckCircle2 className="h-5 w-5" aria-hidden /> : <Clock className="h-5 w-5" aria-hidden />}
            {t("plan.risk.ready")}
          </label>
        </RowCard>
      ))}
      <AddButton label={t("plan.risk.add")}
        onClick={() => setItems([...items, { risk_mr: "", risk_en: "", solution_mr: "", solution_en: "", checked: false }])} />
      {items.length > 0 && (
        <TotalLine label={t("plan.risk.readyCount")} value={`${items.filter((r) => r.checked).length} / ${items.length}`} />
      )}
    </div>
  );
}

// ---------- 9. Licences ----------
const LIC_STATUS: { key: LicenceStatus; icon: typeof CheckCircle2; cls: string }[] = [
  { key: "needed", icon: FileWarning, cls: "bg-amber-50 text-amber-900 ring-amber-300" },
  { key: "applied", icon: Clock, cls: "bg-sky-50 text-sky-900 ring-sky-300" },
  { key: "have", icon: BadgeCheck, cls: "bg-emerald-50 text-emerald-900 ring-emerald-300" },
];

export function StepLicences({ data, update }: StepProps) {
  const { t, L, other } = useLang();
  const items = data.licences.items;
  const setItems = (next: typeof items) => update("licences", { items: next });
  const setAt = (i: number, v: (typeof items)[number]) => setItems(items.map((x, j) => (j === i ? v : x)));
  return (
    <div className="space-y-3">
      <p className="text-stone-600">{t("plan.lic.hint")}</p>
      {items.map((l, i) => (
        <RowCard key={i} n={i + 1} onDelete={() => setItems(items.filter((_, j) => j !== i))}>
          <Field label={t("plan.lic.name")}>
            <input className={inputCls} value={l[`name_${L}`]} onChange={(e) => setAt(i, setBi(l, "name", L, other, e.target.value))} />
          </Field>
          <div className={grid2}>
            <Field label={t("plan.lic.authority")}>
              <input className={inputCls} value={l.authority ?? ""} onChange={(e) => setAt(i, { ...l, authority: e.target.value || null })} />
            </Field>
            <Field label={t("plan.lic.cost")} hint={t("plan.lic.costHint")}>
              <MoneyInput value={l.cost} onChange={(v) => setAt(i, { ...l, cost: v })} />
            </Field>
          </div>
          <fieldset>
            <legend className="mb-1.5 text-sm font-semibold text-stone-700">{t("plan.lic.status")}</legend>
            <div className="grid grid-cols-3 gap-2">
              {LIC_STATUS.map(({ key, icon: Icon, cls }) => (
                <button key={key} type="button" aria-pressed={l.status === key} onClick={() => setAt(i, { ...l, status: key })}
                  className={cn("flex min-h-touch flex-col items-center justify-center gap-0.5 rounded-xl px-1 py-2 text-sm font-semibold ring-1 transition",
                    l.status === key ? cn(cls, "ring-2") : "bg-white text-stone-600 ring-stone-200 hover:bg-stone-50")}>
                  <Icon className="h-5 w-5" aria-hidden /> {t(`plan.lic.st.${key}`)}
                </button>
              ))}
            </div>
          </fieldset>
        </RowCard>
      ))}
      <AddButton label={t("plan.lic.add")}
        onClick={() => setItems([...items, { name_mr: "", name_en: "", authority: null, cost: 0, status: "needed" }])} />
      {items.length > 0 && (
        <TotalLine label={t("plan.lic.total")} value={formatPaise(items.reduce((a, l) => a + l.cost, 0))} />
      )}
    </div>
  );
}
