#!/usr/bin/env python3
"""Deriva Stories (1080x1920) das telas de um carrossel, com a mesma linguagem visual.

Uso:
  python derivar_story.py carrossel.html --telas 1,5 --out story/
                          [--foto 1=fotos/originais/capa.png] [--foco 1=0.5,0.6]
                          [--chamada 5] [--w 1080]

Para cada tela k pedida:
  - lê da <section> da tela: cabeçalho (.hd), título (h1/h2), apoio (primeiro <p>) e
    chamada (.pill), e a foto usada (primeiro url(...) da seção ou de um elemento
    data-media que caia na tela);
  - recorta a foto em 9:16 na resolução nativa (use --foto para apontar o ORIGINAL em alta;
    sem ele, usa a foto da tela, que pode ser estreita demais);
  - monta story-0k.html com as folhas de estilo do carrossel (mesmas fontes, cores,
    cabeçalho, vidro) e renderiza story-0k_1080x1920.png.
Grava também textos.json (textos e fotos de cada tela), útil para um Story em vídeo feito
pela skill de vídeo do projeto.

O Story estático deixa livre a faixa do sticker de link (y ≈ 1250–1450) quando a tela
tem chamada. O sticker é adicionado à mão no Instagram.
"""
import argparse
import html as H
import json
import os
import pathlib
import re
import sys

from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from render_strip import find_chrome, shot  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

SEC = r'<section\b[^>]*?left:\s*{left}(?:px)?(?=[;"\s])[^>]*>(.*?)</section>'


def texto(fragmento):
    return H.unescape(re.sub(r"<[^>]+>", "", fragmento or "")).strip()


def achar(padrao, s):
    m = re.search(padrao, s, re.S)
    return texto(m.group(1)) if m else ""


def foto_da_tela(doc, sec, k, w):
    m = re.search(r"url\(['\"]?([^'\")]+)", sec)
    if m:
        return m.group(1)
    for m in re.finditer(r'<div\b[^>]*data-media[^>]*>', doc):
        tag = m.group(0)
        lm, um = re.search(r'left:\s*(-?\d+)px', tag), re.search(r"url\(['\"]?([^'\")]+)", tag)
        if lm and um and (k - 1) * w <= int(lm.group(1)) < k * w:
            return um.group(1)
    return None


def recorte_916(src, dst, foco):
    im = Image.open(src).convert("RGB")
    W, Hh = im.size
    ratio = 9 / 16
    cw, ch = (W, W / ratio) if W / Hh < ratio else (Hh * ratio, Hh)
    fx, fy = foco
    x0 = min(max(0.0, fx * W - cw / 2), W - cw)
    y0 = min(max(0.0, fy * Hh - ch / 2), Hh - ch)
    c = im.crop(tuple(round(v) for v in (x0, y0, x0 + cw, y0 + ch)))
    c.save(dst)
    if c.width < 1080:
        print(f"  AVISO: recorte 9:16 com {c.width}x{c.height}; a tela tem 1080x1920 — use --foto com o original em alta")
    return c.size


