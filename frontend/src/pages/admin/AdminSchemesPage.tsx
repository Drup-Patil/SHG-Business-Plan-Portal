import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { CheckCircle2, FileText, HandCoins, Plus, Save, ScrollText, Trash2, XCircle } from "lucide-react";
import { api, post } from "@/api/client";
import type { AdminScheme } from "@/api/types";
import { PageTitle } from "@/components/PageTitle";
import { MoneyInput, NumInput } from "@/components/plans/inputs";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardSkeletons, GoArrow, SectionTitle } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/dialog";
import { ErrorBox, Field, inputCls, Loading } from "@/components/ui/form";
import { errorText } from "@/lib/errors";
import { formatPaise } from "@/lib/format";
import { loc } from "@/lib/loc";
import { cn } from "@/lib/utils";

/** FR-12.5: government schemes and their eligibility rules. */
export function AdminSchemesPage() {
  const { t, i18n } = useTranslation();
  const q = useQuery({ queryKey: ["admin-schemes"], queryFn: () => api<AdminScheme[]>("/admin/schemes") });
  return (
    <section>
      <PageTitle title={t("admin.schemes")} subtitle={t("adm.schemesHint")} back="/admin">
        <Link to="/admin/schemes/new" className={buttonVariants({ variant: "accent" })}><Plus className="h-5 w-5" aria-hidden /> {t("adm.newScheme")}</Link>
      </PageTitle>
      {q.isPending ? <CardSkeletons count={4} /> : q.isError ? <ErrorBox error={q.error} /> : (
        <ul className="grid gap-3 sm:grid-cols-2">
          {q.data.map((s) => (
            <li key={s.id}>
              <Link to={`/admin/schemes/${s.id}`} className="group block h-full">
                <Card interactive className={cn("flex h-full flex-col gap-2 p-4", !s.is_active && "opacity-70")}>
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <h2 className="font-display text-lg font-bold leading-snug">{loc(s, "name", i18n.language)}</h2>
                      <p className="font-mono text-xs text-stone-500">{s.code}</p>
                    </div>
                    <span className={cn("inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-1 text-xs font-bold",
                      s.is_active ? "bg-emerald-50 text-emerald-800" : "bg-stone-100 text-stone-600")}>
                      {s.is_active ? <CheckCircle2 className="h-3.5 w-3.5" aria-hidden /> : <XCircle className="h-3.5 w-3.5" aria-hidden />}
                      {s.is_active ? t("admin.active") : t("admin.inactive")}
                    </span>
                  </div>
                  <p className="text-sm text-stone-600">
                    {t("adm.subsidyLine", { pct: s.subsidy_pct, cap: s.subsidy_cap == null ? "—" : formatPaise(s.subsidy_cap) })}
                    {" · "}{t("adm.rulesN", { count: Object.keys(s.rules).length })}
                  </p>
                  <GoArrow className="mt-auto self-end" />
                </Card>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

const EMPTY: Omit<AdminScheme, "id" | "updated_at"> = {
  code: "", name_mr: "", name_en: "", description_mr: null, description_en: null, official_url: null, rules: {},
  subsidy_pct: 0, subsidy_cap: null, own_contribution_pct: 0, documents: [], is_active: true,
};
const RULE_HELP = [
  "categories", "categories_maybe", "min_project_cost", "max_project_cost", "max_project_cost_by_category",
  "applicant_types", "new_unit_only", "min_shg_age_months", "repayment_ok", "repayment_maybe", "max_bank_loan",
  "max_shg_loan", "tiers", "subsidy_base", "grant_amount",
];

export function AdminSchemeEditPage() {
  const { id } = useParams();
  const isNew = !id || id === "new";
  const q = useQuery({ queryKey: ["admin-scheme", id], enabled: !isNew, queryFn: () => api<AdminScheme>(`/admin/schemes/${id}`) });
  if (!isNew && q.isPending) return <Loading />;
  if (!isNew && q.isError) return <ErrorBox error={q.error} />;
  return <SchemeForm scheme={isNew ? null : q.data ?? null} />;
}

function SchemeForm({ scheme }: { scheme: AdminScheme | null }) {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [f, setF] = useState(() => {
    if (!scheme) return EMPTY;
    const { id: _id, updated_at: _u, ...rest } = scheme;
    return rest;
  });
  const [rulesText, setRulesText] = useState(JSON.stringify(scheme?.rules ?? {}, null, 2));
  const [removing, setRemoving] = useState(false);
  const set = (patch: Partial<typeof f>) => setF((x) => ({ ...x, ...patch }));
  let rules: Record<string, unknown> | null = null;
  try {
    const parsed = JSON.parse(rulesText || "{}");
    rules = parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : null;
  } catch { rules = null; }
  const onErr = (e: unknown) => toast.error(errorText(e, i18n.language, t));
  const done = () => { qc.invalidateQueries({ queryKey: ["admin-schemes"] }); qc.invalidateQueries({ queryKey: ["schemes"] }); toast.success(t("adm.saved")); navigate("/admin/schemes"); };
  const save = useMutation({
    mutationFn: () => {
      const body = { ...f, rules, official_url: f.official_url || null, documents: f.documents.filter((d) => d.name_mr.trim()) };
      return scheme ? api<AdminScheme>(`/admin/schemes/${scheme.id}`, { method: "PUT", body: JSON.stringify(body) }) : post<AdminScheme>("/admin/schemes", body);
    },
    onSuccess: done, onError: onErr,
  });
  const del = useMutation({ mutationFn: () => api<void>(`/admin/schemes/${scheme!.id}`, { method: "DELETE" }), onSuccess: done, onError: onErr });
  const ok = /^[a-z0-9_]{2,}$/.test(f.code) && f.name_mr.trim().length > 1 && f.name_en.trim().length > 1 && rules !== null
    && (!f.official_url || f.official_url.startsWith("https://"));

  return (
    <section className="space-y-5">
      <PageTitle title={scheme ? t("adm.editScheme") : t("adm.newScheme")} subtitle={scheme?.code} back="/admin/schemes">
        {scheme && <Button variant="danger" onClick={() => setRemoving(true)}><Trash2 className="h-5 w-5" aria-hidden /> {t("common.delete")}</Button>}
      </PageTitle>
      <Card className="space-y-3 p-5">
        <SectionTitle icon={HandCoins}>{t("adm.details")}</SectionTitle>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label={t("admin.code")}><input className={inputCls} value={f.code} onChange={(e) => set({ code: e.target.value.toLowerCase() })} /></Field>
          <Field label={t("adm.officialUrl")} hint="https://…"><input className={inputCls} value={f.official_url ?? ""} onChange={(e) => set({ official_url: e.target.value || null })} /></Field>
          <Field label={t("admin.nameMr")}><input className={inputCls} value={f.name_mr} onChange={(e) => set({ name_mr: e.target.value })} /></Field>
          <Field label={t("adm.nameEn")}><input className={inputCls} value={f.name_en} onChange={(e) => set({ name_en: e.target.value })} /></Field>
          <Field label={t("adm.descMr")}><textarea rows={3} className={cn(inputCls, "py-3")} value={f.description_mr ?? ""} onChange={(e) => set({ description_mr: e.target.value || null })} /></Field>
          <Field label={t("adm.descEn")}><textarea rows={3} className={cn(inputCls, "py-3")} value={f.description_en ?? ""} onChange={(e) => set({ description_en: e.target.value || null })} /></Field>
          <Field label={t("adm.subsidyPct")}><NumInput value={f.subsidy_pct} onChange={(v) => set({ subsidy_pct: Math.min(v, 100) })} /></Field>
          <Field label={t("adm.subsidyCap")} hint={t("adm.blankNoCap")}><MoneyInput value={f.subsidy_cap ?? 0} onChange={(v) => set({ subsidy_cap: v || null })} /></Field>
          <Field label={t("adm.ownPct")}><NumInput value={f.own_contribution_pct} onChange={(v) => set({ own_contribution_pct: Math.min(v, 100) })} /></Field>
        </div>
        <label className="flex min-h-touch cursor-pointer items-center gap-3 rounded-xl bg-stone-50 px-3 font-medium">
          <input type="checkbox" className="h-6 w-6 accent-brand-700" checked={f.is_active} onChange={() => set({ is_active: !f.is_active })} />
          {t("adm.schemeActive")}
        </label>
      </Card>

      <Card className="space-y-3 p-5">
        <SectionTitle icon={ScrollText}>{t("adm.rules")}</SectionTitle>
        <p className="text-sm text-stone-600">{t("adm.rulesHint")}</p>
        <textarea rows={12} spellCheck={false} aria-label={t("adm.rules")} className={cn(inputCls, "py-3 font-mono text-sm", rules === null && "ring-2 ring-red-400")}
          value={rulesText} onChange={(e) => setRulesText(e.target.value)} />
        {rules === null && <p className="flex items-center gap-1 text-sm font-semibold text-red-700"><XCircle className="h-4 w-4" aria-hidden /> {t("adm.rulesBadJson")}</p>}
        <details className="rounded-xl bg-stone-50 p-3 text-sm">
          <summary className="cursor-pointer font-semibold">{t("adm.ruleKeys")}</summary>
          <ul className="mt-2 grid gap-1 sm:grid-cols-2">
            {RULE_HELP.map((k) => <li key={k}><code className="font-mono">{k}</code> — {t(`adm.rule.${k}`)}</li>)}
          </ul>
        </details>
      </Card>

      <Card className="space-y-3 p-5">
        <SectionTitle icon={FileText}>{t("adm.documents")}</SectionTitle>
        {f.documents.map((d, i) => (
          <div key={i} className="grid gap-2 sm:grid-cols-[1fr_1fr_auto]">
            <input aria-label={t("admin.nameMr")} className={inputCls} placeholder={t("admin.nameMr")} value={d.name_mr}
              onChange={(e) => set({ documents: f.documents.map((x, j) => (j === i ? { ...x, name_mr: e.target.value } : x)) })} />
            <input aria-label={t("adm.nameEn")} className={inputCls} placeholder={t("adm.nameEn")} value={d.name_en}
              onChange={(e) => set({ documents: f.documents.map((x, j) => (j === i ? { ...x, name_en: e.target.value } : x)) })} />
            <Button variant="ghost" size="icon" aria-label={t("common.delete")} onClick={() => set({ documents: f.documents.filter((_, j) => j !== i) })}>
              <Trash2 className="h-5 w-5 text-red-600" aria-hidden />
            </Button>
          </div>
        ))}
        <Button variant="outline" className="w-full border-dashed" onClick={() => set({ documents: [...f.documents, { name_mr: "", name_en: "" }] })}>
          <Plus className="h-5 w-5" aria-hidden /> {t("adm.addDocument")}
        </Button>
      </Card>

      <Button size="lg" className="w-full sm:w-auto" disabled={!ok || save.isPending} onClick={() => save.mutate()}>
        <Save className="h-5 w-5" aria-hidden /> {t("common.save")}
      </Button>
      <ConfirmDialog open={removing} onOpenChange={setRemoving} title={t("adm.confirmDeleteScheme")} confirmLabel={t("common.delete")} onConfirm={() => del.mutate()} />
    </section>
  );
}
