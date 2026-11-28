#!/usr/bin/env python3
"""Banco de referências do Pinterest: capta só os pins novos, mede e lista o que falta analisar.

Fluxo (ver references/referencias.md):
  1. --gerar-extrator      imprime o JavaScript que lê UMA pasta do Pinterest (já travado nas
                           pastas autorizadas do config). Rodar na página da pasta, com o navegador
                           logado pelo usuário. Ele devolve, em texto, só os pins novos.
  2. --importar LISTA.txt  baixa de i.pinimg.com só os pins ainda não baixados das pastas
                           autorizadas, mede (paleta, temperatura, luminosidade, nitidez) e
                           atualiza PENDENTES.txt (imagens ainda sem ficha de análise).
  3. Análise: um agente escreve as fichas e a síntese nos formatos de references/referencias.md.
  --status                 resumo do banco: imagens, pendentes, data da última síntese.
  --pendentes              só regera PENDENTES.txt.

Tudo que é da marca (pastas autorizadas, caminhos, contexto de análise) fica no config JSON,
fora do repositório. Formato em config.example.json.

A descrição automática por API (describe="gemini") é opcional e usa a chave da variável de
ambiente GEMINI_API_KEY. Nunca escrever chave em arquivo.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import io
import json
import os
import re
import shutil
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
UA = "Mozilla/5.0 (compatible; carrossel-studio-refs/1.0)"
EXTS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_HOSTS = {"i.pinimg.com"}  # o importador só baixa daqui
ALLOWED_SCHEMES = {"https"}

DEFAULT_PROMPT = (
    "Você analisa referências visuais para uma marca. Critério: posts orgânicos, que parecem post de "
    "perfil real e não anúncio. Responda SOMENTE um JSON com as chaves: "
    '"o_que_e" (uma frase), "aproveitar" (uma frase), "evitar" (uma frase ou "-"), '
    '"tipo" (um de: feed, stories, paleta, web, foto, outro).'
)


# ---------------------------------------------------------------- medidas ---
def measure(img: Image.Image) -> dict:
    """Medidas locais, sem IA."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    small = rgb.copy()
    small.thumbnail((200, 200))
    pal = small.quantize(colors=16, method=Image.Quantize.MEDIANCUT)
    counts = sorted(pal.getcolors() or [], reverse=True)
    palette = pal.getpalette() or []
    chosen: list[tuple[int, int, int]] = []
    for _, idx in counts:  # mais frequentes primeiro; pula cores quase iguais às já escolhidas
        c = tuple(palette[idx * 3 : idx * 3 + 3])
        if all(sum((a - b) ** 2 for a, b in zip(c, o)) > 40 ** 2 for o in chosen):
            chosen.append(c)
        if len(chosen) == 5:
            break
    hexes = [f"#{r:02X}{g:02X}{b:02X}" for r, g, b in chosen]
    arr = np.asarray(small, dtype=np.float32)
    lum = float((0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]).mean())
    warmth = float(arr[..., 0].mean() - arr[..., 2].mean())
    gray = np.asarray(rgb.convert("L").filter(ImageFilter.FIND_EDGES), dtype=np.float32)
    return {
        "tamanho": f"{w}x{h}",
        "paleta": hexes,
        "luminosidade": round(lum),
        "temperatura": "quente" if warmth > 12 else "fria" if warmth < -12 else "neutra",
        "nitidez": round(float(gray.var())),
    }


