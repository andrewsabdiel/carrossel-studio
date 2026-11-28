#!/usr/bin/env python3
"""Checagem automática de um carrossel montado em HTML (sem IA, sem abrir imagens).

Uso:
  python qa_check.py carrossel.html --slides 5 [--telas PASTA] [--brand brand.json] [--anteriores PASTA]

O que mede:
  - tamanho de cada tela PNG (1080x1350 por padrão);
  - numeração de página no texto (1/5, 01 / 05, "page 01");
  - texto cortado (caixa com overflow), saindo da tela, encostado na borda (< margem) ou perto
    da divisa entre telas (< 80 px, regra de continuidade);
  - corpo mínimo: título >= 60 px, apoio >= 28 px (cabeçalho .hd fica de fora);
  - contraste do texto sobre o que está atrás dele, medido nos pixels das telas renderizadas
    (mediana e pior caso, critério WCAG: 3:1 para texto grande, 4,5:1 para pequeno);
  - foto repetida: compara as fotos usadas com as de carrosséis anteriores (hash perceptual).

Gera qa-relatorio.md na pasta das telas. Sai com código 1 se houver ERRO.
Elementos com o atributo data-qa-ignore (e seus filhos) não são checados.
O que NÃO mede: gosto, hierarquia, se a foto combina com o texto, leitura no celular real.
"""
from __future__ import annotations

import argparse
import html
import json
import pathlib
import re
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from render_strip import find_chrome  # noqa: E402

PROBE = r"""<script>
(function(){
 var W=__W__, H=__H__;
 function run(){
  var strip=document.querySelector('.strip'), out=[], slides=[];
  if(!strip){
   // telas empilhadas: cada tela é um elemento de W x H (o mais externo)
   var c=document.body.querySelectorAll('*');
   for(var k=0;k<c.length;k++){ var rr=c[k].getBoundingClientRect();
    if(Math.abs(rr.width-W)<2&&Math.abs(rr.height-H)<2&&!slides.some(function(s){return s.contains(c[k]);})) slides.push(c[k]); }
  }
  var root=strip||document.body, sr=root.getBoundingClientRect();
  var all=root.querySelectorAll('*');
  for(var i=0;i<all.length;i++){
   var e=all[i];
   if(e.closest('[data-qa-ignore]')) continue;
   var own=false; for(var n=e.firstChild;n;n=n.nextSibling){ if(n.nodeType===3&&n.textContent.trim()){own=true;break;} }
   if(!own) continue;
   var cs=getComputedStyle(e);
   if(cs.visibility==='hidden'||cs.display==='none') continue;
   var r=document.createRange(); r.selectNodeContents(e); var b=r.getBoundingClientRect();
   if(b.width<1||b.height<1) continue;
   var clip=(cs.overflow!=='visible')&&(e.scrollHeight>e.clientHeight+2||e.scrollWidth>e.clientWidth+2);
   var op=1; for(var p=e;p&&p!==document.body;p=p.parentElement){ op*=parseFloat(getComputedStyle(p).opacity); }
   var x=b.left-sr.left, y=b.top-sr.top;
   if(!strip){ // converte para coordenadas de faixa: tela k começa em x = k*W
    var idx=-1; for(var s=0;s<slides.length;s++){ if(slides[s].contains(e)){idx=s;break;} }
    if(idx<0) continue;
    var r2=slides[idx].getBoundingClientRect(); x=idx*W+(b.left-r2.left); y=b.top-r2.top;
   }
   out.push({tag:e.tagName.toLowerCase(), text:(e.innerText||'').trim().replace(/\s+/g,' ').slice(0,90),
     x:x, y:y, w:b.width, h:b.height, fs:parseFloat(cs.fontSize),
     fw:parseInt(cs.fontWeight)||400, color:cs.color, opacity:op, header:!!e.closest('.hd'), clipped:clip});
  }
  var pre=document.createElement('pre'); pre.id='__qa'; pre.textContent=JSON.stringify(out); document.body.appendChild(pre);
 }
 (document.fonts?document.fonts.ready:Promise.resolve()).then(function(){setTimeout(run,300);});
})();
</script>"""

NUMBERING = re.compile(r"(\b\d{1,2}\s*/\s*\d{1,2}\b)|(\bp[áa]g(ina)?\.?\s*\d+)|(\bpage\s*\d+)|(\(\s*0\d\s*\))", re.I)


