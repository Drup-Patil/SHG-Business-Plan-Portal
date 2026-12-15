import type { HTMLAttributes, ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";

/** Base surface: soft layered shadow, hairline ring, optional hover lift. */
export function Card({ className, interactive, ...p }: HTMLAttributes<HTMLDivElement> & { interactive?: boolean }) {
  return (
    <div
      className={cn(
        "relative rounded-2xl bg-white shadow-card ring-1 ring-stone-900/[0.06]",
        interactive && "transition duration-300 ease-out hover:-translate-y-1 hover:shadow-lift hover:ring-brand-500/25",
        className,
      )}
      {...p}
    />
  );
}

export function SectionTitle({ icon: Icon, children, className }: {
  icon?: React.ComponentType<{ className?: string }>; children: ReactNode; className?: string;
}) {
  return (
    <h2 className={cn("flex items-center gap-2.5 text-base font-bold text-ink sm:text-lg", className)}>
      {Icon && (
        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-brand-50 to-brand-100 text-brand-700 ring-1 ring-brand-200/60">
          <Icon className="h-4 w-4" aria-hidden />
        </span>
      )}
      {children}
    </h2>
  );
}

export const TONES = {
  brand: "from-brand-500 to-brand-700",
  saffron: "from-marigold-400 to-marigold-600",
  sky: "from-sky-500 to-sky-700",
  emerald: "from-emerald-500 to-emerald-700",
  violet: "from-violet-500 to-violet-700",
  rose: "from-rose-500 to-rose-700",
  teal: "from-teal-500 to-teal-700",
} as const;
export type Tone = keyof typeof TONES;

/** Figure tile: gradient icon, label, big number, decorative rings and an accent line. */
export function StatCard({ icon: Icon, label, value, tone = "brand", hint, className }: {
  icon: LucideIcon; label: string; value?: ReactNode; tone?: Tone; hint?: string; className?: string;
}) {
  const g = TONES[tone];
  return (
    <Card className={cn("group overflow-hidden p-4", className)}>
      <span className={cn("pointer-events-none absolute -right-10 -top-10 h-32 w-32 rounded-full bg-gradient-to-br opacity-[0.07]", g)} aria-hidden />
      <span className={cn("pointer-events-none absolute -right-3 -top-3 h-14 w-14 rounded-full bg-gradient-to-br opacity-[0.10]", g)} aria-hidden />
      <div className="relative flex items-center gap-2.5">
        <span className={cn("flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br text-white shadow-md transition group-hover:scale-105", g)}>
          <Icon className="h-5 w-5" aria-hidden />
        </span>
        <p className="text-sm font-medium leading-tight text-ink-mute">{label}</p>
      </div>
      <div className="relative mt-2 font-display text-xl font-bold tabular-nums text-ink">
        {value === undefined ? <Skeleton className="h-8 w-20" /> : value}
      </div>
      {hint && <p className="relative text-xs text-ink-mute">{hint}</p>}
      <span className={cn("absolute inset-x-4 bottom-0 h-0.5 rounded-full bg-gradient-to-r opacity-60", g)} aria-hidden />
    </Card>
  );
}

/** Round arrow that fills on hover — used at the end of clickable cards. */
export function GoArrow({ className }: { className?: string }) {
  return (
    <span className={cn("flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-stone-100 text-ink-mute transition group-hover:bg-brand-600 group-hover:text-white", className)} aria-hidden>
      <svg viewBox="0 0 24 24" className="h-4 w-4 transition group-hover:translate-x-0.5" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12h14M13 6l6 6-6 6" /></svg>
    </span>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-shimmer rounded-xl bg-[linear-gradient(90deg,#ece9e1_25%,#f6f4ee_50%,#ece9e1_75%)] bg-[length:200%_100%]", className)} aria-hidden />;
}

export function CardSkeletons({ count = 4 }: { count?: number }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {Array.from({ length: count }).map((_, i) => (
        <Card key={i} className="space-y-3 p-4"><Skeleton className="h-6 w-2/3" /><Skeleton className="h-4 w-1/2" /><Skeleton className="h-16" /></Card>
      ))}
    </div>
  );
}
