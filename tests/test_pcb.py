"""Lê o .kicad_pcb gerado (parser próprio) e confere conectividade e geometria."""
from collections import defaultdict
from itertools import combinations

import pytest

from gerador.circuito import build, BOARD_W, BOARD_H
from gerador.kicad_pcb import write_pcb
from sexp import parse, filhos, filho

CLEARANCE_MIN = 0.2


@pytest.fixture(scope="module")
def pcb():
    return parse(write_pcb(build()))


def _modulos(pcb):
    out = {}
    for m in filhos(pcb, "module"):
        ref = next(t[2] for t in filhos(m, "fp_text") if t[1] == "reference")
        at = filho(m, "at")
        x, y = float(at[1]), float(at[2])
        pads = []
        for p in filhos(m, "pad"):
            pat = filho(p, "at")
            size = filho(p, "size")
            net = filho(p, "net")
            pads.append({
                "num": p[1], "kind": p[2], "shape": p[3],
                "x": x + float(pat[1]), "y": y + float(pat[2]),
                "w": float(size[1]), "h": float(size[2]),
                "net": net[2] if net else None,
            })
        cy = [l for l in filhos(m, "fp_line") if filho(l, "layer")[1] == "F.CrtYd"]
        xs = [x + float(filho(l, k)[1]) for l in cy for k in ("start", "end")]
        ys = [y + float(filho(l, k)[2]) for l in cy for k in ("start", "end")]
        out[ref] = {"pads": pads, "court": (min(xs), min(ys), max(xs), max(ys))}
    return out


def _caixa(p):
    return (p["x"] - p["w"] / 2, p["y"] - p["h"] / 2, p["x"] + p["w"] / 2, p["y"] + p["h"] / 2)


def _folga(a, b):
    dx = max(a[0] - b[2], b[0] - a[2], 0)
    dy = max(a[1] - b[3], b[1] - a[3], 0)
    return (dx * dx + dy * dy) ** 0.5


def test_nets_declaradas_uma_vez_e_net_zero_vazia(pcb):
    nets = filhos(pcb, "net")
    assert nets[0][1:] == ["0", ""]
    nomes = [n[2] for n in nets]
    assert len(nomes) == len(set(nomes))
    assert set(nomes[1:]) == set(build().nets())


def test_conectividade_dos_pads_igual_ao_modelo(pcb):
    lido = defaultdict(set)
    for ref, m in _modulos(pcb).items():
        for p in m["pads"]:
            if p["net"]:
                lido[p["net"]].add((ref, p["num"]))
    esperado = {n: set(v) for n, v in build().nets().items()}
    assert dict(lido) == esperado


def test_pads_dentro_da_placa(pcb):
    for ref, m in _modulos(pcb).items():
        for p in m["pads"]:
            x1, y1, x2, y2 = _caixa(p)
            assert x1 >= 0.3 and y1 >= 0.3 and x2 <= BOARD_W - 0.3 and y2 <= BOARD_H - 0.3, (ref, p["num"])


def test_courtyards_nao_se_sobrepoem(pcb):
    mods = _modulos(pcb)
    for (ra, a), (rb, b) in combinations(mods.items(), 2):
        ca, cb = a["court"], b["court"]
        sobrepoe = ca[0] < cb[2] and cb[0] < ca[2] and ca[1] < cb[3] and cb[1] < ca[3]
        assert not sobrepoe, (ra, rb)


def test_courtyards_dentro_da_placa_exceto_o_zero(pcb):
    for ref, m in _modulos(pcb).items():
        x1, y1, x2, y2 = m["court"]
        if ref == "U4":  # o Zero passa da borda de cima de propósito (antena no ar)
            assert y1 < 0 and y2 <= BOARD_H
            continue
        assert x1 >= 0 and y1 >= 0 and x2 <= BOARD_W and y2 <= BOARD_H, ref


def test_folga_entre_pads_de_nets_diferentes_no_mesmo_componente(pcb):
    for ref, m in _modulos(pcb).items():
        for a, b in combinations(m["pads"], 2):
            if a["net"] == b["net"] and a["net"] is not None:
                continue
            assert _folga(_caixa(a), _caixa(b)) >= CLEARANCE_MIN, (ref, a["num"], b["num"])


def test_contorno_fechado(pcb):
    linhas = [l for l in filhos(pcb, "gr_line") if filho(l, "layer")[1] == "Edge.Cuts"]
    pontos = defaultdict(int)
    for l in linhas:
        for k in ("start", "end"):
            pontos[(filho(l, k)[1], filho(l, k)[2])] += 1
    assert linhas and all(v == 2 for v in pontos.values())


def test_pino_1_do_zero_e_quadrado_e_no_lugar(pcb):
    u4 = _modulos(pcb)["U4"]
    p1 = next(p for p in u4["pads"] if p["num"] == "1")
    p2 = next(p for p in u4["pads"] if p["num"] == "2")
    assert p1["shape"] == "rect"
    assert p1["y"] < p2["y"]  # fileira ímpar do lado do corpo do Zero
    assert abs(p1["x"] - p2["x"]) < 1e-6


def test_zonas_de_gnd_nas_duas_faces(pcb):
    zonas = filhos(pcb, "zone")
    camadas = {filho(z, "layer")[1] for z in zonas if filho(z, "net_name")[1] == "GND"}
    assert camadas == {"F.Cu", "B.Cu"}
