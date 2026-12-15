import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { BookOpen, CheckCircle2, FileText, Lightbulb, Plus, Users, type LucideIcon } from "lucide-react";
import { api } from "@/api/client";
import type { Page, PlanCard } from "@/api/types";
import { useAuth } from "@/features/auth/AuthContext";
import { StatusBadge, ViabilityBadge } from "@/components/plans/ViabilityBadge";
import { buttonVariants } from "@/components/ui/button";
import { Card, GoArrow, Skeleton, StatCard, type Tone } from "@/components/ui/card";
import { formatPaise } from "@/lib/format";
import { navFor } from "@/lib/nav";
import { canStartPlan } from "@/lib/permissions";
import { cn } from "@/lib/utils";

const TONES = [
  "from-brand-500 to-brand-700", "from-marigold-400 to-marigold-600", "from-sky-500 to-sky-700",
  "from-rose-500 to-rose-700", "from-violet-500 to-violet-700", "from-teal-500 to-teal-700",
];

function greetingKey() {
  const h = new Date().getHours();
  return h < 12 ? "home.morning" : h < 17 ? "home.afternoon" : "home.evening";
}

const count = (path: string) => () => api<Page<unknown>>(path).then((p) => p.total);

export function HomePage() {
  const { t, i18n } = useTranslation();
  const { me } = useAuth();
  const notBank = !!me && me.role !== "bank_officer";
  const shgs = useQuery({ queryKey: ["count", "shgs"], queryFn: count("/shgs?size=1"), enabled: notBank });
  const plans = useQuery({ queryKey: ["plans", "recent"], queryFn: () => api<Page<PlanCard>>("/plans?size=4"), enabled: !!me });
  const green = useQuery({ queryKey: ["plans", "count-green"], queryFn: count("/plans?size=1&viability=green"), enabled: !!me });
  const tpl = useQuery({ queryKey: ["count", "templates"], queryFn: count("/templates?size=1"), enabled: notBank });
  if (!me) return null;

  const tiles = navFor(me.role).filter((n) => n.desc);
  const today = new Intl.DateTimeFormat(i18n.language === "en" ? "en-IN" : "mr-IN", { weekday: "long", day: "numeric", month: "long" }).format(new Date());
  type Kpi = [LucideIcon, string, number | undefined, Tone];
  const kpis: Kpi[] = [
    ...(notBank ? [[Users, t("home.statShgs"), shgs.data, "brand"] as Kpi] : []),
    [FileText, t("home.statPlans"), plans.data?.total, "sky"],
    [CheckCircle2, t("home.statGreen"), green.data, "emerald"],
    ...(notBank ? [[BookOpen, t("home.statTemplates"), tpl.data, "saffron"] as Kpi] : []),
  ];

  return (
    <div className="space-y-8">
      {/* Greeting banner with photo */}
      <section className="relative isolate overflow-hidden rounded-4xl bg-brand-950 text-white shadow-lift">
        <img src="/images/fieldgroup.webp" alt="" className="absolute inset-0 -z-20 h-full w-full object-cover object-center" />
        <div className="absolute inset-0 -z-10 bg-hero-fade-m sm:bg-hero-fade" aria-hidden />
        <div className="bg-rangoli absolute inset-0 -z-10 opacity-60" aria-hidden />
        <div className="max-w-xl p-6 sm:p-10">
          <p className="font-medium text-brand-100">{today}</p>
          <h1 className="mt-1 font-display text-xl font-bold leading-tight sm:text-2xl">
            {t(greetingKey())}, <span className="text-gradient">{me.name.split(" ")[0]}</span>!
          </h1>
          <span className="glass mt-3 inline-flex rounded-full px-3 py-1 text-sm font-semibold">{t(`roles.${me.role}`)}</span>
          <p className="mt-4 text-base text-brand-50">{t(`home.intro.${me.role}`)}</p>
          {canStartPlan(me) && (
            <Link to="/templates" className={cn(buttonVariants({ variant: "accent", size: "lg" }), "shine mt-6")}>
              <Plus className="h-6 w-6" aria-hidden /> {t("plan.new")}
            </Link>
          )}
        </div>
      </section>

      {/* KPI tiles */}
      <section className={cn("grid gap-4", kpis.length === 4 ? "grid-cols-2 lg:grid-cols-4" : "grid-cols-2")}>
        {kpis.map(([Icon, label, value, tone]) => <StatCard key={label} icon={Icon} label={label} value={value} tone={tone} />)}
      </section>

      <div className="grid gap-8 lg:grid-cols-[1.4fr_1fr]">
        {/* Quick actions */}
        <section>
          <h2 className="mb-4 font-display text-xl font-bold">{t("home.whatToDo")}</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            {tiles.map(({ key, to, icon: Icon }, i) => (
              <Link key={key} to={to} className="group">
                <Card interactive className="flex h-full items-center gap-4 overflow-hidden p-4">
                  <span className={cn("flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br text-white shadow-md transition group-hover:scale-110", TONES[i % TONES.length])}>
                    <Icon className="h-6 w-6" aria-hidden />
                  </span>
                  <span className="flex-1">
                    <span className="block font-display text-lg font-bold">{t(`nav.${key}`)}</span>
                    <span className="block text-sm text-ink-mute">{t(`home.tileDesc.${key}`)}</span>
                  </span>
                  <GoArrow />
                </Card>
              </Link>
            ))}
          </div>
        </section>

        {/* Recent plans + tip */}
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-xl font-bold">{t("home.recentPlans")}</h2>
            <Link to="/plans" className="min-h-touch content-center rounded-xl px-2 font-semibold text-brand-700 hover:bg-brand-50">{t("home.seeAll")}</Link>
          </div>
          <Card className="divide-y divide-stone-100 overflow-hidden">
            {plans.isPending ? <div className="space-y-3 p-4"><Skeleton className="h-14" /><Skeleton className="h-14" /></div>
              : !plans.data?.items.length ? <p className="p-6 text-center text-ink-mute">{t("plan.none")}</p>
              : plans.data.items.map((p) => (
                <Link key={p.id} to={`/plans/${p.id}`} className="flex items-center gap-3 p-4 transition hover:bg-brand-50/50">
                  <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-brand-50 text-brand-700"><FileText className="h-5 w-5" aria-hidden /></span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-bold">{p.title}</span>
                    <span className="block truncate text-sm text-ink-mute">{p.shg_name}{p.avg_monthly_profit != null && ` · ${formatPaise(p.avg_monthly_profit)}/${t("plan.month")}`}</span>
                    <span className="mt-1 flex flex-wrap gap-1.5"><StatusBadge status={p.status} /><ViabilityBadge level={p.viability} /></span>
                  </span>
                </Link>
              ))}
          </Card>
          <Card className="flex gap-3 bg-gradient-to-br from-marigold-50 to-white p-5">
            <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-saffron-grad text-white shadow-glow"><Lightbulb className="h-5 w-5" aria-hidden /></span>
            <span><strong className="block font-display text-lg">{t("home.tipTitle")}</strong><span className="text-ink-soft">{t("home.tip")}</span></span>
          </Card>
        </section>
      </div>
    </div>
  );
}
