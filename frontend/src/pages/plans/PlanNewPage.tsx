import { useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { BookOpen, FilePlus2, MapPin, PlayCircle, Users } from "lucide-react";
import { api, post } from "@/api/client";
import type { Page, PlanOut, Shg, TemplateDetail } from "@/api/types";
import { useAuth } from "@/features/auth/AuthContext";
import { Avatar } from "@/components/Avatar";
import { PageTitle } from "@/components/PageTitle";
import { CategoryArt } from "@/components/illustrations/CategoryArt";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, SectionTitle } from "@/components/ui/card";
import { ErrorBox, Loading } from "@/components/ui/form";
import { formatPaise } from "@/lib/format";
import { loc } from "@/lib/loc";
import { canStartPlan } from "@/lib/permissions";
import { cn } from "@/lib/utils";

/** /plans/new?template=&shg= : confirm the SHG and template, then create the plan (FR-6.1). */
export function PlanNewPage() {
  const { t, i18n } = useTranslation();
  const L = i18n.language;
  const { me } = useAuth();
  const navigate = useNavigate();
  const [sp] = useSearchParams();
  const templateId = sp.get("template");
  const [shgId, setShgId] = useState(sp.get("shg") ?? "");

  const tpl = useQuery({ queryKey: ["template", templateId], enabled: !!templateId,
    queryFn: () => api<TemplateDetail>(`/templates/${templateId}`) });
  const shgs = useQuery({ queryKey: ["shgs", "all"], queryFn: () => api<Page<Shg>>("/shgs?size=100") });
  const create = useMutation({
    mutationFn: (sid: string) => post<PlanOut>("/plans", { shg_id: sid, template_id: templateId }),
    onSuccess: (p) => navigate(`/plans/${p.id}/step/details`, { replace: true }),
  });

  if (!me) return null;
  if (!canStartPlan(me)) return <Navigate to="/plans" replace />;
  if (shgs.isPending || (templateId && tpl.isPending)) return <Loading />;
  if (shgs.isError) return <ErrorBox error={shgs.error} />;
  const list = shgs.data.items;
  const chosen = shgId || (list.length === 1 ? list[0].id : "");

  return (
    <section className="mx-auto max-w-2xl space-y-5">
      <PageTitle title={t("plan.newTitle")} subtitle={t("plan.newSub")} back={templateId ? `/templates/${templateId}` : "/plans"} />

      <Card className="overflow-hidden">
        {tpl.data ? (
          <div className="flex items-center gap-4">
            <CategoryArt category={tpl.data.category} code={tpl.data.code} className="h-28 w-28 shrink-0" />
            <div className="py-3 pr-3">
              <p className="text-sm text-stone-600">{t("plan.business")}</p>
              <h2 className="font-display text-xl font-bold">{loc(tpl.data, "name", L)}</h2>
              <p className="text-stone-700">{t("template.investment")}: <strong>{formatPaise(tpl.data.typical_investment)}</strong></p>
            </div>
          </div>
        ) : (
          <div className="flex items-center gap-4 p-4">
            <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-stone-100"><FilePlus2 className="h-8 w-8 text-stone-500" aria-hidden /></span>
            <div className="flex-1">
              <h2 className="font-display text-lg font-bold">{t("plan.blank")}</h2>
              <p className="text-stone-600">{t("plan.blankSub")}</p>
            </div>
            <Link to={`/templates${chosen ? `?shg=${chosen}` : ""}`} className={buttonVariants({ variant: "outline" })}>
              <BookOpen className="h-5 w-5" aria-hidden /> {t("plan.pickTemplate")}
            </Link>
          </div>
        )}
      </Card>

      <SectionTitle icon={Users}>{t("plan.forWhichShg")}</SectionTitle>
      <ul className="space-y-2">
        {list.map((s) => (
          <li key={s.id}>
            <button type="button" onClick={() => setShgId(s.id)} aria-pressed={chosen === s.id}
              className={cn("flex w-full min-h-touch items-center gap-3 rounded-2xl border bg-white p-3 text-left transition",
                chosen === s.id ? "border-brand-600 ring-2 ring-brand-500" : "border-stone-200 hover:bg-stone-50")}>
              <Avatar name={s.name} />
              <span className="flex-1">
                <strong className="block">{s.name}</strong>
                <span className="flex items-center gap-1 text-sm text-stone-600"><MapPin className="h-4 w-4" aria-hidden />{s.village} · {loc(s, "gp_name", L)}</span>
              </span>
              <input type="radio" readOnly tabIndex={-1} checked={chosen === s.id} className="h-5 w-5 accent-brand-700" aria-hidden />
            </button>
          </li>
        ))}
      </ul>

      {create.isError && <ErrorBox error={create.error} />}
      <Button variant="accent" size="lg" className="w-full" disabled={!chosen || create.isPending}
        onClick={() => create.mutate(chosen)}>
        <PlayCircle className="h-6 w-6" aria-hidden /> {create.isPending ? t("common.loading") : t("plan.create")}
      </Button>
    </section>
  );
}
