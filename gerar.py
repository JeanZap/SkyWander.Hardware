"""Gera saida/skywander-placa.kicad_pcb e saida/bom.csv."""
import csv
import zipfile
from collections import defaultdict
from pathlib import Path

from gerador.circuito import build
from gerador.kicad_pcb import write_pcb

SAIDA = Path(__file__).resolve().parent / "saida"


def main() -> None:
    c = build()
    SAIDA.mkdir(exist_ok=True)
    (SAIDA / "skywander-placa.kicad_pcb").write_text(write_pcb(c), encoding="utf-8", newline="\n")

    grupos = defaultdict(list)
    for p in c.parts:
        if p.kind == "H":
            continue
        grupos[(p.value, p.footprint.name, p.spec)].append(p.ref)
    with open(SAIDA / "bom.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Qtd", "Referencias", "Valor", "Footprint", "Especificacao"])
        for (valor, foot, spec), refs in sorted(grupos.items(), key=lambda kv: kv[1][0]):
            w.writerow([len(refs), " ".join(refs), valor, foot, spec])
    # ZIP para importação no EasyEDA (placa + arquivo de projeto KiCad 5 mínimo)
    pro = "update=\nversion=1\nlast_client=kicad\n[general]\nversion=1\nRootSch=\nBoardNm=\n[pcbnew]\nversion=1\n"
    with zipfile.ZipFile(SAIDA / "skywander-placa.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(SAIDA / "skywander-placa.kicad_pcb", "skywander-placa.kicad_pcb")
        z.writestr("skywander-placa.pro", pro)
    print(f"Gerado em {SAIDA}")


if __name__ == "__main__":
    main()
