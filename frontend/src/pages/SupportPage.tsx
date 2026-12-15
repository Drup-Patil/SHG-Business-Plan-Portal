import { useState } from "react";
import { useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { AlarmClock, CheckCircle2, CircleDot, Clock, LifeBuoy, MessageSquareReply, Send, XCircle, type LucideIcon } from "lucide-react";
import { api, patch, post } from "@/api/client";
import type { Page, Ticket, TicketStatus } from "@/api/types";
import { PageTitle } from "@/components/PageTitle";
import { Pager } from "@/components/Pager";
import { Button } from "@/components/ui/button";
import { Card, CardSkeletons, SectionTitle } from "@/components/ui/card";
import { ErrorBox, Field, inputCls } from "@/components/ui/form";
import { errorText } from "@/lib/errors";
import { formatDate } from "@/lib/format";
import { loc } from "@/lib/loc";
import { cn } from "@/lib/utils";

const SIZE = 20;
const STATUSES: TicketStatus[] = ["open", "in_progress", "resolved", "closed"];
const STATUS_UI: Record<TicketStatus, { icon: LucideIcon; cls: string }> = {
  open: { icon: CircleDot, cls: "bg-amber-50 text-amber-800" },
  in_progress: { icon: Clock, cls: "bg-sky-50 text-sky-800" },
  resolved: { icon: CheckCircle2, cls: "bg-emerald-50 text-emerald-800" },
  closed: { icon: XCircle, cls: "bg-stone-100 text-stone-600" },
};

function StatusPill({ s }: { s: TicketStatus }) {
  const { t } = useTranslation();
  const { icon: Icon, cls } = STATUS_UI[s];
  return <span className={cn("inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-bold", cls)}><Icon className="h-3.5 w-3.5" aria-hidden /> {t(`ticket.status.${s}`)}</span>;
}

/** 48-hour response timer (FR-12.7): time left, or overdue in red with an icon and a word. */
function Timer({ tk }: { tk: Ticket }) {
  const { t } = useTranslation();
  if (tk.first_response_at) return <span className="text-xs text-stone-500">{t("ticket.answered", { date: formatDate(tk.first_response_at) })}</span>;
  if (tk.status === "resolved" || tk.status === "closed") return null;
  const hours = Math.round((new Date(tk.due_at).getTime() - Date.now()) / 3_600_000);
  return tk.overdue || hours < 0 ? (
    <span className="inline-flex items-center gap-1 rounded-full bg-red-50 px-2.5 py-1 text-xs font-bold text-red-800"><AlarmClock className="h-3.5 w-3.5" aria-hidden /> {t("ticket.overdue", { hours: -hours })}</span>
  ) : (
    <span className={cn("inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-bold", hours <= 8 ? "bg-amber-50 text-amber-800" : "bg-stone-100 text-stone-700")}>
      <Clock className="h-3.5 w-3.5" aria-hidden /> {t("ticket.hoursLeft", { count: hours })}
    </span>
  );
}

/** Anyone: raise a ticket and see my tickets and replies. */
export function SupportPage() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [page, setPage] = useState(1);
  const q = useQuery({ queryKey: ["tickets", "mine", page], queryFn: () => api<Page<Ticket>>(`/support-tickets?page=${page}&size=${SIZE}`) });
  const send = useMutation({
    mutationFn: () => post<Ticket>("/support-tickets", { subject: subject.trim(), body: body.trim() }),
    onSuccess: () => { setSubject(""); setBody(""); qc.invalidateQueries({ queryKey: ["tickets"] }); toast.success(t("ticket.sent")); },
    onError: (e) => toast.error(errorText(e, i18n.language, t)),
  });
  return (
    <section className="space-y-5">
      <PageTitle title={t("ticket.title")} subtitle={t("ticket.subtitle")} />
      <Card className="space-y-3 p-5">
        <SectionTitle icon={LifeBuoy}>{t("ticket.new")}</SectionTitle>
        <Field label={t("ticket.subject")}><input className={inputCls} maxLength={200} value={subject} onChange={(e) => setSubject(e.target.value)} /></Field>
        <Field label={t("ticket.body")} hint={t("ticket.bodyHint")}><textarea rows={4} maxLength={4000} className={cn(inputCls, "py-3")} value={body} onChange={(e) => setBody(e.target.value)} /></Field>
        <Button size="lg" disabled={subject.trim().length < 3 || body.trim().length < 3 || send.isPending} onClick={() => send.mutate()}>
          <Send className="h-5 w-5" aria-hidden /> {t("ticket.send")}
        </Button>
      </Card>
      <SectionTitle>{t("ticket.mine")}</SectionTitle>
      {q.isPending ? <CardSkeletons count={2} /> : q.isError ? <ErrorBox error={q.error} /> : q.data.total === 0 ? (
        <p className="text-stone-500">{t("ticket.none")}</p>
      ) : (
        <>
          <ul className="space-y-3">
            {q.data.items.map((tk) => (
              <li key={tk.id}>
                <Card className="space-y-2 p-4">
                  <div className="flex flex-wrap items-center gap-2"><strong className="flex-1">{tk.subject}</strong><StatusPill s={tk.status} /></div>
                  <p className="whitespace-pre-line text-sm text-stone-700">{tk.body}</p>
                  <p className="text-xs text-stone-500">{formatDate(tk.created_at)}</p>
                  {tk.response ? (
                    <p className="rounded-xl bg-sky-50 p-3 text-sm text-sky-900"><MessageSquareReply className="mr-1 inline h-4 w-4" aria-hidden /><strong>{t("ticket.reply")}:</strong> {tk.response}</p>
                  ) : <p className="text-sm text-stone-500">{t("ticket.waiting")}</p>}
                </Card>
              </li>
            ))}
          </ul>
          <Pager page={page} size={SIZE} total={q.data.total} onPage={setPage} />
        </>
      )}
    </section>
  );
}

