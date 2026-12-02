#!/usr/bin/env python3
"""Copia os arquivos finais de um carrossel para a pasta de entrega, com registro.

Uso:
  python entregar.py <pasta-do-carrossel> --id POST-02-meu-tema
                     [--destino "pasta de prontos"] [--brand brand.json] [--substituir]

Copia: tela-*_WxH.png, tela-*_WxH.mp4 (o PNG de uma tela em vídeo vai como
tela-0k_capa-estatica_WxH.png), previa.png (→ previa-carrossel.png) e LEGENDA.txt.
Escreve registro.json: o registro da pasta de produção (se houver), mais id, arquivos,
sha256 de cada um, status "pronto" e a pasta de produção. Nunca marca como publicado nem
agendado. Recusa sobrescrever uma entrega existente sem --substituir.

O destino vem de --destino ou de "entrega" no brand.json (pasta onde ficam as peças
prontas para publicar). A pasta final é <destino>/<id>.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import re
import shutil
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pasta")
    ap.add_argument("--id", required=True)
    ap.add_argument("--destino")
    ap.add_argument("--brand")
    ap.add_argument("--substituir", action="store_true")
    a = ap.parse_args()
    src = pathlib.Path(a.pasta).resolve()
    destino = a.destino
    if not destino and a.brand:
        b = pathlib.Path(a.brand).resolve()
        e = json.loads(b.read_text(encoding="utf-8")).get("entrega")
        if e:
            destino = str((b.parent / e).resolve()) if not pathlib.Path(e).is_absolute() else e
    if not destino:
        sys.exit("informe --destino ou 'entrega' no brand.json")
    dst = pathlib.Path(destino).resolve() / a.id
    if dst.exists() and any(dst.iterdir()) and not a.substituir:
        sys.exit(f"{dst} já existe; use --substituir para atualizar a entrega")
    dst.mkdir(parents=True, exist_ok=True)

    telas = sorted(src.glob("tela-*_*x*.png")) + sorted(src.glob("tela-*_*x*.mp4"))
    if not telas:
        sys.exit(f"nenhuma tela-*_WxH em {src}")
    videos = {re.match(r"tela-(\d+)_", v.name).group(1) for v in telas if v.suffix == ".mp4"}
    copiados = []
    for t in telas:
        k = re.match(r"tela-(\d+)_(.*)", t.name)
        nome = t.name
        if t.suffix == ".png" and k.group(1) in videos:
            nome = f"tela-{k.group(1)}_capa-estatica_{k.group(2)}"
        shutil.copy2(t, dst / nome)
        copiados.append(nome)
    for de, para in (("previa.png", "previa-carrossel.png"), ("LEGENDA.txt", "LEGENDA.txt")):
        if (src / de).exists():
            shutil.copy2(src / de, dst / para)
            copiados.append(para)
        else:
            print(f"AVISO: {de} não encontrado em {src}")

    reg = {}
    if (src / "registro.json").exists():
        reg = json.loads((src / "registro.json").read_text(encoding="utf-8"))
    reg.update({
        "id": a.id,
        "status": "pronto",
        "pasta_producao": str(src),
        "entregue_em": datetime.datetime.now().isoformat(timespec="seconds"),
        "arquivos": copiados,
        "sha256": {n: sha(dst / n) for n in copiados},
        "publicado": False,
        "id_publicacao": None,
        "permalink": None,
    })
    reg.setdefault("autorizacao_publicacao", False)
    (dst / "registro.json").write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"entregue em {dst}:")
    for n in copiados:
        print(f"  {n}")
    print("Status: pronto (não publicado). Publicar exige autorização explícita.")


if __name__ == "__main__":
    main()
