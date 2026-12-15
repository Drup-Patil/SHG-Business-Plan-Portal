import { useState } from "react";
import { Link } from "react-router-dom";
import * as D from "@radix-ui/react-dialog";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import {
  Banknote, BadgeCheck, CheckCircle2, CircleDot, Eye, GitBranch, HelpCircle, Landmark, MessageSquare, Reply, Send,
  Undo2, XCircle, type LucideIcon,
} from "lucide-react";
import { api, post } from "@/api/client";
import type { Branch, Page, PlanAction, PlanComment, PlanEvent, PlanOut, VersionCard } from "@/api/types";
import { useAuth } from "@/features/auth/AuthContext";
import { Button } from "@/components/ui/button";
import { Card, SectionTitle } from "@/components/ui/card";
import { Field, inputCls } from "@/components/ui/form";
import { errorText } from "@/lib/errors";
import { formatDate, formatPaise } from "@/lib/format";
import { cn } from "@/lib/utils";
import { MoneyInput } from "./inputs";
import { StatusBadge, ViabilityBadge } from "./ViabilityBadge";

type Need = "remark" | "branch" | "amount" | "on_date";
const ACTION_UI: Record<PlanAction, { icon: LucideIcon; variant: "primary" | "accent" | "outline" | "danger"; needs: Need[]; note?: boolean }> = {
  submit: { icon: Send, variant: "accent", needs: [], note: true },
  return: { icon: Undo2, variant: "outline", needs: ["remark"] },
  approve: { icon: CheckCircle2, variant: "primary", needs: [], note: true },
  send_to_bank: { icon: Landmark, variant: "accent", needs: ["branch"], note: true },
  start_review: { icon: Eye, variant: "primary", needs: [] },
  raise_query: { icon: HelpCircle, variant: "outline", needs: ["remark"] },
  answer_query: { icon: Reply, variant: "accent", needs: ["remark"] },
  sanction: { icon: BadgeCheck, variant: "primary", needs: ["amount", "on_date"], note: true },
  reject: { icon: XCircle, variant: "danger", needs: ["remark"] },
  disburse: { icon: Banknote, variant: "accent", needs: ["amount", "on_date"], note: true },
};
const today = () => new Date().toISOString().slice(0, 10);

/** Refreshes everything a status change or comment touches. */
function useRefresh(planId: string) {
  const qc = useQueryClient();
  return (p?: PlanOut) => {
    if (p) qc.setQueryData(["plan", planId], p);
    for (const k of ["timeline", "comments", "versions", "plans", "notifications", "schemes"]) {
      qc.invalidateQueries({ queryKey: [k] });
    }
  };
}

// ---------- next-step card with action buttons (FR-10.1-10.4) ----------
export function WorkflowActions({ plan }: { plan: PlanOut }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState<PlanAction | null>(null);
  return (
    <Card className="space-y-3 p-5">
      <div className="flex flex-wrap items-center gap-2">
        <SectionTitle icon={CircleDot} className="text-lg">{t("wf.nextStep")}</SectionTitle>
        <StatusBadge status={plan.status} />
      </div>
      <p className="text-stone-600">{t(`wf.statusHelp.${plan.status}`)}</p>
      {plan.status === "bank_query" && plan.editable && <p className="rounded-xl bg-amber-50 p-3 text-sm font-medium text-amber-900">{t("wf.queryEditHint")}</p>}
      {plan.sanctioned_amount != null && (
        <p className="text-sm">{t("wf.sanctionedLine", { amount: formatPaise(plan.sanctioned_amount), date: plan.sanctioned_on ? formatDate(plan.sanctioned_on) : "—" })}</p>
      )}
      {plan.disbursed_amount != null && (
        <p className="text-sm">{t("wf.disbursedLine", { amount: formatPaise(plan.disbursed_amount), date: plan.disbursed_on ? formatDate(plan.disbursed_on) : "—" })}</p>
      )}
      {plan.actions.length > 0 && (
        <div className="grid gap-2 sm:grid-cols-2">
          {plan.actions.map((a) => {
            const { icon: Icon, variant } = ACTION_UI[a];
            return (
              <Button key={a} variant={variant} size="lg" onClick={() => setOpen(a)}>
                <Icon className="h-5 w-5" aria-hidden /> {t(`wf.action.${a}`)}
              </Button>
            );
          })}
        </div>
      )}
      {open && <ActionDialog plan={plan} action={open} onClose={() => setOpen(null)} />}
    </Card>
  );
}

