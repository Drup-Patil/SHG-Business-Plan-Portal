import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { AlertCircle, Loader2 } from "lucide-react";
import { errorText } from "@/lib/errors";
import { buttonVariants } from "./button";

export const inputCls =
  "w-full min-h-touch rounded-xl border border-stone-200 bg-white px-3.5 text-base shadow-[inset_0_1px_2px_rgb(15_31_24/0.05)] transition placeholder:text-stone-400 hover:border-stone-300 focus:border-brand-500 focus:outline-none focus:ring-4 focus:ring-brand-100 disabled:bg-stone-100 disabled:text-stone-500";
export const btnPrimary = buttonVariants({ variant: "primary" });
export const btnSecondary = buttonVariants({ variant: "outline" });

/** One question per row: label on top, big input, error below (error is an i18n key). */
export function Field({ label, error, hint, children }: {
  label: string; error?: string; hint?: string; children: ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <label className="block space-y-1.5">
      <span className="text-sm font-semibold text-ink-soft">{label}</span>
      {children}
      {hint && <span className="block text-sm text-stone-500">{hint}</span>}
      {error && (
        <span className="flex items-center gap-1 text-sm font-medium text-red-700" role="alert">
          <AlertCircle className="h-4 w-4" aria-hidden /> {t(error)}
        </span>
      )}
    </label>
  );
}

/** ₹-prefixed money input wrapper. */
export function Rupee({ children }: { children: ReactNode }) {
  return (
    <div className="relative">
      <span className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-base font-semibold text-stone-500">₹</span>
      <div className="[&>input]:pl-9">{children}</div>
    </div>
  );
}

export function Loading() {
  const { t } = useTranslation();
  return (
    <p className="flex items-center justify-center gap-2 py-12 text-stone-500" role="status">
      <Loader2 className="h-6 w-6 animate-spin text-brand-600" aria-hidden /> {t("common.loading")}
    </p>
  );
}

export function ErrorBox({ error }: { error: unknown }) {
  const { t, i18n } = useTranslation();
  return (
    <p className="flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 p-4 text-red-800" role="alert">
      <AlertCircle className="h-5 w-5 shrink-0" aria-hidden /> {errorText(error, i18n.language, t)}
    </p>
  );
}
