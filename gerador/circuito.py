"""Circuito da placa controladora do SkyWander (spec: docs/superpowers/specs/2026-12-02-placa-controladora-design.md
no repositório SkyWander.Api). Coordenadas em mm; origem no canto superior esquerdo da placa; y cresce para baixo."""
from __future__ import annotations

from . import footprints as fp
from .modelo import Circuit, Part

BOARD_W = 100.0
BOARD_H = 62.0

# Header do Raspberry Pi (número físico -> nome)
PI_PINOS = {
    1: "3V3", 2: "5V", 3: "GPIO2", 4: "5V", 5: "GPIO3", 6: "GND", 7: "GPIO4", 8: "GPIO14",
    9: "GND", 10: "GPIO15", 11: "GPIO17", 12: "GPIO18", 13: "GPIO27", 14: "GND", 15: "GPIO22",
    16: "GPIO23", 17: "3V3", 18: "GPIO24", 19: "GPIO10", 20: "GND", 21: "GPIO9", 22: "GPIO25",
    23: "GPIO11", 24: "GPIO8", 25: "GND", 26: "GPIO7", 27: "ID_SD", 28: "ID_SC", 29: "GPIO5",
    30: "GND", 31: "GPIO6", 32: "GPIO12", 33: "GPIO13", 34: "GND", 35: "GPIO19", 36: "GPIO16",
    37: "GPIO26", 38: "GPIO20", 39: "GND", 40: "GPIO21",
}

# GPIO -> net (spec §5.2)
GPIO_NETS = {
    "GPIO2": "DEC_STEP", "GPIO3": "DEC_DIR", "GPIO17": "DEC_EN",
    "GPIO19": "RA_STEP", "GPIO26": "RA_DIR", "GPIO27": "RA_EN",
    "GPIO21": "BTN_PARK", "GPIO20": "LED_STATUS",
}
POWER_NETS = {"3V3": "+3V3", "5V": "+5V", "GND": "GND"}

# Ponto de entrada do pino 1 do Zero na placa (ver footprints.pi_zero_header)
ZERO_PIN1 = (61.63, 2.73)


def _dois(c, ref, kind, value, foot, at, n1, n2, spec=""):
    return c.add(Part(ref, kind, value, foot, at, spec, {"1": n1, "2": n2}))


