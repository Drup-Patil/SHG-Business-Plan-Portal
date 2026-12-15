import type { TFunction } from "i18next";
import { ApiError } from "@/api/client";

/** Picks the backend's Marathi/English message, or a translated fallback. */
export function errorText(err: unknown, lang: string, t: TFunction): string {
  if (err instanceof ApiError) {
    const msg = lang === "en" ? err.message_en : err.message_mr;
    if (msg) return msg;
  }
  return t("errors.network");
}
