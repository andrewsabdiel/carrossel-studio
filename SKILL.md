---
name: carrossel-studio
description: Cria carrosséis de Instagram (4:5, 1080×1350) com linguagem visual fixa e layout variado, continuidade entre telas (uma imagem ou elemento que atravessa a divisa de uma tela para a outra) e cards em vídeo, sem sobrecarregar. Use quando pedirem carrossel, post em várias telas, "efeito de continuidade", "imagem que passa para a próxima tela", "card com vídeo no carrossel", ou "propor layouts" para um post. Gera as telas em HTML e renderiza em PNG/MP4 com Chrome headless e ffmpeg, sem Canva.
---

# Carrossel Studio

Monta carrosséis como **uma faixa contínua** (strip) de N telas lado a lado. Tudo que cruza a divisa entre duas telas sai cortado no lugar certo, e o deslizar do Instagram reconstrói a imagem. Telas em vídeo são exportadas à parte, como MP4.

**Princípio:** a *linguagem* (tipografia, cores, material, tratamento de foto, cabeçalho) é fixa por marca. O *layout* (onde cada coisa fica) varia entre posts. Mecânicas extras (continuidade, vídeo, vidro) obedecem a um orçamento, para o carrossel não ficar carregado.

## Antes de começar

1. **Marca:** procure um `brand.json` ou `brand.<marca>.json` no projeto (formato em `brand.example.json`; pode ficar fora da pasta da skill, por exemplo na pasta acima). Se não houver, peça ao usuário: cores, fontes, cabeçalho, @ e um post anterior de referência. Não invente identidade.
2. **Regras do projeto:** leia os guias do projeto (AGENTS.md, CLAUDE.md, diretrizes de marca). Eles prevalecem sobre esta skill.
3. **Post anterior:** abra as telas do último carrossel publicado ou aprovado. A linguagem deve continuar a mesma; a sequência de layouts deve ser diferente.
4. **Referências visuais:** se a marca tiver `referencias.sintese`, leia esse texto (o lote mais recente primeiro). **Não abra as imagens de referência**: abra só as fichas das que a síntese citar, e imagens apenas se o usuário pedir. No plano de layouts, diga qual referência inspira cada proposta. Referência orienta; não copie peças nem use as imagens no post.

## Fluxo

1. **Briefing curto:** tema, objetivo (alcance, salvamentos, envios ou conversa), uma ideia por tela, chamada final. Textos são do usuário ou aprovados por ele; não invente números, clientes nem resultados.
2. **Plano de imagens:** uma foto por tela, na paleta da peça e no recorte certo. Para a continuidade, planeje **uma foto panorâmica** (2 telas = proporção 8:5; 3 telas = 12:5) ou uma foto 4:5 que vai ocupar a divisa. Fotos sem texto embutido.
3. **Quatro layouts:** proponha 4 sequências de diagramação diferentes (ver `references/arquetipos.md`), todas com a mesma linguagem. Renderize as 4 em prévia de baixa resolução, com as mesmas fotos e textos, e apresente lado a lado. Não siga sem a escolha do usuário.
4. **Mecânicas:** distribua continuidade, vídeo e vidro segundo `references/mecanicas.md`. Uma mecânica de destaque por tela.
5. **Montagem:** copie `templates/strip-base.html`, aplique os tokens da marca e posicione os elementos em coordenadas da faixa (tela *i* começa em `x = (i-1) × 1080`).
6. **Render:** `scripts/render_strip.py` gera a faixa, as telas PNG, a prévia e os overlays transparentes das telas de vídeo.
7. **Vídeo:** `scripts/video_slide.py` gera o MP4 de cada tela de vídeo (foto com movimento lento + camada de texto).
8. **QA:** rode `scripts/qa_check.py` primeiro (texto cortado, divisa, margens, corpo mínimo, contraste, numeração, foto repetida) e corrija os ERROS sem mudar a direção de arte. Só depois olhe a prévia, uma vez. Siga `references/qa.md`; mostre a prévia ao usuário e diga o que foi medido e o que não foi verificado.
9. **Entrega:** telas finais, legenda em rascunho e um registro do post. **Nunca publique** sem autorização explícita.

## Comandos

```
python scripts/render_strip.py carrossel.html --slides 5 --out . [--video 3,5]
python scripts/video_slide.py --bg fundo-03.png --overlay overlay-03.png --out tela-03_1080x1350.mp4 --dur 6
python scripts/qa_check.py carrossel.html --slides 5 --brand ../brand.json
```

`qa_check.py` aceita a faixa contínua (`.strip`) e telas empilhadas. Gera `qa-relatorio.md` na pasta das telas e sai com código 1 se houver erro. Use `data-qa-ignore` num elemento que deva ficar de fora (por exemplo, texto decorativo proposital).

Para telas de vídeo, marque com `data-media` a foto e o degradê que fica sobre ela. Com `--video`, o render gera `fundo-0k.png` (só mídia, a camada que se move) e `overlay-0k.png` (texto e vidro, transparente). Passe sempre o `fundo`, nunca a tela pronta, senão o texto sai duplicado.

Requisitos: Python 3 com Pillow, Google Chrome (ou Chromium/Edge; ou a variável `CHROME`), ffmpeg no PATH (só para vídeo). Fontes web precisam de internet no render; sem ela, instale as fontes localmente.

## Regras que não mudam

- Tamanho exato de cada tela (1080×1350). Sem numeração de página (`1/5`).
- Capa limpa: foto ou tipografia forte, sem vidro e sem chamada.
- Chamada de ação só na última tela.
- Texto legível em escala de feed: título ≥ 60 px, apoio ≥ 28 px, contraste localizado (degradê) quando o texto fica sobre foto.
- Ao corrigir um defeito, preserve fotos, paleta e material. Correção não autoriza nova direção de arte.
