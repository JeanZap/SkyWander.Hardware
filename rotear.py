"""Roteia a placa com o Freerouting e preenche os planos de GND.
Rodar com o Python do KiCad:  "<KiCad>/bin/python.exe" rotear.py
Entrada: saida/skywander-placa.kicad_pcb  ->  Saída: saida/skywander-placa-roteada.kicad_pcb"""
import subprocess
import sys
from pathlib import Path

import pcbnew

RAIZ = Path(__file__).resolve().parent
SAIDA = RAIZ / "saida"
TMP = SAIDA / "rota"
JAVA = next((RAIZ / "ferramentas" / "jre25").glob("*/bin/java.exe"))
FREEROUTING = next((RAIZ / "ferramentas" / "freerouting").glob("freerouting-*.jar"))
MM = pcbnew.FromMM


def _via(board, x_mm, y_mm, dia, furo):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(MM(x_mm), MM(y_mm)))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetWidth(MM(dia))
    v.SetDrill(MM(furo))
    v.SetNet(board.FindNet("GND"))
    board.Add(v)
    return v


def _obstaculos(board, ignorar_net=None):
    out = []
    for t in board.GetTracks():
        if ignorar_net is not None and t.GetNetCode() == ignorar_net:
            continue
        camada = pcbnew.F_Cu if t.Type() == pcbnew.PCB_VIA_T else t.GetLayer()
        out.append(t.GetEffectiveShape(camada))
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.HasHole():
                out.append(p.GetEffectiveHoleShape())
            if ignorar_net is not None and p.GetNetCode() == ignorar_net:
                continue
            out.append(p.GetEffectiveShape(pcbnew.F_Cu))
            out.append(p.GetEffectiveShape(pcbnew.B_Cu))
    return out


def _livre(obstaculos, x, y, dia, folga):
    circulo = pcbnew.SHAPE_CIRCLE(pcbnew.VECTOR2I(MM(x), MM(y)), MM(dia / 2))
    return not any(o.Collide(circulo, MM(folga)) for o in obstaculos)


def vias_termicas(board) -> int:
    """Até 6 vias 0,6/0,3 mm na almofada térmica do U3 (LMR33630), só onde não colidem."""
    gnd = board.FindNet("GND").GetNetCode()
    obst = _obstaculos(board, ignorar_net=gnd)
    u3 = board.FindFootprintByReference("U3")
    cx, cy = pcbnew.ToMM(u3.GetPosition().x), pcbnew.ToMM(u3.GetPosition().y)
    n = 0
    for dx in (-0.6, 0.6):
        for dy in (-1.0, 0.0, 1.0):
            if _livre(obst, cx + dx, cy + dy, 0.6, 0.2):
                v = _via(board, cx + dx, cy + dy, 0.6, 0.3)
                obst.append(v.GetEffectiveShape(pcbnew.F_Cu))
                n += 1
    return n


def costurar(board, passo=5.0, dia=0.8, furo=0.4, folga=0.35, margem=1.2) -> int:
    """Vias de GND numa grade, onde não colidem com trilhas/vias/pads/furos."""
    caixa = board.GetBoardEdgesBoundingBox()
    largura, altura = pcbnew.ToMM(caixa.GetWidth()), pcbnew.ToMM(caixa.GetHeight())
    obst = _obstaculos(board)
    n = 0
    y = margem + 1.0
    while y <= altura - margem:
        x = margem + 1.0
        while x <= largura - margem:
            if _livre(obst, x, y, dia, folga):
                v = _via(board, x, y, dia, furo)
                obst.append(v.GetEffectiveShape(pcbnew.F_Cu))
                n += 1
            x += passo
        y += passo
    return n


def main() -> None:
    TMP.mkdir(exist_ok=True)
    board = pcbnew.LoadBoard(str(SAIDA / "skywander-placa.kicad_pcb"))

    ns = board.GetDesignSettings().m_NetSettings
    padrao = ns.GetDefaultNetclass()
    padrao.SetTrackWidth(MM(0.3))
    padrao.SetClearance(MM(0.2))
    padrao.SetViaDiameter(MM(0.8))
    padrao.SetViaDrill(MM(0.4))
    power = ns.GetNetclasses()["Power"]
    power.SetTrackWidth(MM(1.0))
    power.SetClearance(MM(0.3))
    power.SetViaDiameter(MM(1.0))
    power.SetViaDrill(MM(0.5))

    dsn, ses = TMP / "placa.dsn", TMP / "placa.ses"
    if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
        sys.exit("falha ao exportar DSN")

    cmd = [str(JAVA), "-jar", str(FREEROUTING), "--gui.enabled=false",
           "-de", str(dsn), "-do", str(ses), "-mp", "100", "-l", "en"]
    print(" ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, timeout=1800)

    if not pcbnew.ImportSpecctraSES(board, str(ses)):
        sys.exit("falha ao importar SES")

    print("vias termicas U3:", vias_termicas(board))
    print("vias de costura GND:", costurar(board))

    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    destino = SAIDA / "skywander-placa-roteada.kicad_pcb"
    board.Save(str(destino))
    print("salvo:", destino)


if __name__ == "__main__":
    main()
