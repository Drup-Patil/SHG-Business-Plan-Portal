/** Portal mark: a sprouting leaf over a rupee coin — growth from savings. */
export function Logo({ className = "h-10 w-10" }: { className?: string }) {
  return (
    <svg viewBox="0 0 48 48" className={className} aria-hidden>
      <defs>
        <linearGradient id="lg-bg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#14a868" />
          <stop offset="1" stopColor="#03271a" />
        </linearGradient>
        <linearGradient id="lg-coin" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ffdba4" />
          <stop offset="1" stopColor="#ff800b" />
        </linearGradient>
      </defs>
      <rect width="48" height="48" rx="14" fill="url(#lg-bg)" />
      <rect x="1" y="1" width="46" height="46" rx="13" fill="none" stroke="#fff" strokeOpacity=".18" />
      <circle cx="24" cy="31" r="10" fill="url(#lg-coin)" />
      <text x="24" y="35.5" textAnchor="middle" fontSize="12" fontWeight="700" fill="#7f320d" fontFamily="system-ui">₹</text>
      <path d="M24 21 C24 15 20 11 13 10 C13 17 17 21 24 21Z" fill="#a8efca" />
      <path d="M24 21 C24 14 28 9 36 8 C36 16 31 21 24 21Z" fill="#36c483" />
      <path d="M24 21 V24" stroke="#d2f8e3" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}
