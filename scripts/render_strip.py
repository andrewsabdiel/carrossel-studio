#!/usr/bin/env python3
"""Renderiza um carrossel montado como faixa contínua e fatia em telas.

Uso:
  python render_strip.py carrossel.html --slides 5 --out . [--video 3,5] [--w 1080] [--h 1350]

Gera em --out:
  faixa.png                  a faixa inteira (N*w x h)
  tela-01_1080x1350.png ...  cada tela
  previa.png                 prévia a 50%, com um respiro preto entre as telas
  overlay-03.png ...         (com --video) camada transparente da tela, sem as mídias
  fundo-03.png ...           (com --video) só as mídias da tela: a camada que se move

Marque com data-media tudo que deve se mover junto com a foto (foto, degradê sobre ela).

--camadas-escala 2 gera fundo/overlay em 2x (2160x2700). Use quando o vídeo amplia a foto
(zoom, respiração de câmera): ampliar uma camada de 1080 px deixa a imagem mole e reprova
portões de resolução das ferramentas de vídeo. As telas PNG continuam em 1x.
"""
import argparse
import os
import pathlib
import shutil
import subprocess
import sys

from PIL import Image

CANDIDATES = [
    os.environ.get("CHROME", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
]

# Esconde mídias e fundos para gerar a camada de texto/vidro das telas de vídeo.
OVERLAY_CSS = (
    "<style>html,body,.strip,.slide{background:transparent!important}"
    "[data-media]{visibility:hidden!important}</style>"
)
# Mostra só as mídias (e o fundo da tela): camada que se move no vídeo.
BACKGROUND_CSS = (
    "<style>.strip *:not([data-media]):not(.slide){visibility:hidden!important}"
    "[data-media],[data-media] *{visibility:visible!important}</style>"
)


def find_chrome():
    for c in CANDIDATES:
        if not c:
            continue
        if os.path.isfile(c):
            return c
        found = shutil.which(c)
        if found:
            return found
    sys.exit("Chrome/Chromium não encontrado. Defina a variável CHROME com o caminho do executável.")


def shot(chrome, html_file, out, w, h, transparent=False, scale=1):
    out = pathlib.Path(out).resolve()
    if out.exists():
        out.unlink()
    args = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--no-first-run", "--disable-sync",
            f"--force-device-scale-factor={scale}", f"--window-size={w},{h}",
            "--virtual-time-budget=10000", f"--screenshot={out}"]
    if transparent:
        args.append("--default-background-color=00000000")
    args.append(pathlib.Path(html_file).resolve().as_uri())
    subprocess.run(args, capture_output=True, timeout=300)
    if not out.exists():
        sys.exit(f"Falha ao renderizar {html_file}")
    im = Image.open(out)
    W, H = round(w * scale), round(h * scale)
    if im.size != (W, H):
        print(f"AVISO: {out.name} saiu {im.size}, esperado {(W, H)}; recortando.")
        im.crop((0, 0, W, H)).save(out)
    return out


def with_css(src_html, css):
    if "</head>" in src_html:
        return src_html.replace("</head>", css + "</head>", 1)
    return css + src_html


def seam_report(tiles):
    for i in range(len(tiles) - 1):
        a = tiles[i].convert("RGB")
        b = tiles[i + 1].convert("RGB")
        w, h = a.size
        diff = 0
        for y in range(0, h, 2):
            pa = a.getpixel((w - 1, y))
            pb = b.getpixel((0, y))
            diff += sum(abs(pa[c] - pb[c]) for c in range(3)) / 3
        print(f"divisa {i + 1}|{i + 2}: diferença média {diff / (h / 2):.1f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--slides", type=int, required=True)
    ap.add_argument("--out", default=".")
    ap.add_argument("--w", type=int, default=1080)
    ap.add_argument("--h", type=int, default=1350)
    ap.add_argument("--video", default="", help="telas de vídeo, ex.: 3,5")
    ap.add_argument("--camadas-escala", type=float, default=1,
                    help="escala das camadas fundo/overlay das telas de vídeo (ex.: 2)")
    a = ap.parse_args()

    chrome = find_chrome()
    src = pathlib.Path(a.html).resolve()
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    W = a.w * a.slides

    faixa = shot(chrome, src, out / "faixa.png", W, a.h)
    strip = Image.open(faixa).convert("RGB")
    tiles = []
    for i in range(a.slides):
        t = strip.crop((i * a.w, 0, (i + 1) * a.w, a.h))
        t.save(out / f"tela-{i + 1:02d}_{a.w}x{a.h}.png")
        tiles.append(t)

    gap = 12
    prev = Image.new("RGB", (W + gap * (a.slides - 1), a.h), "black")
    for i, t in enumerate(tiles):
        prev.paste(t, (i * (a.w + gap), 0))
    prev.resize((prev.width // 2, prev.height // 2)).save(out / "previa.png")

    videos = [int(v) for v in a.video.split(",") if v.strip()]
    if videos:
        # Arquivo temporário ao lado da fonte, para manter os caminhos relativos.
        tmp = src.with_name(f"_camada_{src.stem}.html")
        text = src.read_text(encoding="utf-8")
        try:
            for css, name, transp, mode in ((OVERLAY_CSS, "overlay", True, "RGBA"),
                                            (BACKGROUND_CSS, "fundo", False, "RGB")):
                tmp.write_text(with_css(text, css), encoding="utf-8")
                sc = a.camadas_escala
                layer = shot(chrome, tmp, out / f"_{name}_faixa.png", W, a.h, transparent=transp, scale=sc)
                full = Image.open(layer).convert(mode)
                for k in videos:
                    box = (round((k - 1) * a.w * sc), 0, round(k * a.w * sc), round(a.h * sc))
                    full.crop(box).save(out / f"{name}-{k:02d}.png")
                full.close()
                layer.unlink()
        finally:
            tmp.unlink(missing_ok=True)

    print(f"{a.slides} telas de {a.w}x{a.h} em {out}")
    seam_report(tiles)


if __name__ == "__main__":
    main()