/** Admin: every ticket with the response timer; reply and change status. */
export function AdminTicketsPage() {
  const { t } = useTranslation();
  const { id } = useParams();
  const [status, setStatus] = useState("");
  const [overdue, setOverdue] = useState(false);
  const [page, setPage] = useState(1);
  const params = new URLSearchParams({ page: String(page), size: String(SIZE) });
  if (status) params.set("status", status);
  if (overdue) params.set("overdue_only", "true");
  const q = useQuery({ queryKey: ["tickets", "admin", params.toString()], queryFn: () => api<Page<Ticket>>(`/support-tickets?${params}`), refetchInterval: 60_000 });
  return (
    <section className="space-y-5">
      <PageTitle title={t("admin.tickets")} subtitle={q.data ? t("ticket.count", { count: q.data.total }) : undefined} back="/admin">
      </PageTitle>
      <Card className="grid gap-3 p-3 sm:grid-cols-[220px_1fr]">
        <select aria-label={t("ticket.statusLabel")} className={inputCls} value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
          <option value="">{t("ticket.allStatuses")}</option>
          {STATUSES.map((s) => <option key={s} value={s}>{t(`ticket.status.${s}`)}</option>)}
        </select>
        <label className="flex min-h-touch cursor-pointer items-center gap-3 rounded-xl px-3 font-medium">
          <input type="checkbox" className="h-6 w-6 accent-brand-700" checked={overdue} onChange={() => { setOverdue(!overdue); setPage(1); }} />
          <AlarmClock className="h-5 w-5 text-red-700" aria-hidden /> {t("ticket.overdueOnly")}
        </label>
      </Card>
      {q.isPending ? <CardSkeletons count={3} /> : q.isError ? <ErrorBox error={q.error} /> : q.data.total === 0 ? (
        <p className="text-stone-500">{t("ticket.none")}</p>
      ) : (
        <>
          <ul className="space-y-3">{q.data.items.map((tk) => <AdminTicket key={tk.id} tk={tk} focus={tk.id === id} />)}</ul>
          <Pager page={page} size={SIZE} total={q.data.total} onPage={setPage} />
        </>
      )}
    </section>
  );
}

function AdminTicket({ tk, focus }: { tk: Ticket; focus: boolean }) {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [reply, setReply] = useState(tk.response ?? "");
  const [st, setSt] = useState<TicketStatus>(tk.status);
  const save = useMutation({
    mutationFn: () => patch<Ticket>(`/support-tickets/${tk.id}`, { response: reply.trim() && reply.trim() !== tk.response ? reply.trim() : null, status: st !== tk.status ? st : null }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["tickets"] }); toast.success(t("adm.saved")); },
    onError: (e) => toast.error(errorText(e, i18n.language, t)),
  });
  const changed = (reply.trim() && reply.trim() !== tk.response) || st !== tk.status;
  return (
    <li>
      <Card className={cn("space-y-3 p-4", tk.overdue && "ring-2 ring-red-300", focus && "ring-2 ring-brand-500")}>
        <div className="flex flex-wrap items-center gap-2">
          <strong className="flex-1">{tk.subject}</strong>
          <Timer tk={tk} />
          <StatusPill s={tk.status} />
        </div>
        <p className="text-sm text-stone-600">{tk.raised_by_name} · {t(`roles.${tk.raised_by_role}`)}{tk.gp_name_mr ? ` · ${loc(tk, "gp_name", i18n.language)}` : ""} · {formatDate(tk.created_at)}</p>
        <p className="whitespace-pre-line">{tk.body}</p>
        <div className="grid gap-2 sm:grid-cols-[1fr_200px]">
          <textarea rows={2} aria-label={t("ticket.reply")} placeholder={t("ticket.replyPlaceholder")} className={cn(inputCls, "py-3")} value={reply} onChange={(e) => setReply(e.target.value)} />
          <select aria-label={t("ticket.statusLabel")} className={inputCls} value={st} onChange={(e) => setSt(e.target.value as TicketStatus)}>
            {STATUSES.map((s) => <option key={s} value={s}>{t(`ticket.status.${s}`)}</option>)}
          </select>
        </div>
        <Button disabled={!changed || save.isPending} onClick={() => save.mutate()}><Send className="h-5 w-5" aria-hidden /> {t("ticket.saveReply")}</Button>
      </Card>
    </li>
  );
}