def describe_gemini(img_bytes: bytes, model: str, key: str, prompt: str) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "contents": [{"parts": [
            {"text": prompt},
            {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(img_bytes).decode()}},
        ]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.loads(r.read())
    return json.loads(out["candidates"][0]["content"]["parts"][0]["text"])


# ------------------------------------------------------------ registro ---
def load_json(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def ensure_report(report: Path) -> None:
    if not report.exists():
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(
            "# Medidas automáticas das referências\n\n"
            "Gerado por `carrossel-studio/scripts/pinterest_sync.py`. Medidas locais, sem IA.\n\n",
            encoding="utf-8",
        )


def record(report: Path, title: str, origin: str, rel_file: str, data: bytes, use_gemini: bool, cfg: dict, key: str) -> None:
    m = measure(Image.open(io.BytesIO(data)))
    desc: dict = {}
    if use_gemini:
        try:
            desc = describe_gemini(data, cfg.get("gemini_model", "gemini-flash-latest"), key,
                                   cfg.get("prompt_gemini", DEFAULT_PROMPT))
        except Exception as e:
            desc = {"o_que_e": f"(falha na descrição: {e})"}
    with report.open("a", encoding="utf-8") as f:
        f.write(
            f"## {title}\n- Origem: {origin}\n- Arquivo: `{rel_file}`\n"
            f"- Medidas: {m['tamanho']}, {m['temperatura']}, luminosidade {m['luminosidade']}, "
            f"nitidez {m['nitidez']}, paleta {' '.join(m['paleta'])}\n"
        )
        if desc:
            f.write(f"- O que é: {desc.get('o_que_e', '-')}\n- Aproveitar: {desc.get('aproveitar', '-')}\n"
                    f"- Evitar: {desc.get('evitar', '-')}\n- Tipo: {desc.get('tipo', '-')}\n")
        f.write("\n")


# ------------------------------------------------------------------ inbox ---
def run_inbox(cfg: dict, manifest: dict, manifest_path: Path, dry: bool, use_gemini: bool, key: str) -> int:
    """Processa as imagens novas da pasta de entrada (baixadas pelo --importar ou salvas à mão)."""
    inbox = Path(cfg["inbox_dir"])
    out_root = Path(cfg["out_dir"])
    inbox.mkdir(parents=True, exist_ok=True)
    day = dt.date.today().isoformat()
    new = []
    for p in sorted(inbox.iterdir()):
        if p.suffix.lower() not in EXTS or not p.is_file():
            continue
        digest = hashlib.sha1(p.read_bytes()).hexdigest()
        if digest not in manifest and digest not in {d for _, d in new}:  # mesma imagem salva 2x
            new.append((p, digest))
    print(f"[entrada] {len(new)} imagem(ns) nova(s)")
    if dry or not new:
        for p, _ in new:
            print("  nova:", p.name)
        return 0
    report = out_root / "ANALISE-AUTO.md"
    ensure_report(report)
    dest = out_root / day
    dest.mkdir(parents=True, exist_ok=True)
    for p, digest in new:
        data = p.read_bytes()
        target = dest / p.name
        if target.exists():
            target = dest / f"{p.stem}-{digest[:6]}{p.suffix}"
        shutil.copy2(p, target)
        record(report, f"{p.name} ({day})", f"pasta de entrada: {p.name}", str(target.relative_to(out_root)),
               data, use_gemini, cfg, key)
        manifest[digest] = {"file": str(target), "added": day}
        manifest_path.write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"  medidas gravadas para {len(new)} imagem(ns)")
    return 0


# --------------------------------------------------------------- importar ---
def http_get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def normalizar(raw) -> list[dict]:
    """Aceita lista de pins, ou objetos {board, pins:[...]}."""
    out: list[dict] = []
    for it in (raw if isinstance(raw, list) else [raw]):
        if "pins" in it:
            out += [{**p, "board": it.get("board", "pasta")} for p in it["pins"]]
        else:
            out.append(it)
    return out


def ler_lista(pins_file: Path):
    """JSON, ou o texto compacto devolvido pelo extrator:
    'pasta total=N encontrados=M novos=K' abre uma pasta; 'ID caminho/da/imagem.jpg' é um pin
    (caminho relativo a https://i.pinimg.com/736x/)."""
    text = pins_file.read_text(encoding="utf-8").strip()
    if text.startswith(("[", "{")):
        return json.loads(text)
    out, board = [], None
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        head = re.match(r"^([\w\-]+)\s+total=", line)
        if head:
            board = head.group(1)
            continue
        pid, path = line.split()[:2]
        out.append({"id": pid, "board": board, "img_url": "https://i.pinimg.com/736x/" + path.lstrip("/")})
    return out


def importar(cfg: dict, config_path: Path, pins_file: Path, dry: bool) -> int:
    """Baixa para a pasta de entrada só os pins que ainda não foram baixados."""
    allowed = set(cfg.get("boards_permitidos") or [])
    if not allowed:
        print('O config precisa de "boards_permitidos" (pastas autorizadas); nada foi baixado.')
        return 2
    pins = normalizar(ler_lista(pins_file))
    outside = [p for p in pins if p.get("board") not in allowed]
    if outside:
        print(f"  ignorando {len(outside)} pin(s) de pastas não autorizadas: "
              f"{sorted({str(p.get('board')) for p in outside})}")
    pins = [p for p in pins if p.get("board") in allowed]
    state_path = config_path.with_name("pins_baixados.json")
    state = load_json(state_path, {})
    limit = int(cfg.get("max_por_execucao", 60))
    new = [p for p in pins if str(p.get("id")) not in state]
    print(f"[importar] {len(pins)} pins na lista, {len(new)} novo(s)")
    if len(new) > limit:
        print(f"  limitando a {limit} por execução (max_por_execucao); rode de novo para o resto")
        new = new[:limit]
    if dry or not new:
        for p in new:
            print("  novo:", p.get("board"), p.get("id"), p.get("img_url"))
        return 0
    inbox = Path(cfg["inbox_dir"])
    inbox.mkdir(parents=True, exist_ok=True)
    day = dt.date.today().isoformat()
    ok = 0
    for p in new:
        u = urllib.parse.urlparse(str(p.get("img_url", "")))
        if u.scheme not in ALLOWED_SCHEMES or u.hostname not in ALLOWED_HOSTS:
            print("  ignorado (endereço não permitido):", p.get("img_url"))
            continue
        pid = re.sub(r"\D", "", str(p["id"]))
        board = re.sub(r"[^\w\-]+", "-", str(p.get("board", "pasta")))
        target = inbox / f"{board}__{pid}.jpg"
        try:
            data = http_get(p["img_url"])
            Image.open(io.BytesIO(data)).verify()  # só grava se for imagem de verdade
        except Exception as e:
            print(f"  falhou {pid}: {e}")
            continue
        target.write_bytes(data)
        state[str(p["id"])] = {"board": p.get("board"), "file": target.name, "added": day}
        state_path.write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")
        ok += 1
    print(f"  {ok} baixada(s)")
    return 0


# ------------------------------------------------------- pendentes/status ---
def atualizar_pendentes(cfg: dict) -> int:
    """Escreve PENDENTES.txt: imagens do banco que ainda não têm ficha em ANALISE-REFERENCIAS.md."""
    out_root = Path(cfg["out_dir"])
    fichas = out_root / "ANALISE-REFERENCIAS.md"
    feitas = set()
    if fichas.exists():
        feitas = {m.strip() for m in re.findall(r"^##\s+(\S+\.\w+)\s*$", fichas.read_text(encoding="utf-8"), re.M)}
    imgs = sorted(p for p in out_root.glob("*/*") if p.suffix.lower() in EXTS and p.is_file())
    pend = [p for p in imgs if p.name not in feitas]
    contexto = cfg.get("contexto_analise", "o contexto de análise da marca")
    lines = [f"# {len(pend)} imagem(ns) sem ficha em ANALISE-REFERENCIAS.md (de {len(imgs)} no banco).",
             f"# Analisar na ordem, seguindo {contexto}. Caminhos relativos a esta pasta."]
    lines += [str(p.relative_to(out_root)) for p in pend]
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "PENDENTES.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[pendentes] {len(pend)} sem ficha de {len(imgs)} no banco")
    return 0