def build() -> Circuit:
    c = Circuit()
    r = lambda ref, v, at, a, b, spec="": _dois(c, ref, "R", v, fp.R0805, at, a, b, spec or "0805 1%")  # noqa: E731
    cap = lambda ref, v, at, a, b, foot=fp.C0805, spec="": _dois(c, ref, "C", v, foot, at, a, b, spec)  # noqa: E731

    # ---------------- Raspberry Pi Zero 2 W ----------------
    pi = Part("U4", "PI", "RPi Zero 2 W", fp.pi_zero_header(), ZERO_PIN1,
              "Raspberry Pi Zero 2 W + barra de pinos macho 2x20 (soldar nas duas placas)")
    for n, nome in PI_PINOS.items():
        pi.pin_names[str(n)] = nome
        net = GPIO_NETS.get(nome) or POWER_NETS.get(nome)
        if net:
            pi.nets[str(n)] = net
        else:
            pi.nc.add(str(n))
    c.add(pi)

    # ---------------- Entrada 12 V + proteção ----------------
    c.add(Part("J1", "BORNE", "12V IN", fp.borne_2v(), (95.0, 12.0),
               "Borne parafuso 2 vias 5,08 mm (ex.: KF301-2P)", {"1": "+12V_IN", "2": "GND"}))
    _dois(c, "F1", "F", "PTC 3A", fp.FUSE2920, (86.4, 5.4), "+12V_IN", "12V_F",
          "Fusível rearmável 2920, hold 3 A, 24 V")
    c.add(Part("Q1", "Q", "AO4407A", fp.soic8(), (86.0, 16.0),
               "P-MOSFET -30 V / -12 A SOIC-8 (proteção contra inversão)",
               {"1": "+12V", "2": "+12V", "3": "+12V", "4": "Q1_G",
                "5": "12V_F", "6": "12V_F", "7": "12V_F", "8": "12V_F"}))
    r("R1", "10k", (79.0, 21.5), "Q1_G", "GND")
    _dois(c, "D1", "D", "BZT52C12", fp.SOD123, (86.0, 21.5), "+12V", "Q1_G",
          "Zener 12 V SOD-123 (protege Vgs do Q1); pad 1 = catodo")
    _dois(c, "D2", "D", "SMBJ18A", fp.SMB, (94.0, 25.0), "+12V", "GND",
          "TVS unidirecional 18 V SMB; pad 1 = catodo")
    _dois(c, "C1", "CP", "220uF/35V", fp.cp_elec(10), (76.0, 14.0), "+12V", "GND",
          "Eletrolítico SMD 10x10 low-ESR")

    # ---------------- Regulador 12 V -> 5 V / 3 A ----------------
    c.add(Part("U3", "U", "LMR33630ADDA", fp.soic8(ep=True), (85.0, 33.0),
               "TI LMR33630ADDA buck síncrono 36 V / 3 A, 400 kHz, HSOIC-8",
               {"1": "GND", "2": "+12V", "3": "+12V", "5": "FB_5V", "6": "VCC_BUCK",
                "7": "BOOT_5V", "8": "SW_5V", "9": "GND"}, {"4"}))
    cap("C2", "10uF", (93.5, 31.0), "+12V", "GND", fp.C1206, "50 V X7R 1206")
    cap("C3", "10uF", (93.5, 34.0), "+12V", "GND", fp.C1206, "50 V X7R 1206")
    cap("C4", "100nF", (93.5, 37.0), "+12V", "GND", spec="50 V X7R 0805")
    cap("C5", "100nF", (78.0, 31.0), "BOOT_5V", "SW_5V", spec="50 V X7R 0805")
    cap("C6", "1uF", (78.0, 34.0), "VCC_BUCK", "GND", spec="16 V X7R 0805")
    r("R2", "100k", (78.0, 37.0), "+5V", "FB_5V")
    r("R3", "24.9k", (78.0, 40.0), "FB_5V", "GND")
    _dois(c, "L1", "L", "6.8uH", fp.L6045, (85.0, 42.5), "SW_5V", "+5V",
          "Indutor blindado 6,8 uH 6x6 mm (Cenker CKCS6045, Isat 3,9 A)")
    for i, y in enumerate((41.0, 44.0, 47.0, 50.0)):
        cap(f"C{7 + i}", "22uF", (94.0, y), "+5V", "GND", fp.C1206, "16 V X7R 1206")

    # ---------------- Drivers TMC2209 ----------------
    def driver(eixo, uref, origem, jps, refs):
        x0, y0 = origem
        c.add(Part(uref, "DRV", f"TMC2209 {eixo}", fp.stepstick(), origem,
                   "Módulo TMC2209 formato StepStick (soldar direto, sem soquete)",
                   {"1": f"{eixo}_EN", "2": f"{eixo}_MS1", "3": f"{eixo}_MS2",
                    "7": f"{eixo}_STEP", "8": f"{eixo}_DIR",
                    "16": "+12V", "15": "GND", "14": f"{eixo}_2B", "13": f"{eixo}_2A",
                    "12": f"{eixo}_1A", "11": f"{eixo}_1B", "10": "+3V3", "9": "GND"},
                   {"4", "5", "6"}))
        rr, cvio, cvm, cbulk, jm = refs
        for jref, ms, x in ((jps[0], "MS1", x0 - 2.0), (jps[1], "MS2", x0 + 3.0)):
            c.add(Part(jref, "SJ3", f"{eixo} {ms}", fp.jumper_solda_3(), (x, 11.0),
                       "Jumper de solda (unir 1-2 = alto)", {"1": "+3V3", "2": f"{eixo}_{ms}", "3": "GND"}))
        r(rr, "10k", (x0 + 9.0, 11.0), "+3V3", f"{eixo}_EN")
        cap(cvio, "100nF", (x0 + 14.0, 11.0), "+3V3", "GND", spec="16 V X7R 0805")
        cap(cvm, "100nF", (x0 + 16.0, 20.0), "+12V", "GND", spec="50 V X7R 0805")
        _dois(c, cbulk, "CP", "100uF/35V", fp.cp_elec(8), (x0 + 20.0, 31.0), "+12V", "GND",
              "Eletrolítico SMD 8x10 low-ESR (obrigatório junto ao VM)")
        c.add(Part(jm, "JST", f"Motor {eixo}", fp.jst_xh(4), (x0 + 2.0, 56.0),
                   "JST XH 4 vias vertical B4B-XH-A",
                   {"1": f"{eixo}_1A", "2": f"{eixo}_1B", "3": f"{eixo}_2A", "4": f"{eixo}_2B"}))

    driver("DEC", "U1", (14.0, 24.0), ("JP1", "JP2"), ("R4", "C11", "C12", "C13", "J2"))
    driver("RA", "U2", (44.0, 24.0), ("JP3", "JP4"), ("R5", "C14", "C15", "C16", "J3"))

    # ---------------- Botão PARK e LED de status ----------------
    r("R6", "10k", (5.0, 30.0), "+3V3", "BTN_PARK")
    cap("C17", "100nF", (5.0, 33.0), "BTN_PARK", "GND", spec="16 V X7R 0805")
    r("R7", "330", (5.0, 36.0), "LED_STATUS", "LED_A")
    _dois(c, "D3", "LED", "LED verde", fp.LED0805, (5.0, 39.0), "GND", "LED_A",
          "LED 0805 verde; pad 1 = catodo")
    c.add(Part("SW1", "SW", "PARK", fp.tactil_6x6(), (4.0, 46.0), "Botão tátil 6x6 mm THT",
               {"1": "BTN_PARK", "2": "GND"}))

    # referências dos capacitores empilhados ao lado, para não cair sobre o vizinho
    for ref in ("C2", "C3", "C4", "C7", "C8", "C9", "C10"):
        c.part(ref).ref_at = (3.6, 0.0)

    # ---------------- Furos de fixação ----------------
    for i, at in enumerate(((4.0, 58.0), (96.0, 58.0), (96.0, 4.0))):
        c.add(Part(f"H{i + 1}", "H", "M3", fp.furo_m3(), at))

    # ---------------- Serigrafia ----------------
    c.texts += [
        (20.35, 20.5, "DEC", 1.2), (50.35, 20.5, "RA", 1.2),
        (21.0, 61.0, "MOTOR DEC", 0.9), (51.0, 61.0, "MOTOR RA", 0.9),
        (14.5, 13.6, "MS: unir 1-2 = 1/16", 0.8), (44.5, 13.6, "MS: unir 1-2 = 1/16", 0.8),
        (86.0, 11.0, "12V", 1.0), (7.5, 53.0, "PARK", 0.9), (9.0, 39.0, "STATUS", 0.8),
        (75.0, 56.0, "SkyWander", 1.5), (75.0, 58.5, "rev A  2026-12", 0.8),
    ]
    # contorno do Zero (fora da placa) para visualização
    zx1, zy1, zx2, zy2 = 5.0, -22.5, 70.0, 7.5
    c.drawings += [(zx1, zy1, zx2, zy1), (zx2, zy1, zx2, zy2), (zx2, zy2, zx1, zy2), (zx1, zy2, zx1, zy1)]
    return c
