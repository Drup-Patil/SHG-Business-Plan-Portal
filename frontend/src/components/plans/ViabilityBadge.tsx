import { useTranslation } from "react-i18next";
import { AlertTriangle, CheckCircle2, XCircle, type LucideIcon } from "lucide-react";
import type { Viability } from "@/api/types";
import { cn } from "@/lib/utils";

// Never colour alone: every level has an icon and a word (CLAUDE.md rule 7).
export const VIABILITY_STYLE: Record<Viability, { icon: LucideIcon; cls: string }> = {
  green: { icon: CheckCircle2, cls: "bg-emerald-50 text-emerald-800 ring-emerald-200" },
  yellow: { icon: AlertTriangle, cls: "bg-amber-50 text-amber-800 ring-amber-200" },
  red: { icon: XCircle, cls: "bg-red-50 text-red-800 ring-red-200" },
};

export function ViabilityBadge({ level, large, className }: { level: Viability | null; large?: boolean; className?: string }) {
  const { t } = useTranslation();
  if (!level) return null;
  const { icon: Icon, cls } = VIABILITY_STYLE[level];
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full font-bold ring-1", cls,
      large ? "px-4 py-2 text-lg" : "px-3 py-1 text-sm", className)}>
      <Icon className={large ? "h-6 w-6" : "h-4 w-4"} aria-hidden /> {t(`plan.viability.${level}`)}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const { t } = useTranslation();
  return <span className="rounded-full bg-stone-100 px-3 py-1 text-sm font-semibold text-stone-700">{t(`plan.status.${status}`)}</span>;
}