PAGINA = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">{css}
<style>
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#111}}
.st{{position:absolute;inset:0;overflow:hidden;font-family:Inter,sans-serif}}
.st .bg{{position:absolute;inset:0;background:url('{foto}') center/cover}}
.st{{color:#fff}}
.st .sh{{position:absolute;inset:0;background:linear-gradient(180deg,color-mix(in srgb,var(--ink,#000) 82%,transparent) 0%,color-mix(in srgb,var(--ink,#000) 45%,transparent) 30%,transparent 52%)}}
.st .hd{{top:96px;z-index:5;color:#fff;opacity:.75}}
.st h1{{position:absolute;left:80px;top:200px;width:920px;font-size:96px;margin:0;color:#fff;z-index:5}}
.st p.ap{{position:absolute;left:80px;width:880px;font-size:40px;margin:0;color:rgba(255,255,255,.88);z-index:5}}
.st .pill{{position:absolute;left:80px;height:104px;font-size:34px;padding:0 48px;z-index:6}}
</style></head><body><div class="st {classe}">
 <div class="bg"></div><div class="sh"></div>
 {hd}
 <h1>{titulo}</h1>
 {apoio}
 {chamada}
</div></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--telas", required=True, help="ex.: 1,5")
    ap.add_argument("--out", required=True)
    ap.add_argument("--foto", action="append", default=[], help="k=original.png (repetível)")
    ap.add_argument("--foco", action="append", default=[], help="k=fx,fy (repetível)")
    ap.add_argument("--chamada", default="", help="telas que levam a chamada, ex.: 5")
    ap.add_argument("--w", type=int, default=1080)
    a = ap.parse_args()
    src = pathlib.Path(a.html).resolve()
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    doc = src.read_text(encoding="utf-8")
    fotos = {int(x.split("=", 1)[0]): pathlib.Path(x.split("=", 1)[1]).resolve() for x in a.foto}
    focos = {int(x.split("=", 1)[0]): tuple(float(v) for v in x.split("=", 1)[1].split(",")) for x in a.foco}
    chamadas = {int(x) for x in a.chamada.split(",") if x.strip()}
    css = "\n".join(
        f'<link rel="stylesheet" href="{(src.parent / h).resolve().as_uri()}">'
        for h in re.findall(r'<link[^>]*rel="stylesheet"[^>]*href="([^"]+)"', doc) if not h.startswith("http"))
    css += "\n" + "\n".join(f'<link rel="stylesheet" href="{h}">'
                            for h in re.findall(r'<link[^>]*rel="stylesheet"[^>]*href="(https?://[^"]+)"', doc))
    chrome = find_chrome()
    registro = []
    for k in [int(x) for x in a.telas.split(",") if x.strip()]:
        m = re.search(SEC.format(left=(k - 1) * a.w), doc, re.S)
        if not m:
            sys.exit(f"tela {k}: <section> não encontrada")
        sec = m.group(1)
        classe = re.search(r'<section\b[^>]*class="([^"]*)"', m.group(0))
        classe = " ".join(c for c in (classe.group(1).split() if classe else []) if c in ("dark", "light"))
        hd_a = achar(r'<div class="hd"[^>]*>\s*<span>(.*?)</span>', sec)
        hd_b = achar(r'<div class="hd"[^>]*>.*?<i>(.*?)</i>', sec)
        tit = achar(r'<h[12][^>]*>(.*?)</h[12]>', sec)
        apo = achar(r'<p\b[^>]*>(.*?)</p>', sec)
        cta = achar(r'<div class="pill[^"]*"[^>]*>(.*?)</div>', sec)
        f_rel = foto_da_tela(doc, sec, k, a.w)
        f_src = fotos.get(k) or ((src.parent / f_rel).resolve() if f_rel else None)
        if not f_src or not f_src.exists():
            sys.exit(f"tela {k}: foto não encontrada ({f_rel}); use --foto {k}=original.png")
        f_out = out / f"foto-{k:02d}-916.png"
        size = recorte_916(f_src, f_out, focos.get(k, (0.5, 0.5)))
        ytop = 200 + 110 * max(1, -(-len(tit) // 18))
        pagina = PAGINA.format(
            css=css, foto=f_out.as_uri(), classe=classe,
            hd=f'<div class="hd"><span>{H.escape(hd_a)}</span><i>{H.escape(hd_b)}</i></div>' if hd_a or hd_b else "",
            titulo=H.escape(tit),
            apoio=f'<p class="ap" style="top:{ytop}px">{H.escape(apo)}</p>' if apo else "",
            chamada=(f'<div class="pill" style="top:{ytop + 170}px">{H.escape(cta)}</div>'
                     if cta and (k in chamadas or not chamadas) else ""))
        page = out / f"story-{k:02d}.html"
        page.write_text(pagina, encoding="utf-8")
        png = shot(chrome, page, out / f"story-{k:02d}_1080x1920.png", 1080, 1920)
        registro.append({"tela": k, "cabecalho": [hd_a, hd_b], "titulo": tit, "apoio": apo, "chamada": cta,
                         "foto_original": str(f_src), "foto_916": f_out.name, "foto_916_px": list(size),
                         "png": png.name})
        print(f"tela {k} → {png.name}  ({tit[:40]})")
    (out / "textos.json").write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"textos: {out / 'textos.json'}")


if __name__ == "__main__":
    main()
