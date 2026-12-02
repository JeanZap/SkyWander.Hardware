"""Escreve a placa no formato .kicad_pcb do KiCad 5 (version 20171130), importável no EasyEDA Standard."""
from __future__ import annotations

from .circuito import BOARD_W, BOARD_H
from .modelo import Circuit, Part

POWER = ["+12V_IN", "12V_F", "+12V", "+5V", "GND", "SW_5V",
         "DEC_1A", "DEC_1B", "DEC_2A", "DEC_2B", "RA_1A", "RA_1B", "RA_2A", "RA_2B"]

LAYERS = """  (layers
    (0 F.Cu signal)
    (31 B.Cu signal)
    (32 B.Adhes user)
    (33 F.Adhes user)
    (34 B.Paste user)
    (35 F.Paste user)
    (36 B.SilkS user)
    (37 F.SilkS user)
    (38 B.Mask user)
    (39 F.Mask user)
    (40 Dwgs.User user)
    (41 Cmts.User user)
    (44 Edge.Cuts user)
    (46 B.CrtYd user)
    (47 F.CrtYd user)
    (48 B.Fab user)
    (49 F.Fab user)
  )"""

SETUP = """  (setup
    (last_trace_width 0.25)
    (trace_clearance 0.2)
    (zone_clearance 0.3)
    (zone_45_only no)
    (trace_min 0.2)
    (via_size 0.8)
    (via_drill 0.4)
    (via_min_size 0.6)
    (via_min_drill 0.3)
    (edge_width 0.05)
    (segment_width 0.2)
    (pcb_text_width 0.15)
    (pcb_text_size 1 1)
    (mod_edge_width 0.12)
    (mod_text_size 1 1)
    (mod_text_width 0.15)
    (pad_size 1.7 1.7)
    (pad_drill 1)
    (pad_to_mask_clearance 0.05)
    (aux_axis_origin 0 0)
    (visible_elements FFFFFF7F)
  )"""


def _n(v: float) -> str:
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _q(s: str) -> str:
    return '"' + s.replace('"', "'") + '"'


def _font(size: float) -> str:
    return f"(effects (font (size {_n(size)} {_n(size)}) (thickness {_n(size * 0.15)})))"


def _module(p: Part, nets: dict[str, int], ts: int) -> list[str]:
    f = p.footprint
    x1, y1, x2, y2 = f.courtyard
    rx, ry = p.ref_at or f.ref_at or (0.0, y1 - 0.7)
    out = [f"  (module SkyWander:{f.name} (layer F.Cu) (tedit 5F000000) (tstamp {ts:08X})",
           f"    (at {_n(p.at[0])} {_n(p.at[1])})",
           f"    (descr {_q(p.spec or f.name)})",
           f"    (fp_text reference {_q(p.ref)} (at {_n(rx)} {_n(ry)}) (layer F.SilkS)"
           + (" hide" if f.ref_hidden else ""),
           f"      {_font(0.8)}",
           "    )",
           f"    (fp_text value {_q(p.value)} (at 0 {_n(y2 + 0.7)}) (layer F.Fab)",
           f"      {_font(0.8)}",
           "    )"]
    for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
        out.append(f"    (fp_line (start {_n(a)} {_n(b)}) (end {_n(c)} {_n(d)}) (layer F.CrtYd) (width 0.05))")
    for layer, itens in (("F.SilkS", f.silk), ("F.Fab", f.fab)):
        for it in itens:
            if it[0] == "line":
                out.append(f"    (fp_line (start {_n(it[1])} {_n(it[2])}) (end {_n(it[3])} {_n(it[4])}) "
                           f"(layer {layer}) (width 0.12))")
            elif it[0] == "circle":
                out.append(f"    (fp_circle (center {_n(it[1])} {_n(it[2])}) (end {_n(it[1] + it[3])} {_n(it[2])}) "
                           f"(layer {layer}) (width 0.12))")
            elif it[0] == "text":
                out.append(f"    (fp_text user {_q(it[3])} (at {_n(it[1])} {_n(it[2])}) (layer {layer})")
                out.append(f"      {_font(0.8)}")
                out.append("    )")
    for pad in f.pads:
        if pad.kind == "smd":
            camadas = "F.Cu F.Paste F.Mask"
        else:
            camadas = "*.Cu *.Mask"
        drill = f" (drill {_n(pad.drill)})" if pad.kind != "smd" else ""
        net = ""
        if pad.number and pad.number in p.nets:
            nome = p.nets[pad.number]
            net = f" (net {nets[nome]} {_q(nome)})"
        num = _q(pad.number)
        out.append(f"    (pad {num} {pad.kind} {pad.shape} (at {_n(pad.x)} {_n(pad.y)}) "
                   f"(size {_n(pad.w)} {_n(pad.h)}){drill} (layers {camadas}){net})")
    out.append("  )")
    return out


