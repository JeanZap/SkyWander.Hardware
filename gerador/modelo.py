"""Modelo mínimo de placa: footprints com pads, peças posicionadas e nets."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Pad:
    number: str  # "" para furo não metalizado
    kind: str  # smd | thru_hole | np_thru_hole
    shape: str  # rect | circle | oval
    x: float
    y: float
    w: float
    h: float
    drill: float = 0.0


@dataclass(frozen=True)
class Footprint:
    name: str
    pads: tuple[Pad, ...]
    courtyard: tuple[float, float, float, float]  # x1, y1, x2, y2 relativos à origem
    silk: tuple[tuple, ...] = ()  # ("line", x1, y1, x2, y2) | ("circle", cx, cy, r) | ("text", x, y, txt)
    fab: tuple[tuple, ...] = ()
    ref_at: tuple[float, float] | None = None
    ref_hidden: bool = False

    def pad_numbers(self) -> set[str]:
        return {p.number for p in self.pads if p.number}


@dataclass
class Part:
    ref: str
    kind: str
    value: str
    footprint: Footprint
    at: tuple[float, float]
    spec: str = ""  # requisito / sugestão de peça para a BOM
    nets: dict[str, str] = field(default_factory=dict)  # número do pad -> net
    nc: set[str] = field(default_factory=set)
    pin_names: dict[str, str] = field(default_factory=dict)
    ref_at: tuple[float, float] | None = None  # sobrepõe o do footprint


@dataclass
class Circuit:
    parts: list[Part] = field(default_factory=list)
    texts: list[tuple[float, float, str, float]] = field(default_factory=list)  # x, y, texto, tamanho
    drawings: list[tuple[float, float, float, float]] = field(default_factory=list)  # linhas em Dwgs.User

    def add(self, part: Part) -> Part:
        self.parts.append(part)
        return part

    def part(self, ref: str) -> Part:
        return next(p for p in self.parts if p.ref == ref)

    def nets(self) -> dict[str, list[tuple[str, str]]]:
        out: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for p in self.parts:
            for numero, net in p.nets.items():
                out[net].append((p.ref, numero))
        return dict(out)
