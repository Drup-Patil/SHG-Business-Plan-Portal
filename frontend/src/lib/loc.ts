/** Picks the Marathi or English variant of a field: loc(gp, "name", "mr") -> gp.name_mr */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function loc(obj: any, field: string, lang: string): string {
  return obj?.[`${field}_${lang === "en" ? "en" : "mr"}`] ?? obj?.[`${field}_mr`] ?? "";
}

export const rupeesToPaise = (r: number) => Math.round(r * 100);
export const paiseToRupees = (p: number) => p / 100;
