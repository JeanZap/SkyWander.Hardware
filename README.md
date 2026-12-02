# SkyWander — placa controladora (rev A)

Placa de 100 × 62 mm, 2 camadas. Nela vão soldados um Raspberry Pi Zero 2 W, dois módulos TMC2209 e a fonte 12 V → 5 V.
Design: `docs/superpowers/specs/2026-12-02-placa-controladora-design.md` no repositório SkyWander.Api.

## Pedir a placa (pronto)

O arquivo **`saida/skywander-gerbers-jlcpcb.zip`** tem os Gerbers e a furação da placa roteada. Ele passou no DRC do KiCad sem erros e sem ligações faltando.

1. Entre em jlcpcb.com e clique em **Order now / Add gerber file**. Envie o ZIP.
2. Deixe as opções padrão: 2 camadas, 1,6 mm, HASL. A cor é à sua escolha.
3. O site mostra a placa. Confira e finalize o pedido.

Imagens da placa pronta: `saida/render-top.png` e `saida/render-bottom.png`.

### Com montagem SMD pela JLCPCB

A JLCPCB solda as 31 peças SMD (lado de cima). Você solda o resto: Raspberry Pi Zero 2 W, os dois módulos TMC2209, J1, J2, J3 e SW1.

1. No pedido da placa, ligue **PCB Assembly**. Escolha **Economic**, lado **Top**, e confirme os furos de ferramental ("Added by JLCPCB").
2. Envie **`saida/jlcpcb-bom.csv`** como BOM e **`saida/jlcpcb-cpl.csv`** como CPL (pick-and-place).
3. Na lista de peças, confira se todas aparecem com estoque. Se faltar alguma, escolha uma equivalente com o mesmo encapsulamento.
4. Na prévia de posicionamento, confira a **rotação e a polaridade**. Corrija ali se algo estiver girado:
   - U3 e Q1: o pino 1 vai na bolinha da serigrafia.
   - C1, C13 e C16: o + fica do lado do "+".
   - D1, D2 e D3: o catodo fica do lado do traço.

Os códigos LCSC foram conferidos no catálogo da JLCPCB em 2026-12-02 e estão em `gerador/jlc.py`. Nove são peças "Extended", com taxa de carga de cerca de US$ 3 cada.

## Arquivos

| Arquivo | O que é |
|---|---|
| `saida/skywander-gerbers-jlcpcb.zip` | Gerbers + furação (PTH/NPTH) para fabricar |
| `saida/skywander-placa-roteada.kicad_pcb` | Placa roteada; abre no KiCad 10 |
| `saida/skywander-placa.kicad_pcb` | Placa sem trilhas (posicionamento), gerada pelo script |
| `saida/bom.csv` | Lista de materiais |
| `saida/drc.json` | Relatório do DRC |

## Regerar tudo depois de uma mudança

Edite `gerador/circuito.py` e rode, nesta ordem:

```
python -m pytest tests          # mapa de pinos, nets, sobreposições e folgas
python gerar.py                 # placa posicionada, BOM
"%LOCALAPPDATA%\Programs\KiCad.0in\python.exe" rotear.py   # Freerouting, vias de GND, planos
python fabricar.py              # DRC (para em caso de erro), Gerbers, furação, imagens
```

`ferramentas/` (fora do git) guarda o Freerouting e um Java 25 portátil, usado só pelo roteador. O Java do sistema não muda. Para montar a pasta:

- **Freerouting 2.6.0:** baixe `freerouting-2.6.0.jar` em github.com/freerouting/freerouting/releases e coloque em `ferramentas/freerouting/`.
- **Java 25:** baixe o JRE 25 Temurin para Windows x64 (ZIP) em adoptium.net e extraia em `ferramentas/jre25/`.
- **KiCad 10:** `winget install KiCad.KiCad`.

## O que conferir antes de fabricar

- **Pinagem do módulo TMC2209.** A placa usa o padrão StepStick:
  - Lado esquerdo, de cima para baixo: EN, MS1, MS2, PDN_UART, PDN, CLK, STEP, DIR.
  - Lado direito, de cima para baixo: VM, GND, 2B, 2A, 1A, 1B, VIO, GND.
  - Os pinos 4 a 6 ficam sem ligação. Compare com o módulo comprado (BTT, FYSETC…).
- **Cabos dos motores** (J2 e J3, nesta ordem):
  - Pino 1: 1A. Pino 2: 1B. Pino 3: 2A. Pino 4: 2B.
  - 1A–1B é uma bobina e 2A–2B a outra. Meça com o multímetro: os dois fios de uma mesma bobina têm poucos ohms entre si.
- **Indutor e capacitores do LMR33630.** Valores de partida: 6,8 µH e 4 × 22 µF. Confirme na tabela "5 V / 400 kHz" do datasheet da TI.
- **Footprints aproximados** do borne (J1), do botão 6×6 (SW1) e do indutor (L1). Troque pelo footprint exato da peça LCSC escolhida.

## Montagem

1. Encomende com a montagem SMD da JLCPCB para os componentes pequenos, ou solde à mão.
2. Solde os módulos TMC2209 direto na placa, sem soquete.
3. **Antes de soldar o Zero:** com 12 V ligados e sem o Zero, confira os 5,0 V nos pinos 2/4 do header.
4. Ajuste o Vref dos TMC2209 para a corrente dos motores.
5. O **Zero 2 W** fica com o corpo para fora da borda de cima, assim a antena fica livre. Ele recebe uma barra de pinos macho 2×20 soldada nas duas placas e é preso pelos 2 furos M2.5 com espaçadores. A face de componentes do Zero fica para cima.
6. **Microstepping** (JP1–JP4): uma ponte de solda entre os pads 1 e 2 deixa o pino em nível alto. Com MS1 e MS2 em nível alto, o modo é 1/16. Sem ponte, os pull-downs internos do TMC2209 dão 1/8.
7. **Não alimente o Zero pela micro-USB** com a placa ligada. Ele já recebe 5 V pelo header.

## Diferenças em relação ao design aprovado

- **Sem porta USB-A.** Com o Zero para fora da placa, as trilhas de USB dele ficam no ar. O gamepad com fio usa um adaptador OTG rígido na micro-USB de dados do Zero, que fica exposta na borda. Gamepad Bluetooth funciona sem adaptador.
- **O Zero fica para fora da borda** em vez de ter uma área sem cobre sob ele. A posição exata da antena não está documentada, então tirar a placa de baixo do Zero resolve sem depender dela, e a placa fica menor.