# ----------------------------------------------------------------- DOM ---
def measure_dom(chrome: str, src: pathlib.Path, w: int, h: int, n: int) -> list[dict]:
    """Funciona com a faixa contínua (.strip) e com telas empilhadas (uma embaixo da outra)."""
    text = src.read_text(encoding="utf-8")
    js = PROBE.replace("__W__", str(w)).replace("__H__", str(h))
    probe = text.replace("</body>", js + "</body>", 1) if "</body>" in text else text + js
    if re.search(r'class=["\'][^"\']*\bstrip\b', text):
        width, height = w * n, h
    else:
        width, height = w, h * n + 200
    tmp = src.with_name(f"_qa_{src.stem}.html")  # ao lado da fonte, para os caminhos relativos
    tmp.write_text(probe, encoding="utf-8")
    try:
        res = subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
             f"--window-size={width},{height}", "--virtual-time-budget=15000", "--dump-dom", tmp.resolve().as_uri()],
            capture_output=True, timeout=300)
    finally:
        tmp.unlink(missing_ok=True)
    m = re.search(r'<pre id="__qa">(.*?)</pre>', res.stdout.decode("utf-8", "replace"), re.S)
    if not m:
        sys.exit("Não consegui medir o HTML (o Chrome não devolveu a medição).")
    return json.loads(html.unescape(m.group(1)))