function ActionDialog({ plan, action, onClose }: { plan: PlanOut; action: PlanAction; onClose: () => void }) {
  const { t, i18n } = useTranslation();
  const ui = ACTION_UI[action];
  const refresh = useRefresh(plan.id);
  const [remark, setRemark] = useState("");
  const [branch, setBranch] = useState(plan.bank_branch_id ?? "");
  const [amount, setAmount] = useState(
    action === "disburse" ? plan.sanctioned_amount ?? 0 : action === "sanction" ? plan.data.funding.bank_loan.amount : 0);
  const [onDate, setOnDate] = useState(today());
  const branches = useQuery({
    queryKey: ["branches"], enabled: ui.needs.includes("branch"),
    queryFn: () => api<Page<Branch>>("/bank-branches?size=200"),
  });
  const m = useMutation({
    mutationFn: () => post<PlanOut>(`/plans/${plan.id}/status`, {
      action, remark: remark.trim() || null,
      branch: ui.needs.includes("branch") ? branch : null,
      amount: ui.needs.includes("amount") ? amount : null,
      on_date: ui.needs.includes("on_date") ? onDate : null,
    }),
    onSuccess: (p) => { refresh(p); toast.success(t(`plan.status.${p.status}`)); onClose(); },
    onError: (e) => toast.error(errorText(e, i18n.language, t)),
  });
  // BRD: a Red plan goes to the bank only with the CRP's reason.
  const redOverride = action === "send_to_bank" && plan.viability === "red";
  const ready = (!(ui.needs.includes("remark") || redOverride) || remark.trim().length > 0)
    && (!ui.needs.includes("branch") || !!branch)
    && (!ui.needs.includes("amount") || amount > 0)
    && (!ui.needs.includes("on_date") || !!onDate);
  const Icon = ui.icon;

  return (
    <D.Root open onOpenChange={(o) => !o && onClose()}>
      <D.Portal>
        <D.Overlay className="fixed inset-0 z-50 bg-stone-950/50 backdrop-blur-sm" />
        <D.Content className="fixed left-1/2 top-1/2 z-50 max-h-[90vh] w-[calc(100%-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 space-y-4 overflow-y-auto rounded-2xl bg-white p-6 shadow-lift">
          <div className="flex items-start gap-3">
            <span className={cn("flex h-12 w-12 shrink-0 items-center justify-center rounded-full",
              ui.variant === "danger" ? "bg-red-50 text-red-600" : "bg-brand-50 text-brand-700")}>
              <Icon className="h-6 w-6" aria-hidden />
            </span>
            <div>
              <D.Title className="font-display text-lg font-bold">{t(`wf.action.${action}`)}</D.Title>
              <D.Description className="text-sm text-stone-600">{t(`wf.confirm.${action}`)}</D.Description>
            </div>
          </div>
          {ui.needs.includes("branch") && (
            <Field label={t("wf.branch")}>
              <select className={inputCls} value={branch} onChange={(e) => setBranch(e.target.value)}>
                <option value="">{t("wf.chooseBranch")}</option>
                {branches.data?.items.map((b) => <option key={b.id} value={b.id}>{b.bank_name} – {b.branch_name} ({b.ifsc})</option>)}
              </select>
            </Field>
          )}
          {ui.needs.includes("amount") && (
            <Field label={t(action === "disburse" ? "wf.disbursedAmount" : "wf.sanctionedAmount")}>
              <MoneyInput value={amount} onChange={setAmount} />
            </Field>
          )}
          {ui.needs.includes("on_date") && (
            <Field label={t("wf.date")}>
              <input type="date" className={inputCls} value={onDate} max={today()} onChange={(e) => setOnDate(e.target.value)} />
            </Field>
          )}
          {redOverride && (
            <p className="flex items-start gap-2 rounded-xl bg-red-50 p-3 text-sm font-medium text-red-900">
              <XCircle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden /> {t("wf.redOverride")}
            </p>
          )}
          {(ui.needs.includes("remark") || ui.note) && (
            <Field label={t(redOverride ? "wf.redReason" : ui.needs.includes("remark") ? `wf.remarkLabel.${action}` : "wf.noteOptional")}>
              <textarea rows={3} className={cn(inputCls, "py-3")} value={remark} maxLength={2000} onChange={(e) => setRemark(e.target.value)} />
            </Field>
          )}
          <div className="grid grid-cols-2 gap-3">
            <D.Close asChild><Button variant="outline">{t("common.cancel")}</Button></D.Close>
            <Button variant={ui.variant === "danger" ? "danger" : "primary"} disabled={!ready || m.isPending} onClick={() => m.mutate()}>
              {t("wf.confirmBtn")}
            </Button>
          </div>
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}

// ---------- timeline (FR-10.5) ----------
export function Timeline({ planId }: { planId: string }) {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["timeline", planId], queryFn: () => api<PlanEvent[]>(`/plans/${planId}/timeline`) });
  if (!q.data?.length) return null;
  return (
    <Card className="p-5">
      <SectionTitle icon={GitBranch} className="mb-4">{t("wf.timeline")}</SectionTitle>
      <ol className="relative space-y-4 border-l-2 border-brand-100 pl-5">
        {[...q.data].reverse().map((e, i) => (
          <li key={e.id} className="relative">
            <span className={cn("absolute -left-[27px] top-1 h-3.5 w-3.5 rounded-full ring-4 ring-white", i === 0 ? "bg-marigold-500" : "bg-brand-500")} aria-hidden />
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={e.to_status} />
              <span className="text-sm text-stone-500">{formatDate(e.event_at)}</span>
            </div>
            <p className="mt-1 text-sm text-stone-700">{e.actor_name} · {t(`roles.${e.actor_role}`)}</p>
            {e.amount != null && <p className="text-sm font-semibold">{formatPaise(e.amount)}</p>}
            {e.remark && <p className="mt-1 rounded-xl bg-stone-50 p-2.5 text-sm">“{e.remark}”</p>}
          </li>
        ))}
      </ol>
    </Card>
  );
}

