import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { BookOpen, Landmark, LifeBuoy, MapPin, ScrollText, Settings, Users, type LucideIcon } from "lucide-react";
import { PageTitle } from "@/components/PageTitle";
import { Card } from "@/components/ui/card";

const ITEMS: { key: string; to: string; icon: LucideIcon }[] = [
  { key: "templates", to: "/admin/templates", icon: BookOpen },
  { key: "users", to: "/admin/users", icon: Users },
  { key: "schemes", to: "/admin/schemes", icon: Landmark },
  { key: "settings", to: "/admin/settings", icon: Settings },
  { key: "geo", to: "/admin/geo", icon: MapPin },
  { key: "audit", to: "/admin/audit", icon: ScrollText },
  { key: "tickets", to: "/admin/tickets", icon: LifeBuoy },
];

export function AdminPage() {
  const { t } = useTranslation();
  return (
    <section>
      <PageTitle title={t("admin.title")} />
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {ITEMS.map(({ key, to, icon: Icon }) => (
          <Link key={key} to={to} className="group">
            <Card className="flex min-h-[130px] flex-col items-center justify-center gap-3 p-4 text-center transition group-hover:-translate-y-0.5 group-hover:shadow-lift">
              <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-100 text-brand-700"><Icon className="h-7 w-7" aria-hidden /></span>
              <span className="font-display text-lg font-bold">{t(`admin.${key}`)}</span>
            </Card>
          </Link>
        ))}
      </div>
    </section>
  );
}
