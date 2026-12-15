import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { CheckCircle2, CircleOff, Pencil, Plus } from "lucide-react";
import { api } from "@/api/client";
import type { Page, TemplateCard } from "@/api/types";
import { PageTitle } from "@/components/PageTitle";
import { CategoryArt } from "@/components/illustrations/CategoryArt";
import { ErrorBox, Loading, btnPrimary } from "@/components/ui/form";
import { formatPaise } from "@/lib/format";
import { loc } from "@/lib/loc";

export function AdminTemplatesPage() {
  const { t, i18n } = useTranslation();
  const q = useQuery({ queryKey: ["admin-templates"], queryFn: () => api<Page<TemplateCard>>("/admin/templates?size=200") });
  return (
    <section>
      <PageTitle title={t("admin.templates")} back="/admin">
        <Link to="/admin/templates/new" className={btnPrimary}><Plus className="h-5 w-5" aria-hidden /> {t("admin.newTemplate")}</Link>
      </PageTitle>
      {q.isPending ? <Loading /> : q.isError ? <ErrorBox error={q.error} /> : (
        <ul className="divide-y divide-stone-100 overflow-hidden rounded-2xl border border-stone-200/70 bg-white shadow-card">
          {q.data.items.map((tp) => (
            <li key={tp.id}>
              <Link to={`/admin/templates/${tp.id}`} className="flex min-h-touch items-center justify-between gap-3 p-3 transition hover:bg-stone-50">
                <CategoryArt category={tp.category} code={tp.code} className="h-14 w-14 shrink-0 rounded-xl [&_svg]:h-6 [&_svg]:w-6 [&>span]:hidden" />
                <span className="flex-1">
                  <span className="block font-semibold">{loc(tp, "name", i18n.language)} <span className="text-sm text-stone-400">v{tp.version}</span></span>
                  <span className="text-sm text-stone-500">{t(`template.categories.${tp.category}`)} · {formatPaise(tp.typical_investment)}</span>
                </span>
                <span className="flex items-center gap-3">
                  {tp.is_active ? (
                    <span className="flex items-center gap-1 text-brand-700"><CheckCircle2 className="h-4 w-4" aria-hidden /> {t("admin.active")}</span>
                  ) : (
                    <span className="flex items-center gap-1 text-stone-500"><CircleOff className="h-4 w-4" aria-hidden /> {t("admin.inactive")}</span>
                  )}
                  <Pencil className="h-5 w-5" aria-hidden />
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