def status(cfg: dict) -> int:
    out_root = Path(cfg["out_dir"])
    atualizar_pendentes(cfg)
    sint = out_root / "SINTESE-REFERENCIAS.md"
    if sint.exists():
        lotes = re.findall(r"^## Lote (\d{4}-\d{2}-\d{2})", sint.read_text(encoding="utf-8"), re.M)
        ultimo = max(lotes) if lotes else "sem data"
        print(f"[síntese] {len(lotes)} lote(s); último em {ultimo}")
    else:
        print("[síntese] ainda não existe")
    datas = sorted(p.name for p in out_root.glob("*") if p.is_dir() and re.match(r"\d{4}-\d{2}-\d{2}$", p.name))
    print(f"[captação] última em {datas[-1] if datas else 'nunca'}")
    return 0


def gerar_extrator(cfg: dict) -> int:
    js = (HERE / "extrair-pins.js").read_text(encoding="utf-8")
    permitidas = json.dumps(cfg.get("boards_permitidos") or [], ensure_ascii=False)
    chave = json.dumps(cfg.get("chave_vistos", "carrossel_studio_pins_vistos"))
    sys.stdout.write(js.replace("__PERMITIDAS__", permitidas).replace("__CHAVE__", chave))
    return 0


# ------------------------------------------------------------------ main ---
def run(config_path: Path, cfg: dict, dry: bool, pins_file: Path | None = None) -> int:
    manifest_path = config_path.with_name("manifesto.json")
    manifest = load_json(manifest_path, {})
    key = os.environ.get("GEMINI_API_KEY", "")
    use_gemini = cfg.get("describe") == "gemini" and bool(key)
    if cfg.get("describe") == "gemini" and not key:
        print("Aviso: describe=gemini mas GEMINI_API_KEY não está definida; só medidas locais.")
    if pins_file:
        rc = importar(cfg, config_path, pins_file, dry)
        if dry or rc != 0:
            return rc
    rc = run_inbox(cfg, manifest, manifest_path, dry, use_gemini, key)
    if not dry:
        atualizar_pendentes(cfg)
    return rc


def selftest(sample: str) -> int:
    print(json.dumps(measure(Image.open(sample)), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", help="config JSON da marca (fora do repositório)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--importar", metavar="LISTA", help="lista devolvida pelo extrator (.txt) ou JSON")
    ap.add_argument("--pendentes", action="store_true", help="só regera PENDENTES.txt")
    ap.add_argument("--status", action="store_true", help="resumo do banco")
    ap.add_argument("--gerar-extrator", action="store_true", help="imprime o JS do extrator travado nas pastas autorizadas")
    ap.add_argument("--selftest", metavar="IMAGEM")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest(a.selftest))
    if not a.config:
        sys.exit("Informe --config (o config JSON da marca; modelo em config.example.json).")
    cfg_path = Path(a.config).resolve()
    cfg = load_json(cfg_path, None)
    if not cfg:
        sys.exit(f"Config não encontrado: {cfg_path}")
    if a.gerar_extrator:
        sys.exit(gerar_extrator(cfg))
    if a.status:
        sys.exit(status(cfg))
    if a.pendentes:
        sys.exit(atualizar_pendentes(cfg))
    sys.exit(run(cfg_path, cfg, a.dry_run, Path(a.importar) if a.importar else None))
