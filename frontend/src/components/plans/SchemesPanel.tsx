import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import {
  AlertTriangle, BadgeIndianRupee, CheckCircle2, ChevronDown, ExternalLink, FileText, HandCoins, Info, Undo2, XCircle,
  type LucideIcon,
} from "lucide-react";
import { api } from "@/api/client";
import type { PlanData, PlanOut, SchemeMatch, SchemeResult } from "@/api/types";
import { Button } from "@/components/ui/button";
import { Card, SectionTitle, Skeleton } from "@/components/ui/card";
import { ErrorBox } from "@/components/ui/form";
import { errorText } from "@/lib/errors";
import { formatPaise } from "@/lib/format";
import { cn } from "@/lib/utils";

// Never colour alone: every result carries an icon and a word (CLAUDE.md rule 7).
export const SCHEME_STYLE: Record<SchemeResult, { icon: LucideIcon; cls: string; rail: string }> = {
  eligible: { icon: CheckCircle2, cls: "bg-emerald-50 text-emerald-800 ring-emerald-200", rail: "bg-emerald-500" },
  maybe: { icon: AlertTriangle, cls: "bg-amber-50 text-amber-800 ring-amber-200", rail: "bg-amber-400" },
  not_eligible: { icon: XCircle, cls: "bg-red-50 text-red-800 ring-red-200", rail: "bg-red-400" },
};

export function SchemeBadge({ result }: { result: SchemeResult }) {
  const { t } = useTranslation();
  const { icon: Icon, cls } = SCHEME_STYLE[result];
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-bold ring-1", cls)}>
      <Icon className="h-4 w-4" aria-hidden /> {t(`scheme.result.${result}`)}
    </span>
  );
}

type Props = { planId: string; data: PlanData; flush: () => Promise<boolean>; replace: (p: PlanOut) => void };

/** FR-8: schemes the plan may get, why, and one-tap "use this scheme". */
export function SchemesPanel({ planId, data, flush, replace }: Props) {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  // Re-match when the inputs that matter change (the key carries them; the server reads the saved plan).
  const raw = JSON.stringify([data.details.applicant_type, data.details.unit_status, data.funding, data.capital, data.running, data.production]);
  const [sig, setSig] = useState(raw);
  useEffect(() => { const h = setTimeout(() => setSig(raw), 1500); return () => clearTimeout(h); }, [raw]);
  const q = useQuery({
    queryKey: ["schemes", planId, sig],
    queryFn: async () => { await flush(); return api<SchemeMatch[]>(`/plans/${planId}/schemes`); },
    placeholderData: (prev) => prev,
  });
  const onDone = (p: PlanOut) => {
    replace(p);
    qc.invalidateQueries({ queryKey: ["schemes", planId] });
    qc.invalidateQueries({ queryKey: ["plans"] });
  };
  const onErr = (e: unknown) => toast.error(errorText(e, i18n.language, t));
  const apply = useMutation({
    mutationFn: async (s: SchemeMatch) => {
      if (!(await flush())) throw new Error("save");
      return api<PlanOut>(`/plans/${planId}/schemes/${s.scheme_id}/apply`, { method: "POST" });
    },
    onSuccess: (p) => { onDone(p); toast.success(t("scheme.appliedToast")); },
    onError: onErr,
  });
  const remove = useMutation({
    mutationFn: async () => {
      if (!(await flush())) throw new Error("save");
      return api<PlanOut>(`/plans/${planId}/schemes/apply`, { method: "DELETE" });
    },
    onSuccess: onDone,
    onError: onErr,
  });
  const busy = apply.isPending || remove.isPending;

  return (
    <section className="space-y-3">
      <SectionTitle icon={HandCoins}>{t("scheme.title")}</SectionTitle>
      <p className="text-stone-600">{t("scheme.hint")}</p>
      {q.isError && <ErrorBox error={q.error} />}
      {q.isPending && <div className="space-y-3"><Skeleton className="h-28" /><Skeleton className="h-28" /></div>}
      {q.data?.map((s) => (
        <SchemeCard key={s.scheme_id} s={s} busy={busy}
          onApply={() => apply.mutate(s)} onRemove={() => remove.mutate()} />
      ))}
      <p className="flex items-start gap-2 text-sm text-stone-500">
        <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden /> {t("scheme.disclaimer")}
      </p>
    </section>
  );
}