// ---------- comments (FR-10.2) ----------
function useComments(planId: string) {
  return useQuery({ queryKey: ["comments", planId], queryFn: () => api<PlanComment[]>(`/plans/${planId}/comments`) });
}
const COMMENTERS = new Set(["crp", "shg_leader", "bank_officer"]);
export const COMMENT_STEPS = ["details", "capital", "running", "production", "sales", "funding", "market", "risks", "licences"];

export function Comments({ plan }: { plan: PlanOut }) {
  const { t, i18n } = useTranslation();
  const { me } = useAuth();
  const q = useComments(plan.id);
  const refresh = useRefresh(plan.id);
  const [body, setBody] = useState("");
  const [step, setStep] = useState("");
  const add = useMutation({
    mutationFn: () => post<PlanComment>(`/plans/${plan.id}/comments`, { body: body.trim(), step_key: step || null }),
    onSuccess: () => { setBody(""); setStep(""); refresh(); },
    onError: (e) => toast.error(errorText(e, i18n.language, t)),
  });
  const canWrite = !!me && COMMENTERS.has(me.role);
  return (
    <Card id="comments" className="space-y-3 p-5">
      <SectionTitle icon={MessageSquare}>{t("wf.comments")}</SectionTitle>
      {q.data?.length === 0 && <p className="text-stone-500">{t("wf.noComments")}</p>}
      <ul className="space-y-2">
        {q.data?.map((c) => <CommentItem key={c.id} c={c} plan={plan} />)}
      </ul>
      {canWrite && (
        <div className="space-y-2 border-t border-stone-100 pt-3">
          <select className={inputCls} value={step} aria-label={t("wf.aboutStep")} onChange={(e) => setStep(e.target.value)}>
            <option value="">{t("wf.wholePlan")}</option>
            {COMMENT_STEPS.map((s) => <option key={s} value={s}>{t(`plan.step.${s}`)}</option>)}
          </select>
          <textarea rows={2} className={cn(inputCls, "py-3")} placeholder={t("wf.commentPlaceholder")} value={body}
            maxLength={2000} onChange={(e) => setBody(e.target.value)} />
          <Button disabled={!body.trim() || add.isPending} onClick={() => add.mutate()}>
            <Send className="h-5 w-5" aria-hidden /> {t("wf.addComment")}
          </Button>
        </div>
      )}
    </Card>
  );
}

