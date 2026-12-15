import { useDeferredValue, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { FileText, MapPin, Plus, Search, SearchX, Users, Wallet } from "lucide-react";
import { api } from "@/api/client";
import type { Gp, Page, Shg } from "@/api/types";
import { useAuth } from "@/features/auth/AuthContext";
import { Avatar } from "@/components/Avatar";
import { PageTitle } from "@/components/PageTitle";
import { Pager } from "@/components/Pager";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardSkeletons, GoArrow } from "@/components/ui/card";
import { ErrorBox, inputCls } from "@/components/ui/form";
import { formatPaise } from "@/lib/format";
import { loc } from "@/lib/loc";
import { canCreateShg } from "@/lib/permissions";
import { cn } from "@/lib/utils";

const SIZE = 20;

export function ShgListPage() {
  const { t, i18n } = useTranslation();
  const { me } = useAuth();
  const [q, setQ] = useState("");
  const [gp, setGp] = useState("");
  const [page, setPage] = useState(1);
  const dq = useDeferredValue(q);

  const params = new URLSearchParams({ page: String(page), size: String(SIZE) });
  if (dq.trim()) params.set("q", dq.trim());
  if (gp) params.set("gp_id", gp);
  const filter = new URLSearchParams(params);
  filter.delete("page");
  filter.delete("size");

  const gps = useQuery({ queryKey: ["gps"], queryFn: () => api<Page<Gp>>("/gps?size=200") });
  const shgs = useQuery({ queryKey: ["shgs", params.toString()], queryFn: () => api<Page<Shg>>(`/shgs?${params}`) });

  if (!me) return null;
  if ((me.role === "shg_leader" || me.role === "shg_member") && shgs.data?.total === 1)
    return <Navigate to={`/shgs/${shgs.data.items[0].id}`} replace />;

  return (
    <section>
      <PageTitle title={t("shg.listTitle")} subtitle={shgs.data ? t("shg.count", { count: shgs.data.total }) : undefined}>
        {canCreateShg(me) && (
          <Link to="/shgs/new" className={buttonVariants({ variant: "accent" })}>
            <Plus className="h-5 w-5" aria-hidden /> {t("shg.add")}
          </Link>
        )}
      </PageTitle>

      <Card className="mb-5 grid gap-3 p-3 sm:grid-cols-[1fr_280px]">
        <label className="relative block">
          <span className="sr-only">{t("common.search")}</span>
          <Search className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-stone-400" aria-hidden />
          <input className={cn(inputCls, "pl-12")} placeholder={t("shg.searchPlaceholder")} value={q}
            onChange={(e) => { setQ(e.target.value); setPage(1); }} />
        </label>
        <label className="relative block">
          <span className="sr-only">{t("shg.gp")}</span>
          <MapPin className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-stone-400" aria-hidden />
          <select className={cn(inputCls, "pl-12")} value={gp} onChange={(e) => { setGp(e.target.value); setPage(1); }}>
            <option value="">{t("shg.allGps")}</option>
            {gps.data?.items.map((g) => <option key={g.id} value={g.id}>{loc(g, "name", i18n.language)}</option>)}
          </select>
        </label>
      </Card>

      {shgs.isPending ? <CardSkeletons count={6} /> : shgs.isError ? <ErrorBox error={shgs.error} /> : shgs.data.total === 0 ? (
        <Card className="flex flex-col items-center gap-3 p-10 text-center">
          <SearchX className="h-12 w-12 text-stone-400" aria-hidden />
          <p className="text-base text-stone-600">{t("shg.none")}</p>
        </Card>
      ) : (
        <>
          <ul className="grid gap-4 sm:grid-cols-2">
            {shgs.data.items.map((s) => (
              <li key={s.id}>
                <Link to={`/shgs/${s.id}`} className="group block h-full">
                  <Card interactive className="h-full overflow-hidden">
                    <div className="relative h-20 overflow-hidden bg-brand-grad">
                      <div className="bg-rangoli absolute inset-0" aria-hidden />
                      <span className="absolute -right-6 -top-10 h-28 w-28 rounded-full bg-marigold-400/30 blur-2xl" aria-hidden />
                      <span className="glass absolute right-3 top-3 flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold text-white">
                        <MapPin className="h-3.5 w-3.5" aria-hidden /> {loc(s, "gp_name", i18n.language)}
                      </span>
                    </div>
                    <div className="px-4 pb-4">
                      <div className="relative z-10 -mt-8 flex items-end justify-between">
                        <Avatar name={s.name} className="h-16 w-16 text-xl ring-4 ring-white shadow-lg" />
                        <GoArrow />
                      </div>
                      <h2 className="mt-2 truncate font-display text-lg font-bold">{s.name}</h2>
                      <p className="truncate text-sm text-ink-mute">{s.village}</p>
                      <div className="mt-4 grid grid-cols-3 divide-x divide-stone-100 rounded-xl bg-stone-50/80 py-2.5 text-center ring-1 ring-stone-100">
                        {([[Users, s.member_count, t("shg.stat.members"), "text-brand-600"], [Wallet, formatPaise(s.total_savings), t("shg.stat.savings"), "text-marigold-600"], [FileText, s.plan_count, t("shg.stat.plans"), "text-sky-600"]] as const).map(([Icon, v, label, c]) => (
                          <span key={label} className="px-1">
                            <Icon className={cn("mx-auto h-4 w-4", c)} aria-hidden />
                            <strong className="block truncate text-sm tabular-nums">{v}</strong>
                            <span className="block truncate text-[11px] text-ink-mute">{label}</span>
                          </span>
                        ))}
                      </div>
                    </div>
                  </Card>
                </Link>
              </li>
            ))}
          </ul>
          <Pager page={page} size={SIZE} total={shgs.data.total} onPage={setPage} />
        </>
      )}
    </section>
  );
}
