// Money arrives from the API as integer paise. Convert to rupees only for display.
const inr = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });

/** 12500000 paise -> "₹1,25,000" */
export function formatPaise(paise: number): string {
  return `₹${inr.format(Math.round(paise / 100))}`;
}

/** ISO date -> DD/MM/YYYY */
export function formatDate(iso: string): string {
  const d = new Date(iso);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(d.getDate())}/${p(d.getMonth() + 1)}/${d.getFullYear()}`;
}
