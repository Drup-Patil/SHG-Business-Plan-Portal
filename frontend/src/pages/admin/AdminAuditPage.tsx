import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { ChevronDown, RotateCcw } from "lucide-react";
import { api } from "@/api/client";
import type { AuditRow, Page } from "@/api/types";
import { PageTitle } from "@/components/PageTitle";
import { Pager } from "@/components/Pager";
import { Button } from "@/components/ui/button";
import { Card, CardSkeletons } from "@/components/ui/card";
import { ErrorBox, Field, inputCls } from "@/components/ui/form";
import { cn } from "@/lib/utils";

const SIZE = 30;
const when = (iso: string) => new Date(iso).toLocaleString("en-IN", { dateStyle: "short", timeStyle: "short" });

/** FR-12.6: logins, data changes and exports. */
export function AdminAuditPage() {
  const { t } = useTranslation();
  const [action, setAction] = useState("");
  const [entity, setEntity] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [page, setPage] = useState(1);
  const filter = new URLSearchParams();
  if (action) filter.set("action", action);
  if (entity) filter.set("entity", entity);
  if (from) filter.set("date_from", from);
  if (to) filter.set("date_to", to);
  const params = new URLSearchParams(filter);
  params.set("page", String(page));
  params.set("size", String(SIZE));
  const facets = useQuery({ queryKey: ["audit-facets"], queryFn: () => api<{ actions: string[]; entities: string[] }>("/admin/audit-log/facets") });
  const q = useQuery({ queryKey: ["audit", params.toString()], queryFn: () => api<Page<AuditRow>>(`/admin/audit-log?${params}`), placeholderData: (p) => p });
  const reset = () => { setAction(""); setEntity(""); setFrom(""); setTo(""); setPage(1); };
  const on = <T,>(fn: (v: T) => void) => (v: T) => { fn(v); setPage(1); };

  return (
    <section>
      <PageTitle title={t("admin.audit")} subtitle={q.data ? t("audit.count", { count: q.data.total }) : undefined} back="/admin">
      </PageTitle>
      <Card className="mb-5 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-[1fr_1fr_160px_160px_auto]">
        <Field label={t("audit.action")}>
          <select className={inputCls} value={action} onChange={(e) => on(setAction)(e.target.value)}>
            <option value="">{t("audit.all")}</option>
            {facets.data?.actions.map((a) => <option key={a} value={a}>{t(`audit.act.${a}`, { defaultValue: a })}</option>)}
          </select>
        </Field>
        <Field label={t("audit.entity")}>
          <select className={inputCls} value={entity} onChange={(e) => on(setEntity)(e.target.value)}>
            <option value="">{t("audit.all")}</option>
            {facets.data?.entities.map((a) => <option key={a} value={a}>{a}</option>)}
          </select>
        </Field>
        <Field label={t("dash.from")}><input type="date" className={inputCls} value={from} onChange={(e) => on(setFrom)(e.target.value)} /></Field>
        <Field label={t("dash.to")}><input type="date" className={inputCls} value={to} onChange={(e) => on(setTo)(e.target.value)} /></Field>
        <div className="flex items-end"><Button variant="ghost" className="w-full" disabled={!filter.size} onClick={reset}><RotateCcw className="h-5 w-5" aria-hidden /> {t("dash.reset")}</Button></div>
      </Card>
      {q.isPending ? <CardSkeletons count={4} /> : q.isError ? <ErrorBox error={q.error} /> : (
        <>
          <ul className="space-y-2">{q.data.items.map((a) => <Entry key={a.id} a={a} />)}</ul>
          <Pager page={page} size={SIZE} total={q.data.total} onPage={setPage} />
        </>
      )}
    </section>
  );
}

function Entry({ a }: { a: AuditRow }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const has = !!(a.before || a.after);
  return (
    <li>
      <Card className="p-0">
        <button type="button" disabled={!has} aria-expanded={open} onClick={() => setOpen(!open)}
          className="flex min-h-touch w-full flex-wrap items-center gap-x-3 gap-y-1 p-3 text-left">
          <span className="w-32 shrink-0 font-mono text-xs text-stone-500">{when(a.at)}</span>
          <span className={cn("rounded-full px-2.5 py-0.5 text-xs font-bold",
            a.action.startsWith("login_failed") ? "bg-red-50 text-red-800" : a.action === "export" ? "bg-sky-50 text-sky-800" : "bg-brand-50 text-brand-800")}>
            {t(`audit.act.${a.action}`, { defaultValue: a.action })}
          </span>
          <span className="text-sm font-semibold">{a.entity}</span>
          <span className="min-w-0 flex-1 truncate text-sm text-stone-600">{a.actor_name ?? "—"}{a.actor_role ? ` · ${t(`roles.${a.actor_role}`)}` : ""}</span>
          {a.ip && <span className="font-mono text-xs text-stone-400">{a.ip}</span>}
          {has && <ChevronDown className={cn("h-4 w-4 shrink-0 transition", open && "rotate-180")} aria-hidden />}
        </button>
        {open && (
          <div className="grid gap-2 border-t border-stone-100 p-3 sm:grid-cols-2">
            {(["before", "after"] as const).map((k) => (
              <div key={k}>
                <p className="mb-1 text-xs font-semibold uppercase text-stone-500">{t(`audit.${k}`)}</p>
                <pre className="max-h-64 overflow-auto rounded-lg bg-stone-50 p-2 text-xs">{a[k] ? JSON.stringify(a[k], null, 2) : "—"}</pre>
              </div>
            ))}
          </div>
        )}
      </Card>
    </li>
  );
}
