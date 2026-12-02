"""Footprints (mm). Dimensões dos pads seguem as bibliotecas padrão do KiCad 5 (IPC nominal)."""
from __future__ import annotations

from .modelo import Footprint, Pad

P = 2.54  # passo dos headers


def _rect(x1, y1, x2, y2):
    return (("line", x1, y1, x2, y1), ("line", x2, y1, x2, y2),
            ("line", x2, y2, x1, y2), ("line", x1, y2, x1, y1))


def _smd2(name, half, pw, ph, cw, ch, silk=()):
    pads = (Pad("1", "smd", "rect", -half, 0, pw, ph), Pad("2", "smd", "rect", half, 0, pw, ph))
    return Footprint(name, pads, (-cw / 2, -ch / 2, cw / 2, ch / 2), silk)


def _polar_mark(half, ch, pw):
    # traço de catodo ao lado (por fora) do pad 1
    x = -half - pw / 2 - 0.3
    return (("line", x, -ch / 2 + 0.3, x, ch / 2 - 0.3),)


R0805 = _smd2("R_0805", 0.95, 1.0, 1.45, 3.4, 1.9)
C0805 = _smd2("C_0805", 0.95, 1.0, 1.45, 3.4, 1.9)
C1206 = _smd2("C_1206", 1.45, 1.1, 1.8, 4.6, 2.3)
LED0805 = _smd2("LED_0805", 0.95, 1.0, 1.45, 3.4, 1.9, _polar_mark(0.95, 1.9, 1.0))  # pad 1 = K
SOD123 = _smd2("D_SOD-123", 1.65, 0.9, 1.2, 4.4, 2.0, _polar_mark(1.65, 2.0, 0.9))  # pad 1 = K
SMB = _smd2("D_SMB", 2.15, 2.5, 2.3, 7.0, 4.0, _polar_mark(2.15, 4.0, 2.5))  # pad 1 = K
FUSE2920 = _smd2("Fuse_2920_7451Metric", 3.3875, 1.925, 5.45, 9.2, 6.2)  # pads = biblioteca KiCad
L6045 = _smd2("L_Cenker_CKCS6045", 2.1, 2.4, 5.7, 7.0, 6.6)  # pads = biblioteca KiCad


def _cp_contorno(r):
    # contorno sem passar pelos pads (pads ocupam |y| <= 1,25)
    return (("line", -r, -r, r, -r), ("line", -r, r, r, r),
            ("line", -r, -r, -r, -1.65), ("line", r, -r, r, -1.65),
            ("line", -r, r, -r, 1.65), ("line", r, r, r, 1.65))


def cp_elec(diam: float) -> Footprint:
    """Eletrolítico SMD; pad 1 = +."""
    half = {8: 3.25, 10: 4.0}[diam]
    cw = diam + 1.2
    pads = (Pad("1", "smd", "rect", -half, 0, 3.5 if diam == 8 else 4.0, 2.5),
            Pad("2", "smd", "rect", half, 0, 3.5 if diam == 8 else 4.0, 2.5))
    x = -half - 0.4
    plus = (("line", x - 0.5, -2.2, x + 0.5, -2.2), ("line", x, -2.7, x, -1.7))
    return Footprint(f"CP_Elec_{diam}x10", pads, (-cw / 2, -cw / 2, cw / 2, cw / 2),
                     plus + _cp_contorno(diam / 2))


def soic8(ep: bool = False) -> Footprint:
    """SOIC-8 / HSOIC-8: 1-4 à esquerda (cima->baixo), 5-8 à direita (baixo->cima)."""
    pads = []
    for i in range(4):
        y = -1.905 + 1.27 * i
        pads.append(Pad(str(i + 1), "smd", "rect", -2.475, y, 1.95, 0.6))
        pads.append(Pad(str(8 - i), "smd", "rect", 2.475, y, 1.95, 0.6))
    if ep:
        pads.append(Pad("9", "smd", "rect", 0, 0, 2.4, 3.1))
    name = "TI_HSOIC-8_PowerPAD" if ep else "SOIC-8_3.9x4.9mm"
    return Footprint(name, tuple(pads), (-3.7, -2.7, 3.7, 2.7), (("circle", -2.475, -2.75, 0.2),))


def _tht(num, x, y, size=1.7, drill=1.0, square=False, oval_h=None):
    if oval_h:
        return Pad(num, "thru_hole", "rect" if square else "oval", x, y, size, oval_h, drill)
    return Pad(num, "thru_hole", "rect" if square else "circle", x, y, size, size, drill)


