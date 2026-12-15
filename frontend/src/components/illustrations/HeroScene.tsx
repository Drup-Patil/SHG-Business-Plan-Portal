/** Village market morning: SHG women beside their stall. Pure SVG, no external images. */
type W = { x: number; saree: string; pallu: string; basket?: boolean; jar?: boolean };

function Woman({ x, saree, pallu, basket, jar }: W) {
  return (
    <g transform={`translate(${x} 0)`}>
      <ellipse cx="0" cy="283" rx="26" ry="5" fill="#0e3b29" opacity=".18" />
      <path d="M-22 282 L-14 205 Q0 196 14 205 L22 282 Z" fill={saree} />
      <path d="M-14 205 Q4 214 18 262 L22 282 L8 282 Q0 240 -12 214 Z" fill={pallu} opacity=".9" />
      <path d="M-22 282 Q0 274 22 282" stroke="#ffd788" strokeWidth="4" fill="none" />
      <rect x="-5" y="186" width="10" height="12" rx="4" fill="#9a5b34" />
      <circle cx="0" cy="176" r="15" fill="#a8653b" />
      <path d="M-15 174 Q-14 158 0 158 Q15 158 15 174 Q10 165 0 165 Q-10 165 -15 174Z" fill="#2b1b12" />
      <circle cx="12" cy="166" r="6" fill="#2b1b12" />
      <circle cx="0" cy="170" r="1.8" fill="#c81e1e" />
      <path d="M-5 182 Q0 186 5 182" stroke="#5c2e14" strokeWidth="1.6" fill="none" strokeLinecap="round" />
      {basket && (
        <g>
          <path d="M14 214 Q24 226 28 240" stroke="#a8653b" strokeWidth="6" strokeLinecap="round" fill="none" />
          <path d="M18 238 h26 l-4 16 h-18 z" fill="#c27c3a" />
          <circle cx="24" cy="236" r="4" fill="#ef4444" /><circle cx="32" cy="235" r="4" fill="#f59e0b" />
          <circle cx="39" cy="237" r="4" fill="#22c55e" />
        </g>
      )}
      {jar && (
        <g>
          <path d="M-14 214 Q-24 226 -26 236" stroke="#a8653b" strokeWidth="6" strokeLinecap="round" fill="none" />
          <rect x="-40" y="232" width="20" height="24" rx="5" fill="#dd5f02" />
          <rect x="-42" y="227" width="24" height="7" rx="3" fill="#7a2a0d" />
          <rect x="-36" y="240" width="12" height="9" rx="2" fill="#fff8eb" />
        </g>
      )}
    </g>
  );
}

export function HeroScene({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 480 320" className={className} role="img" aria-hidden>
      <defs>
        <linearGradient id="hs-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#fff4dc" /><stop offset="1" stopColor="#ffe0a8" />
        </linearGradient>
        <clipPath id="hs-clip"><rect width="480" height="320" rx="28" /></clipPath>
      </defs>
      <g clipPath="url(#hs-clip)">
        <rect width="480" height="320" fill="url(#hs-sky)" />
        <circle cx="388" cy="78" r="62" fill="#ffbd4a" opacity=".25" />
        <circle cx="388" cy="78" r="36" fill="#ffbd4a" />
        <path d="M60 60 q6 -6 12 0 q6 -6 12 0 M110 42 q5 -5 10 0 q5 -5 10 0" stroke="#7a2a0d" strokeWidth="2" fill="none" strokeLinecap="round" opacity=".6" />
        <path d="M0 190 Q90 130 190 172 T380 150 T480 168 V320 H0Z" fill="#a6dfbf" />
        <path d="M0 220 Q120 176 250 206 T480 196 V320 H0Z" fill="#6fc79a" />
        <path d="M0 250 Q160 226 300 246 T480 240 V320 H0Z" fill="#3fa874" />
        <path d="M20 268 Q160 252 300 266 M40 290 Q200 274 360 290" stroke="#238b59" strokeWidth="3" fill="none" opacity=".5" />
        <rect x="0" y="278" width="480" height="42" fill="#d9b48f" />
        <rect x="0" y="278" width="480" height="4" fill="#c49a71" />
        {/* stall */}
        <rect x="34" y="176" width="160" height="104" rx="6" fill="#fffaf0" />
        <rect x="34" y="232" width="160" height="12" fill="#b74006" />
        <rect x="40" y="244" width="148" height="36" fill="#dd5f02" opacity=".85" />
        <g>
          {Array.from({ length: 9 }).map((_, i) => (
            <g key={i}>
              <rect x={26 + i * 20} y="150" width="20" height="26" fill={i % 2 ? "#fff" : "#f98307"} />
              <path d={`M${26 + i * 20} 176 a10 10 0 0 0 20 0`} fill={i % 2 ? "#fff" : "#f98307"} />
            </g>
          ))}
        </g>
        <rect x="24" y="146" width="182" height="6" rx="3" fill="#7a2a0d" />
        {/* goods on counter */}
        <rect x="50" y="206" width="22" height="26" rx="5" fill="#b74006" /><rect x="48" y="201" width="26" height="7" rx="3" fill="#7a2a0d" />
        <rect x="80" y="210" width="20" height="22" rx="5" fill="#e11d48" /><rect x="78" y="205" width="24" height="7" rx="3" fill="#7a2a0d" />
        <ellipse cx="128" cy="228" rx="20" ry="5" fill="#ffd788" /><ellipse cx="128" cy="222" rx="20" ry="5" fill="#ffe7b0" /><ellipse cx="128" cy="216" rx="20" ry="5" fill="#ffd788" />
        <path d="M158 232 l8 -22 h12 l8 22 z" fill="#238b59" /><rect x="160" y="200" width="24" height="10" rx="3" fill="#13593b" />
        <Woman x={252} saree="#e0457b" pallu="#ffbd4a" basket />
        <Woman x={330} saree="#7c3aed" pallu="#f472b6" />
        <Woman x={410} saree="#0e7490" pallu="#a6dfbf" jar />
      </g>
    </svg>
  );
}
