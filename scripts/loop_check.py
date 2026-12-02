#!/usr/bin/env python3
"""Mede se um vídeo em loop emenda o fim no começo sem salto.

Uso:
  python loop_check.py tela-04_1080x1350.mp4 [--quadros pasta_png] [--fator 2.0]

O Instagram repete o vídeo de uma tela de carrossel. A emenda (último quadro → primeiro) só
fica invisível se a diferença entre eles for do tamanho da diferença entre dois quadros
vizinhos nas pontas do vídeo. O script decodifica o vídeo em baixa resolução (o grão e o
ruído de compressão somem), mede:
  - vizinhos nas pontas: média |quadro i+1 − quadro i| nos 3 primeiros e 3 últimos pares
  - emenda: |último − primeiro|
e aprova se emenda <= fator × maior vizinho das pontas + 0,05 (em níveis de 0–255).

Com --quadros (PNGs na ordem, sem compressão) mede também a animação em si. Se os PNGs
emendam e o MP4 não, o salto vem do encode: codifique com qualidade alta e sem mbtree
(ex.: -crf 8 -x264-params mbtree=0) a partir dos PNGs. Sai com código 1 se reprovar.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

W = 270
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def frames_video(path):
    ff = shutil.which("ffmpeg")
    if not ff:
        sys.exit("ffmpeg não encontrado no PATH.")
    pr = subprocess.run([shutil.which("ffprobe") or "ffprobe", "-v", "error", "-select_streams", "v:0",
                         "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                        capture_output=True, text=True).stdout.strip().split(",")
    w, h = int(pr[0]), int(pr[1])
    hh = round(h * W / w / 2) * 2
    raw = subprocess.run([ff, "-v", "error", "-i", path, "-vf", f"scale={W}:{hh}:flags=area",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, hh, W, 3).astype(np.int16)


def frames_png(folder):
    fs = sorted(glob.glob(os.path.join(folder, "*.png")))
    if not fs:
        sys.exit(f"nenhum PNG em {folder}")
    out = []
    for f in fs:
        im = Image.open(f).convert("RGB")
        out.append(np.asarray(im.resize((W, round(im.height * W / im.width)), Image.BOX)).astype(np.int16))
    return np.stack(out)


def medir(fr, fator):
    d = lambda i, j: float(np.abs(fr[i] - fr[j]).mean())
    n = len(fr)
    if n < 8:
        sys.exit("vídeo curto demais para medir")
    pontas = [d(i, i + 1) for i in range(3)] + [d(i, i + 1) for i in range(n - 4, n - 1)]
    ref = max(pontas)
    emenda = d(n - 1, 0)
    limite = fator * ref + 0.05
    return n, ref, emenda, limite, emenda <= limite


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--quadros", help="pasta com os PNGs do render, na ordem")
    ap.add_argument("--fator", type=float, default=2.0)
    a = ap.parse_args()
    ok_all = True
    fontes = [("MP4", frames_video(a.video))]
    if a.quadros:
        fontes.insert(0, ("PNG", frames_png(a.quadros)))
    for nome, fr in fontes:
        n, ref, emenda, limite, ok = medir(fr, a.fator)
        ok_all &= ok
        print(f"{nome}: {n} quadros · vizinhos nas pontas até {ref:.3f} · emenda {emenda:.3f} "
              f"(limite {limite:.3f}) → {'OK' if ok else 'SALTO NA EMENDA'}")
    if not ok_all:
        print("Dicas: anime só com funções periódicas (estado em t = duração igual a t = 0), texto fixo "
              "desde o quadro 0, câmera que vai e volta; e encode sem mbtree a partir de PNGs.")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
