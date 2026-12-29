"""Render an SVG bar chart of mutual acceptance by scorer (no dependencies).

Run: python3 make_chart.py
Writes ../../docs/research/assets/peer-matching/peer_mutual_acceptance.svg
"""

import json
from pathlib import Path

HERE = Path(__file__).parent
RESULTS = HERE / "results_peer_matching_n1000.json"
OUT = HERE.parent.parent / "docs/research/assets/peer-matching/peer_mutual_acceptance.svg"

LABELS = {
    "random": "Random",
    "subject_overlap_count": "Subject overlap count",
    "jaccard_subjects": "Jaccard subjects",
    "tfidf_cosine": "TF-IDF cosine",
    "weighted_rule_oneway": "One-way weighted rule",
    "reciprocal_strict_exchange": "Reciprocal strict exchange",
    "reciprocal_soft": "Reciprocal soft (recommended)",
    "reciprocal_soft_exposure": "Reciprocal soft + exposure",
}

W, H = 900, 460
LEFT, RIGHT, TOP, BOTTOM = 230, 40, 70, 60
BAR_H = 26
GAP = 12


def main():
    data = json.loads(RESULTS.read_text())
    overall = data["overall"]
    base = data["meta"]["base_rate_mutual_acceptance"]
    order = [k for k in LABELS if k in overall]
    rows = [(LABELS[k], overall[k]["precision_at_k_mutual"]) for k in order]
    rows.sort(key=lambda r: r[1])
    maxv = 0.32
    plot_w = W - LEFT - RIGHT

    parts = [
        f'<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">',
        '<title id="t">Mutual acceptance at 5 for eight peer-matching strategies</title>',
        '<desc id="d">Synthetic cohort of 1,000 students, k=5. Bars show the share of '
        f'recommended pairs that both students would accept. The base rate of mutual acceptance is {base}.</desc>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="{LEFT}" y="34" font-family="Helvetica, Arial, sans-serif" font-size="19" '
        'font-weight="600" fill="#111">Share of top-5 peer matches that both students accept</text>',
        f'<text x="{LEFT}" y="54" font-family="Helvetica, Arial, sans-serif" font-size="12" '
        f'fill="#555">Synthetic simulation, 1,000 students, k=5. Base rate {base:.3f}. Not real-world accuracy.</text>',
    ]

    # axis ticks
    for tick in [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]:
        x = LEFT + plot_w * tick / maxv
        parts.append(f'<line x1="{x:.1f}" y1="{TOP}" x2="{x:.1f}" y2="{H-BOTTOM}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{x:.1f}" y="{H-BOTTOM+16}" font-family="Helvetica, Arial, sans-serif" '
                     f'font-size="11" fill="#666" text-anchor="middle">{tick:.2f}</text>')

    for i, (label, value) in enumerate(rows):
        y = TOP + i * (BAR_H + GAP)
        w = plot_w * value / maxv
        colour = "#0f766e" if "recommended" in label else "#64748b"
        parts.append(f'<text x="{LEFT-12}" y="{y+BAR_H-8}" font-family="Helvetica, Arial, sans-serif" '
                     f'font-size="12" fill="#111" text-anchor="end">{label}</text>')
        parts.append(f'<rect x="{LEFT}" y="{y}" width="{w:.1f}" height="{BAR_H}" fill="{colour}" rx="3"/>')
        parts.append(f'<text x="{LEFT+w+6:.1f}" y="{y+BAR_H-8}" font-family="Helvetica, Arial, sans-serif" '
                     f'font-size="12" fill="#111">{value:.3f}</text>')

    bx = LEFT + plot_w * base / maxv
    parts.append(f'<line x1="{bx:.1f}" y1="{TOP-6}" x2="{bx:.1f}" y2="{H-BOTTOM}" stroke="#b91c1c" '
                 'stroke-width="2" stroke-dasharray="6 4"/>')
    parts.append(f'<text x="{bx+6:.1f}" y="{TOP-10}" font-family="Helvetica, Arial, sans-serif" '
                 f'font-size="11" fill="#b91c1c">base rate {base:.3f}</text>')
    parts.append(f'<text x="{LEFT}" y="{H-18}" font-family="Helvetica, Arial, sans-serif" font-size="11" '
                 'fill="#555">Source: experiments/peer_matching/results_peer_matching_n1000.json '
                 '(synthetic labels). Higher is better.</text>')
    parts.append("</svg>")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(parts))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
