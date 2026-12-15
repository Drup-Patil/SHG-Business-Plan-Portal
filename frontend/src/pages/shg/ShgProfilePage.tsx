import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import {
  ArrowLeft, Briefcase, Building2, CalendarDays, CheckCircle2, CircleAlert, CreditCard, FilePlus2, FileText,
  HandCoins, Landmark, MapPin, Pencil, Phone, Trash2, UserPlus, Users, Wallet, type LucideIcon,
} from "lucide-react";
import { api } from "@/api/client";
import type { Member, Page, Shg } from "@/api/types";
import { useAuth } from "@/features/auth/AuthContext";
import { Avatar } from "@/components/Avatar";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardSkeletons, SectionTitle, StatCard } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/dialog";
import { ErrorBox, Loading } from "@/components/ui/form";
import { formatDate, formatPaise } from "@/lib/format";
import { loc } from "@/lib/loc";
import { canEditShg, canStartPlan } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { MemberForm } from "./MemberForm";


export function ShgProfilePage() {
  const { id = "" } = useParams();
  const { t, i18n } = useTranslation();
  const { me } = useAuth();
  const qc = useQueryClient();
  const [adding, setAdding] = useState(false);
  const [removing, setRemoving] = useState<Member | null>(null);

  const shg = useQuery({ queryKey: ["shg", id], queryFn: () => api<Shg>(`/shgs/${id}`) });
  const members = useQuery({ queryKey: ["members", id], queryFn: () => api<Page<Member>>(`/shgs/${id}/members?size=100`) });
  const remove = useMutation({
    mutationFn: (mid: string) => api<void>(`/members/${mid}`, { method: "DELETE" }),
    onSuccess: () => {
      toast.success(t("member.removed"));
      qc.invalidateQueries({ queryKey: ["members", id] });
      qc.invalidateQueries({ queryKey: ["shg", id] });
    },
  });

  if (shg.isPending) return <Loading />;
  if (shg.isError) return <ErrorBox error={shg.error} />;
  if (!me) return null;
  const s = shg.data;
  const editable = canEditShg(me, s);
  const dash = "–";
  const details: [LucideIcon, string, string][] = [
    [CalendarDays, t("shg.formationDate"), s.formation_date ? formatDate(s.formation_date) : dash],
    [Building2, t("shg.voName"), s.vo_name ?? dash],
    [Landmark, t("shg.clfName"), s.clf_name ?? dash],
    [CreditCard, t("shg.bankAccount"), s.bank_account_masked ?? dash],
    [HandCoins, t("shg.loanOutstanding"), formatPaise(s.existing_loan_outstanding)],
    [CheckCircle2, t("shg.repayment"), s.repayment_status ? t(`shg.repaymentStatus.${s.repayment_status}`) : dash],
  ];

  return (
    <div className="space-y-6">
      <section className="relative isolate overflow-hidden rounded-3xl bg-gradient-to-br from-brand-700 via-brand-800 to-brand-950 p-6 text-white shadow-lift">
        <div className="bg-dots absolute inset-0 -z-10" aria-hidden />
        <span className="absolute -right-10 -top-10 h-40 w-40 rounded-full bg-marigold-400/25 blur-2xl" aria-hidden />
        <Link to="/shgs" className="relative -ml-2 inline-flex min-h-touch items-center gap-1 rounded-xl px-2 text-brand-100 hover:bg-white/10">
          <ArrowLeft className="h-5 w-5" aria-hidden /> {t("common.back")}
        </Link>
        <div className="relative mt-2 flex flex-wrap items-center gap-4">
          <Avatar name={s.name} className="h-16 w-16 text-2xl ring-4 ring-white/20" />
          <div className="min-w-0 flex-1">
            <h1 className="font-display text-xl font-bold leading-tight">{s.name}</h1>
            <p className="mt-1 flex items-center gap-1 text-brand-100"><MapPin className="h-4 w-4" aria-hidden /> {s.village} · {loc(s, "gp_name", i18n.language)}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            {editable && (
              <Link to={`/shgs/${s.id}/edit`} className={buttonVariants({ variant: "light" })}>
                <Pencil className="h-5 w-5" aria-hidden /> {t("common.edit")}
              </Link>
            )}
            {canStartPlan(me) && (
              <Link to={`/templates?shg=${s.id}`} className={buttonVariants({ variant: "accent" })}>
                <FilePlus2 className="h-5 w-5" aria-hidden /> {t("shg.newPlan")}
              </Link>
            )}
          </div>
        </div>
      </section>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <StatCard icon={Users} label={t("shg.stat.members")} value={s.member_count} tone="brand" />
        <StatCard icon={Wallet} label={t("shg.stat.savings")} value={formatPaise(s.total_savings)} tone="saffron" />
        <StatCard icon={FileText} label={t("shg.stat.plans")} value={s.plan_count} tone="sky" />
        <StatCard icon={Briefcase} label={t("shg.stat.active")} value={s.active_business_count} tone="emerald" />
      </div>

      <Card className="p-5">
        <SectionTitle className="mb-4">{t("shg.details")}</SectionTitle>
        <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {details.map(([Icon, k, v]) => (
            <div key={k} className="flex items-start gap-3">
              <Icon className="mt-0.5 h-5 w-5 shrink-0 text-stone-400" aria-hidden />
              <div><dt className="text-sm text-stone-500">{k}</dt><dd className="text-lg font-medium">{v}</dd></div>
            </div>
          ))}
        </dl>
      </Card>

      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <SectionTitle icon={Users}>{t("member.title")} <span className="text-stone-400">({members.data?.total ?? "…"})</span></SectionTitle>
          <div className="flex flex-wrap gap-2">
            {editable && !adding && (
              <Button onClick={() => setAdding(true)}><UserPlus className="h-5 w-5" aria-hidden /> {t("member.add")}</Button>
            )}
          </div>
        </div>

        {adding && <MemberForm shgId={s.id} onDone={() => setAdding(false)} />}
        {remove.error && <ErrorBox error={remove.error} />}

        {members.isPending ? <CardSkeletons count={4} /> : members.isError ? <ErrorBox error={members.error} /> : (
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {members.data.items.map((m) => (
              <li key={m.id}>
                <Card className="flex h-full items-start gap-3 p-4">
                  <Avatar name={m.name} />
                  <div className="min-w-0 flex-1 space-y-1">
                    <p className="font-display text-base font-bold leading-tight">{m.name}</p>
                    <p className="text-sm text-stone-600">
                      <span className={cn("mr-1 rounded-full px-2 py-0.5 text-xs font-semibold", m.role_in_shg === "member" ? "bg-stone-100 text-stone-700" : "bg-marigold-100 text-marigold-800")}>
                        {t(`member.roles.${m.role_in_shg}`)}
                      </span>
                      {m.age ? t("member.ageYears", { age: m.age }) : ""}{m.education ? ` · ${m.education}` : ""}
                    </p>
                    {m.skills.length > 0 && <p className="text-sm text-stone-500">{m.skills.join(", ")}</p>}
                    <p className="flex flex-wrap items-center gap-3 pt-1 text-sm">
                      {m.mobile_masked && <span className="flex items-center gap-1 text-stone-600"><Phone className="h-4 w-4" aria-hidden /> {m.mobile_masked}</span>}
                      {m.consent_at ? (
                        <span className="flex items-center gap-1 font-medium text-brand-700"><CheckCircle2 className="h-4 w-4" aria-hidden /> {t("member.consentGiven")}</span>
                      ) : (
                        <span className="flex items-center gap-1 font-medium text-marigold-700"><CircleAlert className="h-4 w-4" aria-hidden /> {t("member.consentMissing")}</span>
                      )}
                    </p>
                  </div>
                  {editable && (
                    <Button variant="ghost" size="icon" aria-label={t("member.remove", { name: m.name })} onClick={() => setRemoving(m)}>
                      <Trash2 className="h-5 w-5 text-red-600" aria-hidden />
                    </Button>
                  )}
                </Card>
              </li>
            ))}
          </ul>
        )}
      </section>

      <ConfirmDialog open={!!removing} onOpenChange={(o) => !o && setRemoving(null)}
        title={t("member.confirmRemove", { name: removing?.name ?? "" })} confirmLabel={t("common.delete")}
        onConfirm={() => removing && remove.mutate(removing.id)} />
    </div>
  );
}
