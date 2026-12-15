import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Save, Trash2 } from "lucide-react";
import { ApiError, api, patch, post } from "@/api/client";
import type { TemplateDetail } from "@/api/types";
import { PageTitle } from "@/components/PageTitle";
import { Card } from "@/components/ui/card";
import { toast } from "sonner";
import { ErrorBox, Field, Loading, btnPrimary, btnSecondary, inputCls } from "@/components/ui/form";
import { CATEGORIES } from "@/lib/templateIcons";

const BLANK_DEFAULTS = {
  unit_mr: "किलो", unit_en: "kg", capital_items: [], raw_materials: [], packaging_per_unit: 0,
  fixed_costs: [], units_per_day: 10, working_days: 25, market_price: 0, target_margin: 0.2,
  seasonal_factors: Array(12).fill(1), working_capital_months: 1,
};

type Text = Record<"code" | "name_mr" | "name_en" | "description_mr" | "description_en"
  | "market_tips_mr" | "market_tips_en" | "category" | "difficulty", string>;

const pretty = (v: unknown) => JSON.stringify(v, null, 2);

/** Admin editor (FR-12.5). Lists are edited as JSON; the server validates their shape. */
export function AdminTemplateEditPage() {
  const { id } = useParams();
  const isNew = !id || id === "new";
  const { t } = useTranslation();
  const nav = useNavigate();
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["admin-template", id], queryFn: () => api<TemplateDetail>(`/admin/templates/${id}`), enabled: !isNew,
  });

  const [text, setText] = useState<Text>({
    code: "", name_mr: "", name_en: "", description_mr: "", description_en: "",
    market_tips_mr: "", market_tips_en: "", category: "food_processing", difficulty: "easy",
  });
  const [active, setActive] = useState(true);
  const [json, setJson] = useState({ defaults: pretty(BLANK_DEFAULTS), licences: "[]", risks: "[]" });
  const [jsonError, setJsonError] = useState<string | null>(null);

  useEffect(() => {
    const d = q.data;
    if (!d) return;
    setText({
      code: d.code, name_mr: d.name_mr, name_en: d.name_en, description_mr: d.description_mr ?? "",
      description_en: d.description_en ?? "", market_tips_mr: d.market_tips_mr ?? "",
      market_tips_en: d.market_tips_en ?? "", category: d.category, difficulty: d.difficulty,
    });
    setActive(d.is_active);
    setJson({ defaults: pretty(d.defaults), licences: pretty(d.licences), risks: pretty(d.risks) });
  }, [q.data]);

  const done = () => { toast.success(t("common.saved")); qc.invalidateQueries({ queryKey: ["admin-templates"] }); qc.invalidateQueries({ queryKey: ["templates"] }); nav("/admin/templates"); };
  const save = useMutation({
    mutationFn: (body: Record<string, unknown>) =>
      isNew ? post("/admin/templates", body) : patch(`/admin/templates/${id}`, body),
    onSuccess: done,
  });
  const del = useMutation({ mutationFn: () => api(`/admin/templates/${id}`, { method: "DELETE" }), onSuccess: done });

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    let parsed: Record<string, unknown>;
    try {
      parsed = { defaults: JSON.parse(json.defaults), licences: JSON.parse(json.licences), risks: JSON.parse(json.risks) };
    } catch {
      return setJsonError(t("admin.jsonInvalid"));
    }
    setJsonError(null);
    const { code, ...rest } = text;
    save.mutate({ ...(isNew ? { code } : {}), ...rest, is_active: active, ...parsed });
  };

  if (!isNew && q.isPending) return <Loading />;
  const field = (k: keyof Text, label: string, area = false) => (
    <Field label={label}>
      {area ? (
        <textarea className={`${inputCls} min-h-24 py-2`} value={text[k]} onChange={(e) => setText({ ...text, [k]: e.target.value })} />
      ) : (
        <input className={inputCls} value={text[k]} disabled={k === "code" && !isNew} onChange={(e) => setText({ ...text, [k]: e.target.value })} />
      )}
    </Field>
  );
  const jsonField = (k: keyof typeof json, label: string) => (
    <Field label={label}>
      <textarea className={`${inputCls} min-h-48 py-2 font-mono text-sm`} spellCheck={false}
        value={json[k]} onChange={(e) => setJson({ ...json, [k]: e.target.value })} />
    </Field>
  );
  const serverErrors = save.error instanceof ApiError && save.error.status === 422;

  return (
    <section className="mx-auto max-w-3xl">
      <PageTitle title={isNew ? t("admin.newTemplate") : t("admin.editTemplate")} back="/admin/templates" />
      <Card className="p-5 sm:p-6"><form onSubmit={submit} className="space-y-5" noValidate>
        {field("code", t("admin.code"))}
        {field("name_mr", t("admin.nameMr"))}
        {field("name_en", t("admin.nameEn"))}
        <Field label={t("template.category")}>
          <select className={inputCls} value={text.category} onChange={(e) => setText({ ...text, category: e.target.value })}>
            {CATEGORIES.map((c) => <option key={c} value={c}>{t(`template.categories.${c}`)}</option>)}
          </select>
        </Field>
        <Field label={t("admin.difficulty")}>
          <select className={inputCls} value={text.difficulty} onChange={(e) => setText({ ...text, difficulty: e.target.value })}>
            {(["easy", "medium", "hard"] as const).map((d) => <option key={d} value={d}>{t(`template.difficulty.${d}`)}</option>)}
          </select>
        </Field>
        {field("description_mr", t("admin.descMr"), true)}
        {field("description_en", t("admin.descEn"), true)}
        {field("market_tips_mr", t("admin.tipsMr"), true)}
        {field("market_tips_en", t("admin.tipsEn"), true)}
        <label className="flex min-h-touch items-center gap-3">
          <input type="checkbox" className="h-6 w-6 accent-brand-700" checked={active} onChange={(e) => setActive(e.target.checked)} />
          {t("admin.active")}
        </label>
        <p className="rounded-xl bg-marigold-50 p-3 text-sm text-marigold-900">{t("admin.moneyHint")}</p>
        {jsonField("defaults", t("admin.defaultsJson"))}
        {jsonField("licences", t("admin.licencesJson"))}
        {jsonField("risks", t("admin.risksJson"))}
        {jsonError && <p className="rounded-xl border border-red-200 bg-red-50 p-3 text-red-800" role="alert">{jsonError}</p>}
        {save.error && <ErrorBox error={save.error} />}
        {serverErrors && <p className="text-sm text-red-800">{t("admin.checkFields")}</p>}
        <div className="flex flex-wrap gap-3">
          <button className={btnPrimary} disabled={save.isPending}><Save className="h-5 w-5" aria-hidden /> {t("common.save")}</button>
          {!isNew && (
            <button type="button" className={btnSecondary} disabled={del.isPending}
              onClick={() => { if (window.confirm(t("admin.confirmDelete"))) del.mutate(); }}>
              <Trash2 className="h-5 w-5 text-red-700" aria-hidden /> {t("common.delete")}
            </button>
          )}
        </div>
      </form></Card>
    </section>
  );
}
