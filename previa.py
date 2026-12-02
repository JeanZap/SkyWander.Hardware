"""Desenha saida/previa.png: contorno, courtyards, pads e referências (só para conferência visual)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle, Circle  # noqa: E402

from gerador.circuito import build, BOARD_W, BOARD_H  # noqa: E402


def main() -> None:
    c = build()
    fig, ax = plt.subplots(figsize=(12, 10))
    ax.add_patch(Rectangle((0, 0), BOARD_W, BOARD_H, fill=True, fc="#1f5f3a", ec="k", lw=1.5))
    for x1, y1, x2, y2 in c.drawings:
        ax.plot([x1, x2], [y1, y2], color="#999", ls="--")
    ax.text(37.5, -10, "Raspberry Pi Zero 2 W (fora da placa)", ha="center", color="#555")
    for p in c.parts:
        X, Y = p.at
        x1, y1, x2, y2 = p.footprint.courtyard
        ax.add_patch(Rectangle((X + x1, Y + y1), x2 - x1, y2 - y1, fill=False, ec="#f5d76e", lw=0.6))
        for pad in p.footprint.pads:
            cor = "#888" if not pad.number else ("#d4a017" if pad.kind != "smd" else "#e8b04b")
            if pad.shape == "circle":
                ax.add_patch(Circle((X + pad.x, Y + pad.y), pad.w / 2, fc=cor if pad.number else "white", ec="k", lw=0.3))
            else:
                ax.add_patch(Rectangle((X + pad.x - pad.w / 2, Y + pad.y - pad.h / 2), pad.w, pad.h, fc=cor, ec="k", lw=0.3))
        rx, ry = p.footprint.ref_at or ((x1 + x2) / 2, y1 - 0.7)
        ax.text(X + rx, Y + ry, p.ref, fontsize=6, color="white", ha="center", va="bottom")
    for x, y, txt, size in c.texts:
        ax.text(x, y, txt, fontsize=size * 5, color="#ddd", ha="center", va="center")
    ax.set_xlim(-3, BOARD_W + 3)
    ax.set_ylim(BOARD_H + 3, -25)
    ax.set_aspect("equal")
    ax.set_title(f"SkyWander — placa {BOARD_W:.0f} x {BOARD_H:.0f} mm (prévia sem trilhas)")
    out = Path(__file__).resolve().parent / "saida" / "previa.png"
    fig.savefig(out, dpi=130, bbox_inches="tight")
    print(out)


if __name__ == "__main__":
    main()