def _zone(net_id: int, layer: str, ts: int) -> list[str]:
    m = 0.5
    return [f"  (zone (net {net_id}) (net_name GND) (layer {layer}) (tstamp {ts:08X}) (hatch edge 0.508)",
            "    (connect_pads yes (clearance 0.3))",
            "    (min_thickness 0.254)",
            "    (fill (arc_segments 32) (thermal_gap 0.5) (thermal_bridge_width 0.5))",
            f"    (polygon (pts (xy {_n(m)} {_n(m)}) (xy {_n(BOARD_W - m)} {_n(m)}) "
            f"(xy {_n(BOARD_W - m)} {_n(BOARD_H - m)}) (xy {_n(m)} {_n(BOARD_H - m)})))",
            "  )"]


def write_pcb(c: Circuit) -> str:
    nomes = sorted(c.nets())
    nets = {nome: i + 1 for i, nome in enumerate(nomes)}
    out = ["(kicad_pcb (version 20171130) (host pcbnew 5.1.10)",
           "  (general (thickness 1.6))",
           "  (page A4)",
           LAYERS, SETUP, '  (net 0 "")']
    out += [f"  (net {i} {_q(n)})" for n, i in nets.items()]
    sinais = [n for n in nomes if n not in POWER]
    for nome, desc, largura, folga, membros in (
        ("Default", "Sinais", 0.3, 0.2, sinais),
        ("Power", "Alimentacao e motores", 1.0, 0.3, [n for n in POWER if n in nets]),
    ):
        out.append(f"  (net_class {nome} {_q(desc)} (clearance {_n(folga)}) (trace_width {_n(largura)}) "
                   "(via_dia 0.8) (via_drill 0.4) (uvia_dia 0.3) (uvia_drill 0.1)")
        out += [f"    (add_net {_q(n)})" for n in membros]
        out.append("  )")
    ts = 0x5F000001
    for p in c.parts:
        out += _module(p, nets, ts)
        ts += 1
    for a, b, x, y in ((0, 0, BOARD_W, 0), (BOARD_W, 0, BOARD_W, BOARD_H),
                       (BOARD_W, BOARD_H, 0, BOARD_H), (0, BOARD_H, 0, 0)):
        out.append(f"  (gr_line (start {_n(a)} {_n(b)}) (end {_n(x)} {_n(y)}) (layer Edge.Cuts) (width 0.05))")
    for a, b, x, y in c.drawings:
        out.append(f"  (gr_line (start {_n(a)} {_n(b)}) (end {_n(x)} {_n(y)}) (layer Dwgs.User) (width 0.15))")
    out.append(f"  (gr_text {_q('Raspberry Pi Zero 2 W (fora da placa)')} (at 37.5 -10) (layer Dwgs.User)")
    out.append(f"    {_font(1.5)}")
    out.append("  )")
    for x, y, txt, size in c.texts:
        out.append(f"  (gr_text {_q(txt)} (at {_n(x)} {_n(y)}) (layer F.SilkS)")
        out.append(f"    {_font(size)}")
        out.append("  )")
    for layer in ("F.Cu", "B.Cu"):
        out += _zone(nets["GND"], layer, ts)
        ts += 1
    out.append(")")
    return "\n".join(out) + "\n"
