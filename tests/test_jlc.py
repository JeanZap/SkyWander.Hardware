import re

from gerador.circuito import build
from gerador.jlc import LCSC, ROTACAO, montado_pela_jlc, pecas


def test_toda_peca_smd_tem_codigo_lcsc():
    c = build()
    faltando = [p.ref for p in pecas(c) if (p.value, p.footprint.name) not in LCSC]
    assert faltando == []


def test_codigos_lcsc_bem_formados():
    assert all(re.fullmatch(r"C\d+", codigo) for codigo, _ in LCSC.values())


def test_tht_e_jumpers_ficam_de_fora():
    c = build()
    fora = {p.ref for p in c.parts if not montado_pela_jlc(p)}
    assert {"U1", "U2", "U4", "J1", "J2", "J3", "SW1", "JP1", "JP2", "JP3", "JP4", "H1"} <= fora
    assert {"U3", "Q1", "L1", "F1", "C1", "R7", "D3"} <= {p.ref for p in pecas(c)}


def test_rotacao_so_para_footprints_existentes():
    nomes = {p.footprint.name for p in build().parts}
    assert set(ROTACAO) <= nomes
