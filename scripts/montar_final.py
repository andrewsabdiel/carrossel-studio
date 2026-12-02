#!/usr/bin/env python3
"""Monta o carrossel final a partir de uma proposta base, trocando telas por telas de outras.

Uso:
  python montar_final.py --base layouts/L1-panorama.html --tela 1=layouts/L3-quadros.html
                         [--tela 5=layouts/L2-faixa.html] --out carrossel.html [--w 1080]

Cada tela é a <section> cuja posição é left:(k-1)*w px. A seção da tela k da base é trocada
pela seção da mesma posição no outro arquivo. Caminhos relativos (url(...), src, href) são
reescritos para continuar valendo a partir da pasta de --out.

Limites (o script avisa):
- Elementos fora das <section> (panorama que atravessa a divisa, luzes, palavras-fantasma)
  vêm só da base. Se a tela trocada dependia de um elemento desses no outro arquivo, ele
  não vem junto: confira a prévia.
- Se a tela trocada encosta numa divisa com continuidade na base, a junção pode quebrar.
Rode render_strip.py e qa_check.py no resultado.
"""
import argparse
import os
import pathlib
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

SEC = r'<section\b[^>]*?left:\s*{left}(?:px)?(?=[;"\s])[^>]*>.*?</section>'
URL = re.compile(r'''(url\(\s*['"]?|\b(?:src|href)=")([^'")]+)''')


def rebase(html, de, para):
    """Reescreve caminhos relativos de um HTML que estava em `de` para valer em `para`."""
    def fix(m):
        p = m.group(2)
        if re.match(r'^(?:[a-z]+:|/|#|data:)', p, re.I):
            return m.group(0)
        alvo = (de / p).resolve()
        try:
            novo = os.path.relpath(alvo, para).replace(os.sep, "/")
        except ValueError:          # outro disco (Windows): caminho absoluto
            novo = alvo.as_uri()
        return m.group(1) + novo
    return URL.sub(fix, html)


def secao(html, k, w):
    m = re.search(SEC.format(left=(k - 1) * w), html, re.S)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--tela", action="append", default=[], help="k=arquivo.html (repetível)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--w", type=int, default=1080)
    a = ap.parse_args()
    base = pathlib.Path(a.base).resolve()
    out = pathlib.Path(a.out).resolve()
    html = rebase(base.read_text(encoding="utf-8"), base.parent, out.parent)
    for t in a.tela:
        k, arq = t.split("=", 1)
        k, arq = int(k), pathlib.Path(arq).resolve()
        outro = rebase(arq.read_text(encoding="utf-8"), arq.parent, out.parent)
        mb, mo = secao(html, k, a.w), secao(outro, k, a.w)
        if not mb or not mo:
            sys.exit(f"tela {k}: <section> com left:{(k - 1) * a.w}px não encontrada em "
                     f"{'base' if not mb else arq.name}")
        html = html[:mb.start()] + mo.group(0) + html[mb.end():]
        sem_secoes = re.sub(r'<section\b.*?</section>', '', outro, flags=re.S)
        fora = sum(1 for x in re.findall(r'<div\b[^>]*?left:\s*(-?\d+)px', sem_secoes)
                   if (k - 1) * a.w - a.w // 2 <= int(x) < k * a.w)
        print(f"tela {k}: veio de {arq.name}" + (f" (o arquivo tem {fora} elemento(s) fora das seções; "
                                                   "confira se a tela dependia de algum)" if fora else ""))
    html = re.sub(r'<!--\s*L\d[^>]*-->', f'<!-- montado: base {base.name}; ' +
                  ", ".join(a.tela) + ' -->', html, count=1)
    out.write_text(html, encoding="utf-8")
    print(f"ok: {out}")


if __name__ == "__main__":
    main()
