#!/usr/bin/env python3
"""Gera a tela em vídeo de um carrossel: foto com zoom lento + camada de texto com fade.

Uso:
  python video_slide.py --bg foto.png --overlay overlay-03.png --out tela-03_1080x1350.mp4
                        [--dur 6] [--zoom 1.06] [--fps 30] [--w 1080] [--h 1350]
                        [--fade-start 0.4] [--fade 0.7] [--zoom-out] [--loop]

A foto é recortada para cobrir a tela (cover). Sai H.264 yuv420p com faixa de áudio
silenciosa. Confira as especificações atuais do Instagram antes de publicar.

--loop: versão que emenda o fim no começo (o carrossel repete o vídeo). A câmera respira
(1 → zoom → 1, cosseno), o texto fica fixo desde o quadro 0 (sem fade) e o encode usa
qualidade alta sem mbtree, para a compressão não criar salto na emenda. Confira com
loop_check.py. Este é o caminho simples; animações mais ricas ficam com a skill de vídeo
do projeto (ver references/video.md).
"""
import argparse
import shutil
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bg", required=True)
    ap.add_argument("--overlay", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dur", type=float, default=6.0)
    ap.add_argument("--zoom", type=float, default=1.06)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--w", type=int, default=1080)
    ap.add_argument("--h", type=int, default=1350)
    ap.add_argument("--fade-start", type=float, default=0.4)
    ap.add_argument("--fade", type=float, default=0.7)
    ap.add_argument("--zoom-out", action="store_true", help="começa ampliado e afasta")
    ap.add_argument("--loop", action="store_true", help="fim igual ao começo (respiração, texto fixo)")
    a = ap.parse_args()

    ff = shutil.which("ffmpeg")
    if not ff:
        sys.exit("ffmpeg não encontrado no PATH.")

    n = int(round(a.dur * a.fps))
    dz = a.zoom - 1
    z = f"{a.zoom}-{dz}*on/{n}" if a.zoom_out else f"1+{dz}*on/{n}"
    if a.loop:   # período = n quadros: o quadro n seria igual ao 0, então o arquivo termina em n-1
        z = f"1+{dz}*(0.5-0.5*cos(2*PI*on/{n}))"
    # Amplia 3x antes do zoompan para o movimento não tremer.
    bg = (
        f"[0:v]scale={a.w}:{a.h}:force_original_aspect_ratio=increase,crop={a.w}:{a.h},"
        f"scale={a.w * 3}:{a.h * 3},"
        f"zoompan=z='{z}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={a.w}x{a.h}:fps={a.fps},"
        f"setsar=1[bg]"
    )
    # a camada pode vir em 2x (render_strip --camadas-escala 2): reduz com lanczos para a tela
    ovs = f"[1:v]scale={a.w}:{a.h}:flags=lanczos,format=rgba"
    ov = f"{ovs}[ov]" if a.loop else f"{ovs},fade=t=in:st={a.fade_start}:d={a.fade}:alpha=1[ov]"
    comp = "[bg][ov]overlay=0:0:format=auto,format=yuv420p[v]"

    cmd = [
        ff, "-y",
        "-loop", "1", "-framerate", str(a.fps), "-t", str(a.dur), "-i", a.bg,
        "-loop", "1", "-framerate", str(a.fps), "-t", str(a.dur), "-i", a.overlay,
        "-f", "lavfi", "-t", str(a.dur), "-i", "anullsrc=r=48000:cl=stereo",
        "-filter_complex", f"{bg};{ov};{comp}",
        "-map", "[v]", "-map", "2:a",
        "-c:v", "libx264", "-preset", "slow", "-crf", "8" if a.loop else "18",
        *(["-x264-params", "mbtree=0"] if a.loop else []), "-pix_fmt", "yuv420p",
        "-r", str(a.fps), "-c:a", "aac", "-b:a", "128k", "-shortest",
        "-movflags", "+faststart", a.out,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(r.stderr[-2000:])
    print(f"ok: {a.out} ({a.dur}s, {a.w}x{a.h}, {a.fps} fps)")


if __name__ == "__main__":
    main()
