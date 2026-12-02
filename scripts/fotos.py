#!/usr/bin/env python3
"""Recorta a foto original para cada quadro do carrossel sem perder resolução.

Uso:
  python fotos.py recortar original.png --quadro 4:5 --out fotos/capa.png [--foco 0.5,0.6]
                  [--zoom 1.0] [--redimensionar] [--origem "texto"] [--registro fotos/fotos.json]
  python fotos.py conferir fotos/fotos.json

Quadros com nome:
  4:5   uma tela de carrossel          alvo 1080 x 1350
  8:5   panorama de 2 telas            alvo 2160 x 1350
  12:5  panorama de 3 telas            alvo 3240 x 1350
  9:16  Story / Reel                   alvo 1080 x 1920
  1:1   quadrado                       alvo 1080 x 1080
Também aceita W:H qualquer (alvo = 1080 de largura por tela).

O recorte é o maior retângulo da proporção pedida que cabe na foto (dividido por --zoom
para fechar o enquadramento), centrado em --foco (frações da largura e da altura; padrão
o centro). Por padrão salva em resolução NATIVA: o HTML usa background-size:cover e o
navegador reduz; quem amplia a foto (vídeo) ganha detalhe. Com --redimensionar, salva no
tamanho-alvo exato.

Avisa quando o recorte nativo é menor que o alvo (a foto seria ampliada) e registra
origem, recorte e resolução em um JSON para conferência e créditos.
"""
import argparse
import datetime
import json
import pathlib
import sys

from PIL import Image

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

QUADROS = {"4:5": (1080, 1350), "8:5": (2160, 1350), "12:5": (3240, 1350),
           "9:16": (1080, 1920), "1:1": (1080, 1080)}


def alvo(q):
    if q in QUADROS:
        return QUADROS[q]
    w, h = (float(x) for x in q.split(":"))
    return 1080, round(1080 * h / w)


def recortar(a):
    im = Image.open(a.original)
    W, H = im.size
    tw, th = alvo(a.quadro)
    ratio = tw / th
    cw, ch = (W, W / ratio) if W / H < ratio else (H * ratio, H)
    cw, ch = cw / a.zoom, ch / a.zoom
    fx, fy = (float(x) for x in a.foco.split(","))
    x0 = min(max(0.0, fx * W - cw / 2), W - cw)
    y0 = min(max(0.0, fy * H - ch / 2), H - ch)
    box = tuple(round(v) for v in (x0, y0, x0 + cw, y0 + ch))
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    c = im.convert("RGB").crop(box)
    if a.redimensionar:
        c = c.resize((tw, th), Image.LANCZOS)
    c.save(out)
    amp = tw / (box[2] - box[0])
    msg = f"{out.name}: recorte {box[2] - box[0]}x{box[3] - box[1]} de {W}x{H}, alvo {tw}x{th}"
    if amp > 1.001:
        msg += f" — AVISO: a foto seria ampliada {amp:.2f}x; gere/obtenha uma versão maior"
    print(msg)
    if a.registro:
        reg = pathlib.Path(a.registro)
        dados = json.loads(reg.read_text(encoding="utf-8")) if reg.exists() else {"fotos": []}
        dados["fotos"] = [f for f in dados["fotos"] if f.get("arquivo") != out.name]
        dados["fotos"].append({
            "arquivo": out.name, "original": str(pathlib.Path(a.original)), "origem": a.origem,
            "quadro": a.quadro, "alvo": [tw, th], "recorte": list(box), "resolucao_original": [W, H],
            "salvo": list(c.size), "ampliacao": round(amp, 3), "data": datetime.date.today().isoformat()})
        reg.parent.mkdir(parents=True, exist_ok=True)
        reg.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def conferir(a):
    reg = pathlib.Path(a.registro)
    dados = json.loads(reg.read_text(encoding="utf-8"))
    ruins = 0
    for f in dados["fotos"]:
        p = reg.parent / f["arquivo"]
        estado = "ok" if p.exists() else "FALTA"
        if f["ampliacao"] > 1.001:
            estado += f", ampliada {f['ampliacao']:.2f}x"
            ruins += 1
        if not f.get("origem"):
            estado += ", sem origem registrada"
        print(f"{f['arquivo']}: {f['quadro']} {f['salvo'][0]}x{f['salvo'][1]} — {estado}")
        ruins += not p.exists()
    sys.exit(1 if ruins else 0)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("recortar")
    r.add_argument("original")
    r.add_argument("--quadro", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--foco", default="0.5,0.5", help="centro do recorte em frações, ex.: 0.5,0.62")
    r.add_argument("--zoom", type=float, default=1.0, help=">1 fecha o enquadramento")
    r.add_argument("--redimensionar", action="store_true", help="salva no tamanho-alvo exato")
    r.add_argument("--origem", default="", help="de onde veio a foto (gerador, ID, autor, licença)")
    r.add_argument("--registro", help="JSON de registro das fotos (ex.: fotos/fotos.json)")
    c = sub.add_parser("conferir")
    c.add_argument("registro")
    a = ap.parse_args()
    recortar(a) if a.cmd == "recortar" else conferir(a)


if __name__ == "__main__":
    main()
