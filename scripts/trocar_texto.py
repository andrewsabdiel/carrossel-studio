#!/usr/bin/env python3
"""Troca uma frase em todas as peças de uma campanha de uma vez (post, Story, Reel, legendas).

Uso:
  python trocar_texto.py --de "frase antiga" --para "frase nova" pasta1 pasta2 arquivo.html ...
                         [--aplicar] [--ext .html,.txt,.md,.json]

Sem --aplicar, só mostra onde a frase aparece (simulação). Com --aplicar, troca e lista as
fontes visuais alteradas (.html), que precisam ser renderizadas de novo: a troca no texto
não muda PNG nem MP4 já exportados. Ignora pastas de versões antigas (versoes/, review/,
out/, layouts/) para não reescrever o histórico; passe o caminho explicitamente se quiser.

A frase pode aparecer com pontuação diferente (ponto final vs. vírgula numa legenda): rode
uma vez para cada variante, ou use --de várias vezes.
"""
import argparse
import pathlib
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

PULAR = {"versoes", "review", "out", "layouts", "node_modules", ".git"}


def arquivos(alvos, exts):
    for a in alvos:
        p = pathlib.Path(a)
        if p.is_file():
            yield p
        elif p.is_dir():
            for f in p.rglob("*"):
                if f.is_file() and f.suffix.lower() in exts and not (PULAR & set(x.name for x in f.parents)):
                    yield f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--de", action="append", required=True)
    ap.add_argument("--para", action="append", required=True)
    ap.add_argument("alvos", nargs="+")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--ext", default=".html,.txt,.md,.json")
    a = ap.parse_args()
    if len(a.de) != len(a.para):
        sys.exit("use um --para para cada --de")
    exts = {e.strip().lower() for e in a.ext.split(",")}
    total, html = 0, []
    for f in sorted(set(arquivos(a.alvos, exts))):
        s = f.read_text(encoding="utf-8")
        n = sum(s.count(d) for d in a.de)
        if not n:
            continue
        total += n
        print(f"{n}× {f}")
        if a.aplicar:
            for d, p in zip(a.de, a.para):
                s = s.replace(d, p)
            f.write_text(s, encoding="utf-8")
            if f.suffix.lower() == ".html":
                html.append(f)
    print(f"{total} ocorrência(s)" + ("" if a.aplicar else " — simulação; rode com --aplicar para trocar"))
    if html:
        print("Renderize de novo (os PNG/MP4 exportados ainda têm o texto antigo):")
        for f in html:
            print(f"  {f}")


if __name__ == "__main__":
    main()
