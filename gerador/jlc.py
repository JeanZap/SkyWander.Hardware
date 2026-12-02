"""Montagem SMD pela JLCPCB: códigos LCSC (conferidos no catálogo da JLCPCB em 2026-12-02),
BOM e CPL no formato que o site pede."""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from .modelo import Circuit, Part

# (valor, footprint) -> (código LCSC, peça)
LCSC = {
    ("10k", "R_0805"): ("C17414", "0805W8F1002T5E"),
    ("100k", "R_0805"): ("C149504", "0805W8F1003T5E"),
    ("24.9k", "R_0805"): ("C17571", "0805W8F2492T5E"),
    ("330", "R_0805"): ("C17630", "0805W8F3300T5E"),
    ("100nF", "C_0805"): ("C49678", "CC0805KRX7R9BB104 50V X7R"),
    ("1uF", "C_0805"): ("C28323", "CL21B105KBFNNNE 50V X7R"),
    ("10uF", "C_1206"): ("C13585", "CL31A106KBHNNNE 50V X5R"),
    ("22uF", "C_1206"): ("C12891", "CL31A226KAHNNNE 25V X5R"),
    ("220uF/35V", "CP_Elec_10x10"): ("C88845", "35SGV220M10X10.5"),
    ("100uF/35V", "CP_Elec_8x10"): ("C371251", "BXA35V100M8*10"),
    ("BZT52C12", "D_SOD-123"): ("C43491", "BZT52C12"),
    ("SMBJ18A", "D_SMB"): ("C168805", "SMBJ18A"),
    ("LED verde", "LED_0805"): ("C2297", "KT-0805G"),
    ("PTC 3A", "Fuse_2920_7451Metric"): ("C2977527", "BSMD2920-300-24V"),
    ("6.8uH", "L_Cenker_CKCS6045"): ("C354631", "CKCS6045-6.8uH/M"),
    ("AO4407A", "SOIC-8_3.9x4.9mm"): ("C2841482", "AO4407A"),
    ("LMR33630ADDA", "TI_HSOIC-8_PowerPAD"): ("C841384", "LMR33630ADDAR"),
}

# Correção de rotação entre o footprint KiCad e o modelo da JLCPCB (convenção usual dos plugins JLC).
ROTACAO = {"SOIC-8_3.9x4.9mm": 270, "TI_HSOIC-8_PowerPAD": 270, "CP_Elec_10x10": 180, "CP_Elec_8x10": 180}


def montado_pela_jlc(p: Part) -> bool:
    """Peças só SMD, exceto jumpers de solda (são cobre, não peças)."""
    pads = p.footprint.pads
    return bool(pads) and all(x.kind == "smd" for x in pads) and not p.footprint.name.startswith("SolderJumper")


def pecas(c: Circuit) -> list[Part]:
    return [p for p in c.parts if montado_pela_jlc(p)]


def escrever_bom(c: Circuit, destino: Path) -> None:
    grupos = defaultdict(list)
    for p in pecas(c):
        grupos[(p.value, p.footprint.name)].append(p.ref)
    with open(destino, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (valor, foot), refs in sorted(grupos.items(), key=lambda kv: kv[1][0]):
            codigo, peca = LCSC[(valor, foot)]
            w.writerow([f"{valor} {peca}", ",".join(refs), foot, codigo])


def escrever_cpl(c: Circuit, posicoes: dict[str, tuple[float, float, float]], destino: Path) -> None:
    """posicoes: ref -> (x mm, y mm com eixo para cima, rotação) como o KiCad exporta."""
    with open(destino, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for p in pecas(c):
            x, y, rot = posicoes[p.ref]
            rot = (rot + ROTACAO.get(p.footprint.name, 0)) % 360
            w.writerow([p.ref, f"{x:.4f}mm", f"{y:.4f}mm", "Top", f"{rot:g}"])
