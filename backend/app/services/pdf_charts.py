"""Small inline SVG charts for the PDF (FR-9.3) — no chart library, no external calls."""

import math
from html import escape

PALETTE = ["#086c45", "#ff800b", "#0ea5e9", "#8b5cf6", "#e11d48", "#14b8a6", "#a3a3a3"]


def legend(parts: list[tuple[str, int]]) -> list[dict]:
    """Legend rows for donut(): label, percent and colour (rendered as HTML text)."""
    parts = [(lb, v) for lb, v in parts if v > 0]
    total = sum(v for _, v in parts) or 1
    return [{"label": lb, "pct": round(100 * v / total), "color": PALETTE[i % len(PALETTE)]}
            for i, (lb, v) in enumerate(parts)]


def donut(parts: list[tuple[str, int]], size: int = 160) -> str:
    """Cost break-up donut (arcs only). parts: [(label, value)]; zero values are skipped."""
    parts = [(lb, v) for lb, v in parts if v > 0]
    total = sum(v for _, v in parts) or 1
    r, cx, cy, w = size / 2 - 12, size / 2, size / 2, 26
    arcs, a0 = [], -math.pi / 2
    for i, (_, v) in enumerate(parts):
        a1 = a0 + 2 * math.pi * v / total
        if len(parts) == 1:
            arcs.append(
                f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
                f'stroke="{PALETTE[0]}" stroke-width="{w}"/>'
            )
            break
        large = 1 if a1 - a0 > math.pi else 0
        x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
        x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        arcs.append(
            f'<path d="M{x0:.2f},{y0:.2f} A{r},{r} 0 {large} 1 {x1:.2f},{y1:.2f}" fill="none" '
            f'stroke="{PALETTE[i % len(PALETTE)]}" stroke-width="{w}"/>'
        )
        a0 = a1
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">'
        f'{"".join(arcs)}</svg>'
    )


def profit_bars(values: list[int], labels: list[str], width: int = 640, height: int = 190) -> str:
    """Monthly net profit bars (green profit, red loss) with a zero line."""
    if not values:
        return ""
    pad_l, pad_b, pad_t = 8, 22, 10
    lo, hi = min(0, min(values)), max(0, max(values)) or 1
    span = (hi - lo) or 1
    plot_h = height - pad_b - pad_t
    bw = (width - pad_l) / len(values)
    zero_y = pad_t + plot_h * hi / span
    bars = []
    for i, v in enumerate(values):
        h = abs(v) / span * plot_h
        y = zero_y - h if v >= 0 else zero_y
        color = "#14a868" if v >= 0 else "#dc2626"
        bars.append(
            f'<rect x="{pad_l + i * bw + 1:.1f}" y="{y:.1f}" width="{bw - 2:.1f}" '
            f'height="{max(h, 0.5):.1f}" rx="1.5" fill="{color}"/>'
        )
    ticks = "".join(
        f'<text x="{pad_l + i * bw + bw / 2:.1f}" y="{height - 6}" font-size="9" '
        f'text-anchor="middle" fill="#6b7a73">{escape(labels[i])}</text>'
        for i in range(0, len(values), 6)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">{"".join(bars)}'
        f'<line x1="{pad_l}" x2="{width}" y1="{zero_y:.1f}" y2="{zero_y:.1f}" '
        f'stroke="#94a3b8" stroke-width="1"/>{ticks}</svg>'
    )
