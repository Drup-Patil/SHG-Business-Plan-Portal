import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Bell, BellOff, CheckCheck, CircleDot, MessageSquare, RefreshCcw } from "lucide-react";
import { api, post } from "@/api/client";
import type { AppNotification, Page } from "@/api/types";
import { PageTitle } from "@/components/PageTitle";
import { Pager } from "@/components/Pager";
import { Button } from "@/components/ui/button";
import { Card, CardSkeletons } from "@/components/ui/card";
import { ErrorBox } from "@/components/ui/form";
import { formatDate } from "@/lib/format";
import { cn } from "@/lib/utils";

const SIZE = 20;

export function NotificationsPage() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [page, setPage] = useState(1);
  const q = useQuery({
    queryKey: ["notifications", "list", page],
    queryFn: () => api<Page<AppNotification>>(`/notifications?page=${page}&size=${SIZE}`),
  });
  const refresh = () => qc.invalidateQueries({ queryKey: ["notifications"] });
  const readAll = useMutation({ mutationFn: () => post<void>("/notifications/read-all"), onSuccess: refresh });
  const open = async (n: AppNotification) => {
    if (!n.read_at) { await post<void>(`/notifications/${n.id}/read`).catch(() => undefined); refresh(); }
    if (n.link) navigate(n.link);
  };
  const unread = q.data?.items.some((n) => !n.read_at);

  return (
    <section>
      <PageTitle title={t("notif.title")} subtitle={q.data ? t("notif.count", { count: q.data.total }) : undefined}>
        {unread && (
          <Button variant="outline" disabled={readAll.isPending} onClick={() => readAll.mutate()}>
            <CheckCheck className="h-5 w-5" aria-hidden /> {t("notif.readAll")}
          </Button>
        )}
      </PageTitle>
      {q.isPending ? <CardSkeletons count={3} /> : q.isError ? <ErrorBox error={q.error} /> : q.data.total === 0 ? (
        <Card className="flex flex-col items-center gap-3 p-10 text-center">
          <BellOff className="h-12 w-12 text-stone-400" aria-hidden />
          <p className="text-stone-600">{t("notif.none")}</p>
        </Card>
      ) : (
        <>
          <ul className="space-y-2">
            {q.data.items.map((n) => {
              const Icon = n.type === "comment" ? MessageSquare : n.type === "status" ? RefreshCcw : Bell;
              return (
                <li key={n.id}>
                  <button type="button" onClick={() => open(n)} className="w-full text-left">
                    <Card interactive className={cn("flex min-h-touch items-center gap-3 p-4", !n.read_at && "ring-2 ring-brand-200")}>
                      <span className={cn("flex h-11 w-11 shrink-0 items-center justify-center rounded-xl",
                        n.read_at ? "bg-stone-100 text-stone-500" : "bg-brand-grad text-white")}>
                        <Icon className="h-5 w-5" aria-hidden />
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className={cn("block", !n.read_at && "font-semibold")}>{i18n.language === "en" ? n.title_en : n.title_mr}</span>
                        <span className="text-sm text-stone-500">{formatDate(n.created_at)}</span>
                      </span>
                      {!n.read_at && (
                        <span className="flex shrink-0 items-center gap-1 text-xs font-bold text-brand-700">
                          <CircleDot className="h-4 w-4" aria-hidden /> {t("notif.new")}
                        </span>
                      )}
                    </Card>
                  </button>
                </li>
              );
            })}
          </ul>
          <Pager page={page} size={SIZE} total={q.data.total} onPage={setPage} />
        </>
      )}
    </section>
  );
}
