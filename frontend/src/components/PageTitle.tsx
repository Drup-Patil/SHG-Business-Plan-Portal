import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { ArrowLeft } from "lucide-react";

export function PageTitle({ title, subtitle, back, eyebrow, children }: {
  title: string; subtitle?: string; back?: string; eyebrow?: string; children?: ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <div className="mb-6 space-y-3">
      {back && (
        <Link to={back} className="-ml-2 inline-flex min-h-touch items-center gap-1.5 rounded-2xl px-3 font-semibold text-brand-800 transition hover:bg-brand-50">
          <ArrowLeft className="h-5 w-5" aria-hidden /> {t("common.back")}
        </Link>
      )}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          {eyebrow && <p className="eyebrow mb-2 bg-marigold-100 text-marigold-800">{eyebrow}</p>}
          <h1 className="font-display text-xl font-bold leading-tight text-ink sm:text-2xl">{title}</h1>
          {subtitle && <p className="mt-1 text-base text-ink-mute">{subtitle}</p>}
          <span className="mt-3 block h-1.5 w-16 rounded-full bg-saffron-grad" aria-hidden />
        </div>
        {children && <div className="flex flex-wrap gap-2">{children}</div>}
      </div>
    </div>
  );
}