def stepstick() -> Footprint:
    """Módulo TMC2209 formato StepStick (2x8, fileiras a 12,7 mm). Origem = pino 1 (EN).
    Esquerda 1..8: EN MS1 MS2 PDN_UART PDN CLK STEP DIR.
    Direita de cima p/ baixo 16..9: VM GND 2B 2A 1A 1B VIO GND."""
    pads = []
    for i in range(8):
        pads.append(_tht(str(i + 1), 0, P * i, square=(i == 0)))
        pads.append(_tht(str(16 - i), 12.7, P * i))
    silk = _rect(-1.27, -1.27, 13.97, 19.05) + (("text", 2.6, 0, "EN"), ("text", 10.1, 0, "VM"))
    return Footprint("StepStick_TMC2209", tuple(pads), (-1.27, -1.27, 13.97, 19.05), silk)


def pi_zero_header() -> Footprint:
    """Raspberry Pi Zero 2 W soldado pelo header 2x20, girado 180°, corpo para fora da borda de cima.
    Origem = pino 1. Fileira ímpar (pino 1) do lado do corpo do Zero (y menor).
    Inclui os 2 furos M2.5 do Zero do lado do header."""
    pads = []
    for n in range(1, 41):
        k = (n - 1) // 2
        x = -P * k
        y = 0 if n % 2 else P
        pads.append(_tht(str(n), x, y, square=(n == 1)))
    # furos do Zero: (3,5 ; 3,5) e (61,5 ; 3,5) no referencial do Zero -> após 180°
    for hx in (8.37 - 3.5, 8.37 - 61.5):
        pads.append(Pad("", "np_thru_hole", "circle", hx, 1.27, 2.75, 2.75, 2.75))
    # contorno do Zero (65 x 30): x de -56.63 a 8.37 ; y de -25.23 (fora) a 4.77 (borda do Zero)
    court = (-56.63, -25.23, 8.37, 4.77)
    silk = (("line", -56.63, 4.77, 8.37, 4.77), ("line", -56.63, -2.23, -56.63, 4.77),
            ("line", 8.37, -2.23, 8.37, 4.77), ("text", 1.8, 0, "1"))
    fab = _rect(*court)
    return Footprint("RPi_Zero_2W_Header_Soldado", tuple(pads), court, silk, fab, ref_at=(-24.13, 3.9))


def jst_xh(n: int) -> Footprint:
    """JST XH vertical (B{n}B-XH-A), passo 2,5 mm. Origem = pino 1."""
    pads = tuple(_tht(str(i + 1), 2.5 * i, 0, size=1.7, drill=0.95, square=(i == 0), oval_h=2.0)
                 for i in range(n))
    x2 = 2.5 * (n - 1) + 2.45
    court = (-2.95, -2.85, x2 + 0.5, 3.9)
    return Footprint(f"JST_XH_B{n}B-XH-A", pads, court, _rect(-2.45, -2.35, x2, 3.4))


def borne_2v() -> Footprint:
    """Borne com parafuso 2 vias, passo 5,08 mm, pinos na vertical, entrada do fio para +x."""
    pads = (_tht("1", 0, 0, size=2.6, drill=1.3, square=True), _tht("2", 0, 5.08, size=2.6, drill=1.3))
    court = (-4.5, -3.1, 4.5, 8.2)
    silk = _rect(-4.0, -2.6, 4.0, 7.7) + (("text", -2.8, 0, "+"), ("text", -2.8, 5.08, "-"))
    return Footprint("Borne_2x5.08mm", pads, court, silk)


def tactil_6x6() -> Footprint:
    """Botão tátil 6x6 THT. Pads 1-1 e 2-2 ligados internamente."""
    pads = (_tht("1", 0, 0, 2.0, 1.1), _tht("1", 6.5, 0, 2.0, 1.1),
            _tht("2", 0, 4.5, 2.0, 1.1), _tht("2", 6.5, 4.5, 2.0, 1.1))
    return Footprint("SW_Tactile_6x6_THT", pads, (-1.6, -1.6, 8.1, 6.1), _rect(-1.3, -1.3, 7.8, 5.8))


def jumper_solda_3() -> Footprint:
    """Jumper de solda de 3 pads: 1 (3V3) — 2 (comum) — 3 (GND)."""
    pads = tuple(Pad(str(i + 1), "smd", "rect", -1.3 + 1.3 * i, 0, 1.0, 1.5) for i in range(3))
    return Footprint("SolderJumper_3", pads, (-2.1, -1.0, 2.1, 1.0), (("text", -1.3, -1.6, "1"),))


def furo_m3() -> Footprint:
    return Footprint("MountingHole_M3", (Pad("", "np_thru_hole", "circle", 0, 0, 3.2, 3.2, 3.2),),
                     (-3.0, -3.0, 3.0, 3.0), (("circle", 0, 0, 2.9),), ref_hidden=True)
