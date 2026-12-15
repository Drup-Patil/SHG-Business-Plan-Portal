import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Bell } from "lucide-react";
import { api } from "@/api/client";

/** Unread count, checked every minute from our own server (FR-10.7; no push service). */
export function NotificationBell() {
  const { t } = useTranslation();
  const q = useQuery({
    queryKey: ["notifications", "unread"],
    queryFn: () => api<{ unread: number }>("/notifications/unread-count"),
    refetchInterval: 60_000,
  });
  const n = q.data?.unread ?? 0;
  return (
    <Link to="/notifications" aria-label={t("notif.bellLabel", { count: n })}
      className="relative flex h-11 w-11 items-center justify-center rounded-full text-brand-800 ring-1 ring-stone-200 transition hover:bg-brand-50">
      <Bell className="h-5 w-5" aria-hidden />
      {n > 0 && (
        <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-marigold-500 px-1 text-xs font-bold text-white ring-2 ring-white">
          {n > 99 ? "99+" : n}
        </span>
      )}
    </Link>
  );
}
