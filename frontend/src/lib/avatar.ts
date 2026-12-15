const GRADIENTS = [
  "from-brand-500 to-brand-700", "from-marigold-400 to-marigold-600", "from-rose-400 to-rose-600",
  "from-sky-500 to-indigo-600", "from-violet-500 to-purple-700", "from-teal-400 to-emerald-600",
];

/** First letter of the first two words (works for Devanagari consonants). */
export function initials(name: string): string {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => [...w][0]).join("");
}

export function avatarGradient(seed: string): string {
  let h = 0;
  for (const c of seed) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return GRADIENTS[h % GRADIENTS.length];
}
