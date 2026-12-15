import { useEffect, useState, type InputHTMLAttributes } from "react";
import { inputCls } from "@/components/ui/form";
import { cn } from "@/lib/utils";

type Base = Omit<InputHTMLAttributes<HTMLInputElement>, "value" | "onChange" | "type">;

/** Number input that keeps what the user types ("12.", "") and reports a parsed number.
 *  `scale` converts the shown number to the stored one (100 for rupees -> paise, 0.01 for % -> fraction). */
export function NumInput({ value, onChange, scale = 1, decimals = 2, className, ...rest }: Base & {
  value: number; onChange: (v: number) => void; scale?: number; decimals?: number;
}) {
  const shown = (v: number) => (v === 0 ? "" : String(+(v / scale).toFixed(decimals)));
  const [text, setText] = useState(shown(value));
  useEffect(() => {
    const parsed = Number(text || 0) * scale;
    if (Math.abs(parsed - value) > 1e-9 * Math.max(1, Math.abs(value))) setText(shown(value));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value]);
  return (
    <input {...rest} type="text" inputMode="decimal" placeholder={rest.placeholder ?? "0"}
      className={cn(inputCls, "tabular-nums", className)} value={text}
      onChange={(e) => {
        const v = e.target.value.replace(/[^0-9.]/g, "");
        if ((v.match(/\./g) ?? []).length > 1) return;
        setText(v);
        const n = Number(v || 0) * scale;
        onChange(scale === 100 ? Math.round(n) : n);
      }} />
  );
}

/** ₹ amount: shown in rupees, stored as integer paise. */
export function MoneyInput({ className, ...p }: Base & { value: number; onChange: (v: number) => void }) {
  return (
    <div className="relative">
      <span className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-base font-semibold text-stone-500">₹</span>
      <NumInput {...p} scale={100} className={cn("pl-8", className)} />
    </div>
  );
}

/** Percent shown as 0–100, stored as a fraction. */
export function PctInput({ className, ...p }: Base & { value: number; onChange: (v: number) => void }) {
  return (
    <div className="relative">
      <NumInput {...p} scale={0.01} decimals={4} className={cn("pr-10", className)} />
      <span className="pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 text-base font-semibold text-stone-500">%</span>
    </div>
  );
}
