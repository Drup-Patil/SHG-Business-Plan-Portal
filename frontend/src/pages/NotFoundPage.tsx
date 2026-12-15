import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Compass, Home } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";

export function NotFoundPage() {
  const { t } = useTranslation();
  return (
    <section className="mx-auto flex min-h-[60vh] max-w-md flex-col items-center justify-center px-4 text-center">
      <span className="flex h-24 w-24 items-center justify-center rounded-full bg-brand-100"><Compass className="h-12 w-12 text-brand-700" aria-hidden /></span>
      <h1 className="mt-6 font-display text-xl font-bold">{t("notFound.title")}</h1>
      <Link to="/" className={buttonVariants({ className: "mt-6" })}><Home className="h-5 w-5" aria-hidden /> {t("notFound.back")}</Link>
    </section>
  );
}
