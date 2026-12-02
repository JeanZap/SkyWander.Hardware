"""Parser mínimo de S-expressions (independente do gerador) para testar o .kicad_pcb."""
import re

_TOKEN = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)')


def parse(texto):
    pilha = [[]]
    pos = 0
    while pos < len(texto):
        m = _TOKEN.match(texto, pos)
        if not m:
            if texto[pos:].strip() == "":
                break
            raise ValueError(f"lixo em {pos}: {texto[pos:pos+20]!r}")
        tok = m.group(1)
        pos = m.end()
        if tok == "(":
            pilha.append([])
        elif tok == ")":
            fechado = pilha.pop()
            pilha[-1].append(fechado)
        else:
            pilha[-1].append(tok[1:-1] if tok.startswith('"') else tok)
    assert len(pilha) == 1, "parênteses desbalanceados"
    return pilha[0][0]


def filhos(no, nome):
    return [x for x in no if isinstance(x, list) and x and x[0] == nome]


def filho(no, nome):
    achados = filhos(no, nome)
    return achados[0] if achados else None
