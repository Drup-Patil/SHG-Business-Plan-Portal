import { useTranslation } from "react-i18next";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { btnSecondary } from "./ui/form";

export function Pager({ page, size, total, onPage }: {
  page: number; size: number; total: number; onPage: (p: number) => void;
}) {
  const { t } = useTranslation();
  const pages = Math.max(1, Math.ceil(total / size));
  if (pages <= 1) return null;
  return (
    <nav className="mt-4 flex items-center justify-between gap-2">
      <button type="button" className={btnSecondary} disabled={page <= 1} onClick={() => onPage(page - 1)}>
        <ChevronLeft className="h-5 w-5" aria-hidden /> {t("common.prev")}
      </button>
      <span className="font-medium text-stone-600">{t("common.pageOf", { page, pages })}</span>
      <button type="button" className={btnSecondary} disabled={page >= pages} onClick={() => onPage(page + 1)}>
        {t("common.next")} <ChevronRight className="h-5 w-5" aria-hidden />
      </button>
    </nav>
  );
}
