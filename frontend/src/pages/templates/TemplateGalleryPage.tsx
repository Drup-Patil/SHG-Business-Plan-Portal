import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { ArrowLeft, IndianRupee, Info, TrendingUp } from "lucide-react";
import { api } from "@/api/client";
import type { Page, TemplateCard, TemplateCategory } from "@/api/types";
import { CategoryArt } from "@/components/illustrations/CategoryArt";
import { DifficultyBadge } from "@/components/DifficultyBadge";
import { Card, GoArrow, Skeleton } from "@/components/ui/card";
import { ErrorBox } from "@/components/ui/form";
import { formatPaise } from "@/lib/format";
import { loc } from "@/lib/loc";
import { CATEGORIES, CATEGORY_ICON } from "@/lib/templateIcons";
import { cn } from "@/lib/utils";

export function TemplateGalleryPage() {
  const { t, i18n } = useTranslation();
  const [sp, setSp] = useSearchParams();
  const category = (sp.get("category") ?? "") as TemplateCategory | "";
  const shg = sp.get("shg");

  const list = useQuery({
    queryKey: ["templates", category],
    queryFn: () => api<Page<TemplateCard>>(`/templates?size=100${category ? `&category=${category}` : ""}`),
  });

  const pick = (c: TemplateCategory | "") => {
    const next = new URLSearchParams(sp);
    if (c) next.set("category", c); else next.delete("category");
    setSp(next, { replace: true });
  };

  return (
    <section>
      {shg && (
        <Link to={`/shgs/${shg}`} className="-ml-2 mb-3 inline-flex min-h-touch items-center gap-1.5 rounded-2xl px-3 font-semibold text-brand-800 hover:bg-brand-50">
          <ArrowLeft className="h-5 w-5" aria-hidden /> {t("common.back")}
        </Link>
      )}
      <div className="relative isolate mb-6 overflow-hidden rounded-4xl bg-brand-950 p-6 text-white shadow-lift sm:p-10">
        <img src="/images/tailor2.webp" alt="" className="absolute inset-0 -z-20 h-full w-full object-cover object-[75%_30%]" />
        <div className="absolute inset-0 -z-10 bg-hero-fade-m sm:bg-hero-fade" aria-hidden />
        <div className="bg-rangoli absolute inset-0 -z-10 opacity-60" aria-hidden />
        <h1 className="max-w-lg font-display text-xl font-bold leading-tight sm:text-2xl">{t("template.galleryTitle")}</h1>
        <p className="mt-2 max-w-md text-base text-brand-100">{t("template.gallerySub")}</p>
        {list.data && <p className="glass mt-4 inline-flex rounded-full px-4 py-1.5 font-semibold">{t("template.countN", { count: list.data.total })}</p>}
      </div>
      {shg && (
        <p className="mb-4 flex items-center gap-2 rounded-2xl bg-brand-50 p-3 text-brand-900">
          <Info className="h-5 w-5 shrink-0" aria-hidden /> {t("template.forShg")}
        </p>
      )}
      <div className="-mx-4 mb-5 flex gap-2 overflow-x-auto px-4 pb-2" role="group" aria-label={t("template.category")}>
        {(["", ...CATEGORIES] as const).map((c) => {
          const Icon = CATEGORY_ICON[c || "all"];
          const active = c === category;
          return (
            <button key={c || "all"} type="button" onClick={() => pick(c)} aria-pressed={active}
              className={cn("flex min-h-touch shrink-0 items-center gap-2 rounded-full px-4 font-semibold transition",
                active ? "bg-brand-grad text-white shadow-glow-brand" : "bg-white text-ink-soft ring-1 ring-stone-200 hover:bg-brand-50")}>
              <Icon className="h-5 w-5" aria-hidden /> {t(`template.categories.${c || "all"}`)}
            </button>
          );
        })}
      </div>

      {list.isPending ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => <Card key={i} className="overflow-hidden"><Skeleton className="h-32 rounded-none" /><div className="space-y-2 p-4"><Skeleton className="h-6 w-2/3" /><Skeleton className="h-4 w-1/2" /></div></Card>)}
        </div>
      ) : list.isError ? <ErrorBox error={list.error} /> : (
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {list.data.items.map((tp) => {
            const CatIcon = CATEGORY_ICON[tp.category];
            return (
              <li key={tp.id}>
                <Link to={`/templates/${tp.id}${shg ? `?shg=${shg}` : ""}`} className="group block h-full">
                  <Card interactive className="flex h-full flex-col overflow-hidden">
                    <div className="relative overflow-hidden">
                      <CategoryArt category={tp.category} code={tp.code} className="h-36 transition duration-500 group-hover:scale-105" />
                      <div className="absolute inset-0 bg-gradient-to-t from-black/35 via-transparent to-transparent" aria-hidden />
                      <span className="absolute left-3 top-3 flex items-center gap-1 rounded-full bg-white/90 px-2.5 py-1 text-xs font-semibold text-ink-soft shadow-sm backdrop-blur">
                        <CatIcon className="h-3.5 w-3.5 text-brand-600" aria-hidden /> {t(`template.categories.${tp.category}`)}
                      </span>
                      <span className="absolute right-3 top-3"><DifficultyBadge level={tp.difficulty} /></span>
                    </div>
                    <div className="flex flex-1 flex-col gap-1.5 p-4">
                      <h2 className="font-display text-lg font-bold leading-tight">{loc(tp, "name", i18n.language)}</h2>
                      <p className="line-clamp-2 text-sm text-ink-mute">{loc(tp, "description", i18n.language)}</p>
                      <div className="mt-3 grid grid-cols-2 gap-2">
                        <span className="rounded-xl bg-marigold-50 p-2.5 ring-1 ring-marigold-100">
                          <span className="flex items-center gap-1 text-[11px] font-medium text-marigold-800"><IndianRupee className="h-3.5 w-3.5" aria-hidden /> {t("template.investment")}</span>
                          <strong className="block font-display text-base tabular-nums">{formatPaise(tp.typical_investment)}</strong>
                        </span>
                        <span className="rounded-xl bg-brand-50 p-2.5 ring-1 ring-brand-100">
                          <span className="flex items-center gap-1 text-[11px] font-medium text-brand-800"><TrendingUp className="h-3.5 w-3.5" aria-hidden /> {t("template.monthlyProfit")}</span>
                          <strong className="block font-display text-base tabular-nums text-brand-800">{tp.typical_monthly_profit == null ? "—" : formatPaise(tp.typical_monthly_profit)}</strong>
                        </span>
                      </div>
                      <div className="mt-auto flex items-center justify-between pt-3">
                        <span className="text-sm font-semibold text-brand-700">{t("template.seeDetails")}</span>
                        <GoArrow />
                      </div>
                    </div>
                  </Card>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