# ------------------------------------------------------------ contraste ---
def rel_lum(rgb: np.ndarray) -> np.ndarray:
    c = rgb.astype(np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def ratio(a: float, b: float) -> float:
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def parse_color(s: str):
    nums = [float(v) for v in re.findall(r"[\d.]+", s)]
    if len(nums) < 3:
        return None
    alpha = nums[3] if len(nums) > 3 else 1.0
    return np.array(nums[:3]), alpha


def contrast(strip: np.ndarray, el: dict):
    pc = parse_color(el["color"])
    if not pc:
        return None
    rgb, alpha = pc
    if alpha * el.get("opacity", 1) < 0.95:
        return None  # texto translúcido: medição pouco confiável
    h, w = strip.shape[:2]
    x0, y0 = max(0, int(el["x"])), max(0, int(el["y"]))
    x1, y1 = min(w, int(el["x"] + el["w"])), min(h, int(el["y"] + el["h"]))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return None
    reg = strip[y0:y1, x0:x1].reshape(-1, 3).astype(np.int32)
    far = np.abs(reg - rgb.astype(np.int32)).max(axis=1) > 60  # tira os pixels do próprio texto
    bg = reg[far] if far.mean() > 0.2 else reg
    lb = rel_lum(bg)
    lt = float(rel_lum(rgb[None, :])[0])
    p10, p50, p90 = np.percentile(lb, [10, 50, 90])
    med = ratio(lt, p50)
    worst = ratio(lt, p90) if lt > p50 else ratio(lt, p10)
    return med, worst


# -------------------------------------------------------- foto repetida ---
def dhash(path: pathlib.Path) -> int:
    im = Image.open(path).convert("L").resize((9, 8))
    a = np.asarray(im, dtype=np.int16)
    bits = (a[:, 1:] > a[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def photos_in(src: pathlib.Path) -> list[pathlib.Path]:
    text = src.read_text(encoding="utf-8")
    refs = re.findall(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", text) + re.findall(r"<img[^>]+src=['\"]([^'\"]+)", text)
    out = []
    for r in refs:
        if r.startswith(("http:", "https:", "data:", "#")):
            continue
        p = (src.parent / r).resolve()
        if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"} and p.exists() and p not in out:
            out.append(p)
    return out


def find_path(rel: str, start: pathlib.Path) -> pathlib.Path | None:
    for base in [start, *start.parents]:
        if (base / rel).exists():
            return base / rel
    return None


def previous_photos(root: pathlib.Path, current: pathlib.Path) -> list[pathlib.Path]:
    out = []
    for p in root.rglob("*"):
        if p.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"} or not p.is_file():
            continue
        if current in p.parents or "fotos" not in [q.name.lower() for q in p.parents][:3]:
            continue
        out.append(p)
    return out


# ------------------------------------------------------------------ main ---
def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--slides", type=int, required=True)
    ap.add_argument("--telas", help="pasta com tela-01_WxH.png... (padrão: a pasta do HTML)")
    ap.add_argument("--brand", help="brand.json (usa 'posts_anteriores' para achar foto repetida)")
    ap.add_argument("--anteriores", help="pasta de carrosséis anteriores (sobrepõe o brand)")
    ap.add_argument("--w", type=int, default=1080)
    ap.add_argument("--h", type=int, default=1350)
    ap.add_argument("--margem", type=int, default=60, help="distância mínima do texto à borda da tela")
    ap.add_argument("--divisa", type=int, default=80, help="distância mínima do texto à divisa entre telas")
    a = ap.parse_args()

    src = pathlib.Path(a.html).resolve()
    telas_dir = pathlib.Path(a.telas).resolve() if a.telas else src.parent
    W, H, N = a.w, a.h, a.slides
    erros, alertas, oks = [], [], []

    # 1. telas
    tiles = []
    for i in range(1, N + 1):
        f = telas_dir / f"tela-{i:02d}_{W}x{H}.png"
        if not f.exists():
            erros.append(f"tela {i}: arquivo {f.name} não encontrado (rode o render antes)")
            continue
        im = Image.open(f).convert("RGB")
        if im.size != (W, H):
            erros.append(f"tela {i}: tamanho {im.size}, esperado {(W, H)}")
        tiles.append(im)
    strip = None
    if len(tiles) == N:
        strip_im = Image.new("RGB", (W * N, H))
        for i, t in enumerate(tiles):
            strip_im.paste(t, (i * W, 0))
        strip = np.asarray(strip_im)
        oks.append(f"{N} telas com {W}x{H}")

    # 2. texto
    els = measure_dom(find_chrome(), src, W, H, N)
    oks.append(f"{len(els)} blocos de texto medidos")
    for el in els:
        tela = int((el["x"] + el["w"] / 2) // W) + 1
        nome = f'tela {tela} "{el["text"][:40]}"'
        if NUMBERING.search(el["text"]):
            erros.append(f"{nome}: parece numeração de página")
        if el["clipped"]:
            erros.append(f"{nome}: texto cortado dentro da caixa (overflow)")
        x0, x1 = el["x"], el["x"] + el["w"]
        left, right = (tela - 1) * W, tela * W
        if x0 < left - 1 or x1 > right + 1:
            erros.append(f"{nome}: texto atravessa a divisa entre telas")
        else:
            seam_gap = min([x0 - left if tela > 1 else 1e9, right - x1 if tela < N else 1e9])
            edge_gap = min([x0 - left if tela == 1 else 1e9, right - x1 if tela == N else 1e9,
                            el["y"], H - (el["y"] + el["h"])])
            if seam_gap < a.divisa:
                alertas.append(f"{nome}: a {seam_gap:.0f} px da divisa (mínimo {a.divisa})")
            if edge_gap < 0:
                erros.append(f"{nome}: texto sai da tela")
            elif edge_gap < a.margem and not el["header"]:
                alertas.append(f"{nome}: a {edge_gap:.0f} px da borda (mínimo {a.margem})")
        if not el["header"]:
            titulo = el["tag"] == "h1"  # h2 é subtítulo de card: vale o mínimo de apoio
            minimo = 60 if titulo else 28
            if el["fs"] < minimo:
                alertas.append(f"{nome}: corpo {el['fs']:.0f} px (mínimo {minimo} para {'título' if titulo else 'apoio'})")
        if strip is not None and not el["header"]:
            c = contrast(strip, el)
            if c:
                med, worst = c
                grande = el["fs"] >= 24 or (el["fs"] >= 18.66 and el["fw"] >= 700)
                lim = 3.0 if grande else 4.5
                if med < lim:
                    erros.append(f"{nome}: contraste {med:.1f}:1 (mínimo {lim:.1f}:1)")
                elif worst < lim:
                    alertas.append(f"{nome}: contraste mediano {med:.1f}:1, mas cai a {worst:.1f}:1 em parte do fundo")

    # 3. foto repetida
    anteriores = None
    if a.anteriores:
        anteriores = pathlib.Path(a.anteriores).resolve()
    elif a.brand:
        b = json.loads(pathlib.Path(a.brand).read_text(encoding="utf-8"))
        if b.get("posts_anteriores"):
            anteriores = find_path(b["posts_anteriores"], pathlib.Path(a.brand).resolve().parent)
    fotos = photos_in(src)
    if anteriores and fotos:
        post_dir = src.parent
        prev = [(p, dhash(p)) for p in previous_photos(anteriores, post_dir)]
        repetidas = 0
        for f in fotos:
            h = dhash(f)
            for p, hp in prev:
                if bin(h ^ hp).count("1") <= 5:
                    alertas.append(f"foto {f.name} parece igual a {p.relative_to(anteriores)}")
                    repetidas += 1
                    break
        if not repetidas:
            oks.append(f"{len(fotos)} fotos comparadas com {len(prev)} de posts anteriores: nenhuma repetida")
    elif fotos:
        alertas.append("foto repetida não checada: informe --brand (com posts_anteriores) ou --anteriores")

    # relatório
    linhas = ["# QA automático do carrossel", "", f"Arquivo: `{src.name}` · {N} telas", ""]
    linhas += ["## Erros", *[f"- {e}" for e in erros or ["nenhum"]], ""]
    linhas += ["## Alertas", *[f"- {e}" for e in alertas or ["nenhum"]], ""]
    linhas += ["## Conferido", *[f"- {e}" for e in oks], ""]
    linhas += ["## Não verificado por este script",
               "- Gosto, hierarquia e se a foto combina com o texto (olhar a prévia).",
               "- Leitura no celular real e compressão do Instagram.",
               "- Contraste de texto translúcido e do cabeçalho (.hd)."]
    (telas_dir / "qa-relatorio.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"QA: {len(erros)} erro(s), {len(alertas)} alerta(s). Relatório: {telas_dir / 'qa-relatorio.md'}")
    for e in erros:
        print("  ERRO:", e)
    for e in alertas:
        print("  ALERTA:", e)
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
