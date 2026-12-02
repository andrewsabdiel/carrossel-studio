#!/usr/bin/env python3
"""Renderiza as propostas de layout e monta a prancha comparativa.

Uso:
  python propostas.py layouts/L1-panorama.html layouts/L2-faixa.html ... --slides 5
                      [--out layouts] [--largura 2000]

Para cada HTML, renderiza a faixa e as telas em <out>/<nome>/ (render_strip.py) e monta
<out>/prancha-propostas.png: uma linha por proposta, com o nome e a lógica em cima.
A lógica vem de <meta name="logica" content="..."> no HTML (opcional), por exemplo:
  <meta name="logica" content="Panorama imersivo: FB → CT → CT → FB vídeo → FB claro">
Use as mesmas fotos e textos em todas, para a comparação ser só de diagramação.
"""
import argparse
import pathlib
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

AQUI = pathlib.Path(__file__).resolve().parent


def fonte(px):
    for f in ("arial.ttf", "DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, px)
        except OSError:
            continue
    return ImageFont.load_default()


def logica(html):
    m = re.search(r'<meta\s+name="logica"\s+content="([^"]*)"', html.read_text(encoding="utf-8"))
    return m.group(1) if m else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html", nargs="+")
    ap.add_argument("--slides", type=int, required=True)
    ap.add_argument("--out", default=None, help="pasta da saída (padrão: a pasta do primeiro HTML)")
    ap.add_argument("--largura", type=int, default=2000, help="largura da prancha em px")
    a = ap.parse_args()
    htmls = [pathlib.Path(h).resolve() for h in a.html]
    out = pathlib.Path(a.out).resolve() if a.out else htmls[0].parent
    linhas = []
    for h in htmls:
        dst = out / h.stem
        r = subprocess.run([sys.executable, str(AQUI / "render_strip.py"), str(h), "--slides", str(a.slides),
                            "--out", str(dst)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            sys.exit(f"falha ao renderizar {h.name}:\n{r.stdout}{r.stderr}")
        print(f"{h.stem}: {dst}")
        faixa = Image.open(dst / "faixa.png").convert("RGB")
        linhas.append((h.stem, logica(h), faixa.resize((a.largura, round(faixa.height * a.largura / faixa.width)))))
    f1, f2, pad, cab = fonte(30), fonte(22), 24, 78
    H = sum(cab + im.height + pad for _, _, im in linhas) + pad
    prancha = Image.new("RGB", (a.largura + 2 * pad, H), "white")
    d = ImageDraw.Draw(prancha)
    y = pad
    for nome, lg, im in linhas:
        d.text((pad, y), nome, fill=(20, 20, 20), font=f1)
        if lg:
            d.text((pad, y + 40), lg, fill=(90, 90, 90), font=f2)
        prancha.paste(im, (pad, y + cab))
        y += cab + im.height + pad
    destino = out / "prancha-propostas.png"
    prancha.save(destino)
    print(f"prancha: {destino}")


if __name__ == "__main__":
    main()
