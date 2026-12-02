"""Gera Gerbers + furação (ZIP para a JLCPCB), relatório DRC e imagens a partir da placa roteada."""
import csv
import json
import os
import shutil
import subprocess
import zipfile
from pathlib import Path

from gerador.circuito import build
from gerador.jlc import escrever_bom, escrever_cpl

RAIZ = Path(__file__).resolve().parent
SAIDA = RAIZ / "saida"
PCB = SAIDA / "skywander-placa-roteada.kicad_pcb"
CLI = Path(os.environ.get("KICAD_CLI", Path.home() / "AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe"))
CAMADAS = "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"


def run(*args):
    subprocess.run([str(CLI), *args], check=True)


def main() -> None:
    gerber = SAIDA / "gerber"
    shutil.rmtree(gerber, ignore_errors=True)
    gerber.mkdir()

    run("pcb", "drc", "--format", "json", "--severity-error", "--refill-zones", "--save-board",
        "-o", str(SAIDA / "drc.json"), str(PCB))
    drc = json.loads((SAIDA / "drc.json").read_text(encoding="utf-8"))
    erros = len(drc["violations"]) + len(drc["unconnected_items"])
    if erros:
        raise SystemExit(f"DRC com {erros} erro(s); veja saida/drc.json")

    run("pcb", "export", "gerbers", "--layers", CAMADAS, "--subtract-soldermask", "-o", str(gerber), str(PCB))
    run("pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute",
        "--excellon-units", "mm", "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2", "-o", str(gerber) + os.sep, str(PCB))

    zip_path = SAIDA / "skywander-gerbers-jlcpcb.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(gerber.iterdir()):
            z.write(f, f.name)

    pos = SAIDA / "posicoes-kicad.csv"
    run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front", "-o", str(pos), str(PCB))
    with open(pos, encoding="utf-8") as f:
        posicoes = {r["Ref"]: (float(r["PosX"]), float(r["PosY"]), float(r["Rot"])) for r in csv.DictReader(f)}
    circuito = build()
    escrever_bom(circuito, SAIDA / "jlcpcb-bom.csv")
    escrever_cpl(circuito, posicoes, SAIDA / "jlcpcb-cpl.csv")

    for lado in ("top", "bottom"):
        run("pcb", "render", "--side", lado, "--width", "1600", "--height", "1100", "--quality", "high",
            "-o", str(SAIDA / f"render-{lado}.png"), str(PCB))
    print("ok:", zip_path)


if __name__ == "__main__":
    main()
