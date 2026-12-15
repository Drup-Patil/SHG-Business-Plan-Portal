import { Sparkles } from "lucide-react";
import type { TemplateCategory } from "@/api/types";
import { CATEGORY_ICON, TEMPLATE_ICON } from "@/lib/templateIcons";
import { cn } from "@/lib/utils";

const TONES: Record<TemplateCategory, { bg: string; fg: string; blob: string }> = {
  food_processing: { bg: "from-marigold-100 via-marigold-50 to-orange-100", fg: "text-marigold-700", blob: "bg-marigold-200" },
  livestock: { bg: "from-amber-100 via-orange-50 to-amber-200", fg: "text-amber-800", blob: "bg-amber-200" },
  agri_allied: { bg: "from-brand-100 via-brand-50 to-lime-100", fg: "text-brand-700", blob: "bg-brand-200" },
  manufacturing: { bg: "from-sky-100 via-indigo-50 to-indigo-100", fg: "text-indigo-700", blob: "bg-sky-200" },
  textiles: { bg: "from-rose-100 via-pink-50 to-rose-200", fg: "text-rose-700", blob: "bg-rose-200" },
  services: { bg: "from-violet-100 via-purple-50 to-violet-200", fg: "text-violet-700", blob: "bg-violet-200" },
};

/** Illustrated header for a business template: soft gradient, blobs, large icon. */
export function CategoryArt({ category, code, className, large = false }: {
  category: TemplateCategory; code?: string; className?: string; large?: boolean;
}) {
  const tone = TONES[category];
  const Icon = (code && TEMPLATE_ICON[code]) || CATEGORY_ICON[category];
  return (
    <div className={cn("relative overflow-hidden bg-gradient-to-br", tone.bg, className)} aria-hidden>
      <span className={cn("absolute -right-6 -top-8 h-28 w-28 rounded-full opacity-70", tone.blob)} />
      <span className={cn("absolute -bottom-10 -left-6 h-24 w-24 rounded-full opacity-50", tone.blob)} />
      <span className="absolute left-1/2 top-1/2 h-20 w-20 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white/70 shadow-sm" />
      <Icon className={cn("absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 animate-float", tone.fg, large ? "h-14 w-14" : "h-11 w-11")} strokeWidth={1.75} />
      <Sparkles className={cn("absolute right-5 top-4 h-5 w-5 opacity-60", tone.fg)} />
    </div>
  );
}
