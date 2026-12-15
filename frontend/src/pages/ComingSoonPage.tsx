import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Hammer, Home } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";

export function ComingSoonPage() {
  const { t } = useTranslation();
  return (
    <section className="mx-auto flex max-w-md flex-col items-center py-12 text-center">
      <span className="flex h-24 w-24 items-center justify-center rounded-full bg-marigold-100 animate-float">
        <Hammer className="h-12 w-12 text-marigold-600" aria-hidden />
      </span>
      <h1 className="mt-6 font-display text-xl font-bold">{t("comingSoon")}</h1>
      <p className="mt-2 text-stone-600">{t("comingSoonText")}</p>
      <Link to="/" className={buttonVariants({ className: "mt-6" })}><Home className="h-5 w-5" aria-hidden /> {t("notFound.back")}</Link>
    </section>
  );
}
