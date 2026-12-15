import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { RotateCcw, Save, SlidersHorizontal } from "lucide-react";
import { api } from "@/api/client";
import type { SettingRow } from "@/api/types";
import { PageTitle } from "@/components/PageTitle";
import { MoneyInput, NumInput, PctInput } from "@/components/plans/inputs";
import { Button } from "@/components/ui/button";
import { Card, CardSkeletons, SectionTitle } from "@/components/ui/card";
import { ErrorBox, Field } from "@/components/ui/form";
import { errorText } from "@/lib/errors";
import { formatDate } from "@/lib/format";

type V = number | boolean | V[] | { [k: string]: V };
const MONEY = new Set(["lakhpati_income"]);
const PCT_PARENTS = new Set(["depreciation_rates", "capacity_utilisation"]);
const isPct = (key: string, parent?: string) =>
  (parent !== undefined && PCT_PARENTS.has(parent)) || /pct|rate|price_above/.test(key);

/** FR-12.5: thresholds and defaults used by the calculations (CLAUDE.md rule 3). */
export function AdminSettingsPage() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["admin-settings"], queryFn: () => api<SettingRow[]>("/admin/settings") });
  return (
    <section className="space-y-5">
      <PageTitle title={t("admin.settings")} subtitle={t("set.subtitle")} back="/admin" />
      {q.isPending ? <CardSkeletons count={3} /> : q.isError ? <ErrorBox error={q.error} /> : q.data.map((s) => <SettingCard key={s.key} s={s} />)}
    </section>
  );
}

function SettingCard({ s }: { s: SettingRow }) {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [value, setValue] = useState(s.value as Record<string, V>);
  const dirty = JSON.stringify(value) !== JSON.stringify(s.value);
  const save = useMutation({
    mutationFn: () => api<SettingRow>(`/admin/settings/${s.key}`, { method: "PUT", body: JSON.stringify(value) }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["admin-settings"] }); toast.success(t("adm.saved")); },
    onError: (e) => toast.error(errorText(e, i18n.language, t)),
  });
  return (
    <Card className="space-y-4 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <SectionTitle icon={SlidersHorizontal}>{t(`set.group.${s.key}`, { defaultValue: s.key })}</SectionTitle>
        {s.updated_at && <span className="text-xs text-stone-500">{t("set.updated", { date: formatDate(s.updated_at) })}</span>}
      </div>
      <Fields value={value} defaults={s.defaults as Record<string, V>} onChange={setValue} />
      <div className="flex flex-wrap gap-2">
        <Button disabled={!dirty || save.isPending} onClick={() => save.mutate()}><Save className="h-5 w-5" aria-hidden /> {t("common.save")}</Button>
        <Button variant="ghost" onClick={() => setValue(s.defaults as Record<string, V>)}><RotateCcw className="h-5 w-5" aria-hidden /> {t("set.useDefaults")}</Button>
      </div>
    </Card>
  );
}

function Fields({ value, defaults, onChange, parent }: {
  value: Record<string, V>; defaults: Record<string, V>; onChange: (v: Record<string, V>) => void; parent?: string;
}) {
  const { t } = useTranslation();
  const label = (k: string) => t(`set.f.${k}`, { defaultValue: k.replace(/_/g, " ") });
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      {Object.keys(defaults).map((k) => {
        const d = defaults[k];
        const v = value[k];
        const put = (nv: V) => onChange({ ...value, [k]: nv });
        if (typeof d === "number") {
          const hint = t("set.default", { value: MONEY.has(k) ? `₹${(d / 100).toLocaleString("en-IN")}` : isPct(k, parent) ? `${+(d * 100).toFixed(2)}%` : d });
          return (
            <Field key={k} label={label(k)} hint={hint}>
              {MONEY.has(k) ? <MoneyInput value={v as number} onChange={put} />
                : isPct(k, parent) ? <PctInput value={v as number} onChange={put} />
                  : <NumInput value={v as number} onChange={put} />}
            </Field>
          );
        }
        if (Array.isArray(d)) {
          const arr = v as number[];
          return (
            <fieldset key={k} className="sm:col-span-2">
              <legend className="mb-1.5 text-sm font-semibold text-stone-700">{label(k)}</legend>
              <div className="grid grid-cols-3 gap-2">
                {arr.map((x, i) => (
                  <Field key={i} label={t("plan.yearN", { n: i + 1 })}>
                    <PctInput value={x} onChange={(nv) => put(arr.map((y, j) => (j === i ? nv : y)))} />
                  </Field>
                ))}
              </div>
            </fieldset>
          );
        }
        if (d && typeof d === "object") {
          return (
            <fieldset key={k} className="rounded-xl bg-stone-50 p-3 sm:col-span-2">
              <legend className="px-1 text-sm font-semibold text-stone-700">{label(k)}</legend>
              <Fields value={v as Record<string, V>} defaults={d as Record<string, V>} onChange={put} parent={k} />
            </fieldset>
          );
        }
        return null;
      })}
    </div>
  );
}
