# carrossel-studio

Skill para Claude Code que cria carrosséis de Instagram (4:5, 1080×1350) com:

- **linguagem visual fixa e layout variado:** propõe 4 sequências de diagramação antes de produzir;
- **continuidade entre telas:** o carrossel é montado como uma faixa contínua, então uma foto ou um elemento pode atravessar a divisa de uma tela para a outra;
- **telas em vídeo:** foto com movimento lento e texto entrando com fade, exportadas em MP4;
- **orçamento de mecânicas:** limite de continuidade, vídeo e vidro por carrossel, para não sobrecarregar.

Tudo é gerado localmente em HTML e renderizado com Chrome headless e ffmpeg.

## Instalação

Copie a pasta para `.claude/skills/carrossel-studio` do projeto (ou de `~/.claude/skills` para usar em todos).

Requisitos: Python 3 com Pillow, Google Chrome/Chromium/Edge (ou a variável `CHROME`), ffmpeg no PATH para as telas em vídeo.

## Uso rápido

```bash
cp templates/strip-base.html meu-post/carrossel.html   # edite textos, fotos e tokens
python scripts/render_strip.py meu-post/carrossel.html --slides 5 --out meu-post --video 4
python scripts/video_slide.py --bg meu-post/fundo-04.png --overlay meu-post/overlay-04.png \
  --out meu-post/tela-04_1080x1350.mp4 --dur 6
```

Saída: `tela-01_1080x1350.png` a `tela-05…`, `previa.png`, `faixa.png` e, para as telas de vídeo, `fundo-0k.png`, `overlay-0k.png` e o MP4.

Crie um `brand.json` (veja `brand.example.json`) com as cores, fontes e regras da sua marca. A skill lê esse arquivo e as diretrizes do projeto antes de criar.

## Estrutura

```
SKILL.md                 fluxo e regras
references/arquetipos.md biblioteca de layouts e como montar as 4 propostas
references/mecanicas.md  continuidade, vídeo, vidro e orçamento
references/qa.md         checklist antes de entregar
templates/strip-base.html base com exemplo de divisa atravessada e tela de vídeo
scripts/render_strip.py  render da faixa, telas, prévia e camadas de vídeo
scripts/video_slide.py   gera a tela em vídeo com ffmpeg
```

Confira as especificações atuais do Instagram para vídeo em carrossel antes de publicar.