function SchemeCard({ s, busy, onApply, onRemove }: { s: SchemeMatch; busy: boolean; onApply: () => void; onRemove: () => void }) {
  const { t, i18n } = useTranslation();
  const en = i18n.language === "en";
  const [open, setOpen] = useState(false);
  const name = en ? s.name_en : s.name_mr;
  const desc = en ? s.description_en : s.description_mr;
  const msg = (m: { message_en: string; message_mr: string }) => (en ? m.message_en : m.message_mr);

  return (
    <Card className={cn("relative overflow-hidden p-4 pl-5", s.applied && "ring-2 ring-brand-500")}>
      <span className={cn("absolute inset-y-0 left-0 w-1.5", SCHEME_STYLE[s.result].rail)} aria-hidden />
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h3 className="font-display text-lg font-bold leading-snug">{name}</h3>
          {desc && <p className="text-sm text-stone-600">{desc}</p>}
        </div>
        <div className="flex flex-wrap gap-1.5">
          {s.applied && (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-grad px-3 py-1 text-sm font-bold text-white">
              <CheckCircle2 className="h-4 w-4" aria-hidden /> {t("scheme.applied")}
            </span>
          )}
          <SchemeBadge result={s.result} />
        </div>
      </div>

      {s.subsidy_amount > 0 && s.result !== "not_eligible" && (
        <p className="mt-3 flex items-center gap-2 rounded-xl bg-marigold-50 p-3 font-semibold text-marigold-900">
          <BadgeIndianRupee className="h-5 w-5 shrink-0" aria-hidden />
          {t("scheme.benefit", { amount: formatPaise(s.subsidy_amount) })}
        </p>
      )}
      {s.reasons.length > 0 && (
        <ul className="mt-3 space-y-1.5">
          {s.reasons.map((r, i) => (
            <li key={i} className={cn("flex items-start gap-2 rounded-xl p-2.5 text-sm font-medium",
              s.result === "not_eligible" ? "bg-red-50 text-red-900" : "bg-amber-50 text-amber-900")}>
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden /> {msg(r)}
            </li>
          ))}
        </ul>
      )}
      {s.notes.filter((n) => n.code !== "subsidy").map((n, i) => (
        <p key={i} className="mt-2 flex items-start gap-2 text-sm text-sky-900">
          <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden /> {msg(n)}
        </p>
      ))}

      <div className="mt-3 flex flex-wrap gap-2">
        {s.applied ? (
          <Button type="button" variant="outline" disabled={busy} onClick={onRemove}>
            <Undo2 className="h-5 w-5" aria-hidden /> {t("scheme.remove")}
          </Button>
        ) : s.result === "eligible" && s.subsidy_amount > 0 ? (
          <Button type="button" variant="accent" disabled={busy} onClick={onApply}>
            <HandCoins className="h-5 w-5" aria-hidden /> {t("scheme.apply")}
          </Button>
        ) : null}
        <Button type="button" variant="ghost" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
          <FileText className="h-5 w-5" aria-hidden /> {t("scheme.documents", { count: s.documents.length })}
          <ChevronDown className={cn("h-4 w-4 transition", open && "rotate-180")} aria-hidden />
        </Button>
        {s.official_url && (
          <a href={s.official_url} target="_blank" rel="noopener noreferrer"
            className="inline-flex min-h-touch items-center gap-1.5 rounded-xl px-3 text-sm font-semibold text-brand-800 hover:bg-brand-50">
            <ExternalLink className="h-4 w-4" aria-hidden /> {t("scheme.official")}
          </a>
        )}
      </div>
      {open && (
        <ol className="mt-2 list-decimal space-y-1 rounded-xl bg-stone-50 p-3 pl-8 text-sm">
          {s.documents.map((d, i) => <li key={i}>{en ? d.name_en : d.name_mr}</li>)}
        </ol>
      )}
    </Card>
  );
}
