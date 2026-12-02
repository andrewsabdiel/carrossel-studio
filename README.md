# carrossel-studio

![carrossel-studio — do Pinterest ao carrossel pronto](docs/banner.jpg)

Skill para agentes de IA (Claude Code e outros que leem `SKILL.md`) que vai **do Pinterest ao carrossel de Instagram pronto** (4:5, 1080×1350):

- **banco de referências:** capta só os pins novos das pastas do Pinterest que você autorizar, mede paleta e luz e organiza a análise em texto. Quem cria o post lê a síntese, sem abrir dezenas de imagens;
- **linguagem fixa, layout variado:** propõe 4 sequências de diagramação antes de produzir, dizendo qual referência inspira cada uma;
- **continuidade entre telas:** o carrossel é montado como uma faixa contínua, então uma foto ou um elemento pode atravessar a divisa de uma tela para a outra;
- **telas em vídeo:** foto com movimento lento e loop perfeito (o fim emenda no começo), exportadas em MP4;
- **QA automático:** antes da prévia, um script confere numeração, texto cortado, divisas, margens, corpo mínimo, contraste e foto repetida.

Tudo roda localmente: HTML renderizado com Chrome headless, Python e ffmpeg. Sem Canva.

## Como funciona

![Fluxo: Pinterest, banco de imagens, análise, carrossel e QA automático](docs/fluxo.jpg)

A skill tem dois modos:

| Modo | Pedido | O que acontece |
| --- | --- | --- |
| **A. Banco de referências** | "Atualize o banco de imagens" | Gera um extrator travado nas pastas autorizadas, lê as pastas no navegador logado por você, baixa só os pins novos, mede e lista o que falta analisar. Um agente escreve as fichas e a síntese em formatos fixos. |
| **B. Criar carrossel** | "Faça um carrossel sobre…" | Confere se o banco está em dia, lê a síntese, propõe 4 layouts, monta, renderiza, roda o QA e mostra a prévia. |

## Exemplo

![Carrossel de exemplo em 5 telas, de uma marca fictícia](docs/exemplo-carrossel.jpg)

Carrossel ilustrativo de uma marca fictícia: capa limpa, foto panorâmica atravessando a divisa entre as telas 2 e 3, cartão de vidro fosco com micro-interface na tela 4 e a chamada só na última tela. As imagens deste README foram geradas no Canva só para ilustrar. Os carrosséis da skill são montados em HTML.

## Instalação

Copie a pasta para `.claude/skills/carrossel-studio` do projeto (ou para `~/.claude/skills` para usar em todos).

Requisitos: Python 3 com Pillow e numpy, Google Chrome/Chromium/Edge (ou a variável `CHROME`), ffmpeg no PATH para as telas em vídeo.

## Configuração da marca

Guarde fora do repositório:

- `brand.json` (modelo em `brand.example.json`): cores, fontes, regras e, em `referencias`, onde ficam a síntese e o config do banco;
- config do banco (modelo em `config.example.json`): pastas autorizadas do Pinterest, pastas de entrada e saída, limite por execução.

## Uso rápido

```bash
# Modo A: banco de referências
python scripts/pinterest_sync.py --config config.json --gerar-extrator     # rode o JS na página da pasta
python scripts/pinterest_sync.py --config config.json --importar lista.txt
python scripts/pinterest_sync.py --config config.json --status

# Modo B: carrossel
python scripts/fotos.py recortar originais/capa.png --quadro 4:5 --out meu-post/fotos/capa.png --registro meu-post/fotos/fotos.json
python scripts/propostas.py meu-post/layouts/L*.html --slides 5                 # prancha das 4 propostas
python scripts/montar_final.py --base meu-post/layouts/L1.html --tela 1=meu-post/layouts/L3.html --out meu-post/carrossel.html
python scripts/render_strip.py meu-post/carrossel.html --slides 5 --out meu-post --video 4 --camadas-escala 2
python scripts/video_slide.py --bg meu-post/fundo-04.png --overlay meu-post/overlay-04.png   --out meu-post/tela-04_1080x1350.mp4 --dur 6 --zoom 1.04 --loop
python scripts/loop_check.py meu-post/tela-04_1080x1350.mp4
python scripts/qa_check.py meu-post/carrossel.html --slides 5 --brand brand.json
python scripts/derivar_story.py meu-post/carrossel.html --telas 1,5 --out meu-post/story --chamada 5
python scripts/entregar.py meu-post --id POST-03-tema --brand brand.json
```

Saída do render: `tela-01_1080x1350.png` a `tela-05…`, `previa.png`, `faixa.png` e, para as telas de vídeo, `fundo-0k.png`, `overlay-0k.png` e o MP4. O QA gera `qa-relatorio.md`.

## Estrutura

```
SKILL.md                    fluxo dos dois modos e regras
references/referencias.md   banco de referências: captar, analisar, sintetizar e formatos
references/arquetipos.md    biblioteca de layouts e como montar as 4 propostas
references/mecanicas.md     continuidade, vídeo, vidro, profundidade e orçamento
references/video.md         telas em vídeo e loop perfeito (fim = começo)
references/qa.md            checklist antes de entregar
templates/strip-base.html   base com exemplo de divisa atravessada e tela de vídeo
scripts/pinterest_sync.py   banco: extrator, importação, medidas, pendentes e status
scripts/extrair-pins.js     leitura de uma pasta do Pinterest (gerado travado pelo script)
scripts/render_strip.py     render da faixa, telas, prévia e camadas de vídeo
scripts/video_slide.py      tela em vídeo com ffmpeg (--loop para emendar fim e começo)
scripts/loop_check.py       mede a emenda do vídeo em loop
scripts/fotos.py            recorte do original em resolução nativa + registro de origem
scripts/propostas.py        renderiza as propostas e monta a prancha comparativa
scripts/montar_final.py     carrossel final misturando telas de propostas diferentes
scripts/qa_check.py         checagem automática do carrossel
scripts/derivar_story.py    Story 9:16 a partir das telas do post
scripts/trocar_texto.py     troca uma frase em todas as peças (simula antes)
scripts/entregar.py         copia os finais para a pasta de entrega com registro
```

A captação depende da estrutura atual da página do Pinterest e pode quebrar se ela mudar. Respeite os termos do Pinterest e os direitos das imagens: as referências orientam a direção e não entram nos posts. Confira as especificações atuais do Instagram para vídeo em carrossel antes de publicar.
