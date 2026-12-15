import { useTranslation } from "react-i18next";
import { Gauge } from "lucide-react";
import type { Difficulty } from "@/api/types";
import { DIFFICULTY_STYLE } from "@/lib/templateIcons";

/** Colour always paired with an icon and a word. */
export function DifficultyBadge({ level }: { level: Difficulty }) {
  const { t } = useTranslation();
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-sm font-medium ring-1 ${DIFFICULTY_STYLE[level]}`}>
      <Gauge className="h-4 w-4" aria-hidden /> {t(`template.difficulty.${level}`)}
    </span>
  );
}