function CommentItem({ c, plan }: { c: PlanComment; plan: PlanOut }) {
  const { t, i18n } = useTranslation();
  const { me } = useAuth();
  const refresh = useRefresh(plan.id);
  const resolve = useMutation({
    mutationFn: () => post<void>(`/plans/${plan.id}/comments/${c.id}/resolve`),
    onSuccess: () => refresh(),
    onError: (e) => toast.error(errorText(e, i18n.language, t)),
  });
  const canResolve = !c.resolved && (me?.role === "crp" || me?.role === "shg_leader");
  return (
    <li className={cn("rounded-xl p-3 ring-1", c.resolved ? "bg-stone-50 text-stone-500 ring-stone-100" : "bg-sky-50/60 ring-sky-100")}>
      <div className="flex flex-wrap items-center gap-x-2 text-sm">
        <strong>{c.author_name}</strong><span className="text-stone-500">{t(`roles.${c.author_role}`)} · {formatDate(c.created_at)} · v{c.version_no}</span>
        {c.step_key && <span className="rounded-full bg-white px-2 py-0.5 text-xs font-semibold ring-1 ring-stone-200">{t(`plan.step.${c.step_key}`)}</span>}
      </div>
      <p className="mt-1 whitespace-pre-line">{c.body}</p>
      <div className="mt-1 flex items-center gap-2">
        {c.resolved ? (
          <span className="inline-flex items-center gap-1 text-sm font-semibold text-emerald-700"><CheckCircle2 className="h-4 w-4" aria-hidden /> {t("wf.resolved")}</span>
        ) : canResolve && (
          <Button variant="ghost" disabled={resolve.isPending} onClick={() => resolve.mutate()}>
            <CheckCircle2 className="h-4 w-4" aria-hidden /> {t("wf.markResolved")}
          </Button>
        )}
      </div>
    </li>
  );
}

/** Open comments on one wizard step, shown at the top of that step. */
export function StepComments({ planId, step }: { planId: string; step: string }) {
  const { t } = useTranslation();
  const q = useComments(planId);
  const open = q.data?.filter((c) => c.step_key === step && !c.resolved) ?? [];
  if (!open.length) return null;
  return (
    <div className="space-y-2 rounded-2xl bg-sky-50 p-4 ring-1 ring-sky-200">
      <p className="flex items-center gap-2 font-semibold text-sky-900"><MessageSquare className="h-5 w-5" aria-hidden /> {t("wf.stepComments", { count: open.length })}</p>
      {open.map((c) => (
        <p key={c.id} className="rounded-xl bg-white p-3 text-sm"><strong>{c.author_name}:</strong> {c.body}</p>
      ))}
      <Link to={`/plans/${planId}#comments`} className="inline-block text-sm font-semibold text-sky-900 underline">{t("wf.seeAllComments")}</Link>
    </div>
  );
}

// ---------- versions (FR-10.6) ----------
export function Versions({ planId }: { planId: string }) {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["versions", planId], queryFn: () => api<VersionCard[]>(`/plans/${planId}/versions`) });
  if (!q.data || q.data.length < 2) return null;
  return (
    <Card className="p-5">
      <SectionTitle icon={GitBranch} className="mb-3">{t("wf.versions")}</SectionTitle>
      <ul className="divide-y divide-stone-100">
        {q.data.map((v) => (
          <li key={v.version_no}>
            <Link to={v.current ? `/plans/${planId}` : `/plans/${planId}/v/${v.version_no}`}
              className="flex min-h-touch flex-wrap items-center gap-2 py-2 hover:bg-stone-50">
              <strong className="w-10">v{v.version_no}</strong>
              <span className="text-sm text-stone-500">{formatDate(v.created_at)}{v.created_by_name ? ` · ${v.created_by_name}` : ""}</span>
              <ViabilityBadge level={v.viability} />
              {v.total_project_cost != null && <span className="text-sm tabular-nums">{formatPaise(v.total_project_cost)}</span>}
              <span className="ml-auto text-sm font-semibold text-brand-800">{v.current ? t("wf.current") : t("wf.view")}</span>
            </Link>
          </li>
        ))}
      </ul>
    </Card>
  );
}
