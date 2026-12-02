---
name: carrossel-studio
description: Do Pinterest ao post pronto. Mantém um banco de referências visuais (capta os pins novos das pastas autorizadas do Pinterest, mede, organiza a análise e a síntese em texto) e cria carrosséis de Instagram (4:5, 1080×1350) a partir dessa síntese, com linguagem fixa e layout variado, continuidade entre telas, cards em vídeo com loop perfeito, Story derivado do post, entrega com registro e checagem automática de qualidade. Use quando pedirem "atualize o banco de imagens", "referências do Pinterest", carrossel, post em várias telas, "efeito de continuidade", "card com vídeo no carrossel", "vídeo em loop", "propor layouts", "Story do post", "trocar uma frase em todas as peças" ou "mover para prontos". Gera as telas em HTML e renderiza em PNG/MP4 com Chrome headless e ffmpeg, sem Canva.
---

# Carrossel Studio

A skill tem **dois modos**, ligados pelo banco de referências:

| Modo | Quando | O que faz |
| --- | --- | --- |
| **A. Banco de referências** | "Atualize o banco de imagens", "pegue as referências novas do Pinterest" | Capta os pins novos das pastas autorizadas, mede, lista o que falta analisar e, se este agente for o analista, escreve fichas e síntese. Ver `references/referencias.md`. |
| **B. Criar carrossel** | "faça um carrossel/post sobre…" | Confere o banco, lê a síntese, propõe 4 layouts, monta, renderiza, roda o QA e mostra a prévia. |

Os dois modos usam o `brand.json` da marca: `referencias.config` (config do banco) e `referencias.sintese`.

## Modo A — Banco de referências

Siga `references/referencias.md`. Resumo:

1. `python scripts/pinterest_sync.py --config <config> --gerar-extrator` e rode o resultado na página de cada pasta autorizada, no navegador já logado pelo usuário. Ele só aceita as pastas de `boards_permitidos` e devolve só pins novos.
2. Junte as saídas num `.txt` e rode `--importar <lista.txt>`: baixa os novos, mede e atualiza `PENDENTES.txt`.
3. Análise: se o projeto define outro agente como analista, pare aqui e informe quantas imagens estão pendentes. Se este agente for o analista (ou o usuário pedir), escreva as fichas e a seção do lote na síntese nos formatos de `references/referencias.md`, seguindo o contexto de análise da marca, e rode `--pendentes` para confirmar que zerou.
4. Responda em uma ou duas linhas: quantas novas, quantas pendentes, onde está o resultado.

## Modo B — Criar carrossel

Monta carrosséis como **uma faixa contínua** (strip) de N telas lado a lado. Tudo que cruza a divisa entre duas telas sai cortado no lugar certo, e o deslizar do Instagram reconstrói a imagem. Telas em vídeo são exportadas à parte, como MP4.

**Princípio:** a *linguagem* (tipografia, cores, material, tratamento de foto, cabeçalho) é fixa por marca. O *layout* (onde cada coisa fica) varia entre posts. Mecânicas extras (continuidade, vídeo, vidro) obedecem a um orçamento, para o carrossel não ficar carregado.

## Antes de começar

1. **Marca:** procure um `brand.json` ou `brand.<marca>.json` no projeto (formato em `brand.example.json`; pode ficar fora da pasta da skill, por exemplo na pasta acima). Se não houver, peça ao usuário: cores, fontes, cabeçalho, @ e um post anterior de referência. Não invente identidade.
2. **Regras do projeto:** leia os guias do projeto (AGENTS.md, CLAUDE.md, diretrizes de marca). Eles prevalecem sobre esta skill.
3. **Post anterior:** abra as telas do último carrossel publicado ou aprovado. A linguagem deve continuar a mesma; a sequência de layouts deve ser diferente.
4. **Banco em dia?** Se a marca tiver `referencias.config`, rode `python scripts/pinterest_sync.py --config <config> --status`. Se houver pendentes de análise, ou captação mais nova que a última síntese, avise o usuário e pergunte se quer atualizar antes (Modo A). Não bloqueie: ele pode seguir com a síntese atual.
5. **Referências visuais:** se a marca tiver `referencias.sintese`, leia esse texto (o lote mais recente primeiro). **Não abra as imagens de referência**: abra só as fichas das que a síntese citar, e imagens apenas se o usuário pedir. No plano de layouts, diga qual referência inspira cada proposta. Referência orienta; não copie peças nem use as imagens no post.

## Fluxo

1. **Briefing curto:** tema, objetivo (alcance, salvamentos, envios ou conversa), uma ideia por tela, chamada final. Textos são do usuário ou aprovados por ele; não invente números, clientes nem resultados. Em campanhas por etapas (roteiro → número de telas → vídeo/imagem e mecânica → geração), pare para aprovação em cada etapa que o usuário pedir.
2. **Plano de imagens:** uma foto por tela, na paleta da peça. Para a continuidade, planeje **uma foto panorâmica** (2 telas = 8:5; 3 telas = 12:5) ou uma foto 4:5 que vai ocupar a divisa. Fotos sem texto embutido. Guarde os **originais em alta** (ex.: `fotos/originais/`) e recorte com `scripts/fotos.py recortar` em resolução nativa, com origem e licença no registro (`fotos.json`). Se ele avisar ampliação, gere ou peça uma versão maior antes de montar.
3. **Quatro layouts:** proponha 4 sequências de diagramação diferentes (ver `references/arquetipos.md`), todas com a mesma linguagem, mesmas fotos e textos. Escreva a lógica de cada uma em `<meta name="logica">` e rode `scripts/propostas.py` para renderizar e montar a prancha comparativa. Não siga sem a escolha do usuário. Se ele misturar telas ("a L1 com a capa da L3"), monte com `scripts/montar_final.py` e confira os avisos dele.
4. **Mecânicas:** distribua continuidade, vídeo e vidro segundo `references/mecanicas.md`. Uma mecânica de destaque por tela.
5. **Montagem:** copie `templates/strip-base.html`, aplique os tokens da marca e posicione os elementos em coordenadas da faixa (tela *i* começa em `x = (i-1) × 1080`).
6. **Render:** `scripts/render_strip.py` gera a faixa, as telas PNG, a prévia e, com `--video k --camadas-escala 2`, as camadas das telas de vídeo em alta.
7. **Vídeo:** siga `references/video.md`. Animação de verdade vai para a skill de vídeo do projeto, se houver; `scripts/video_slide.py --loop` é o caminho simples. O vídeo do carrossel repete: **o fim tem de emendar no começo**. Confira com `scripts/loop_check.py`.
8. **QA:** rode `scripts/qa_check.py` primeiro (texto cortado, divisa, margens, corpo mínimo, contraste, numeração, foto repetida) e corrija os ERROS sem mudar a direção de arte. Só depois olhe a prévia, uma vez. Siga `references/qa.md`; mostre a prévia ao usuário e diga o que foi medido e o que não foi verificado.
9. **Derivados:** para o Story que acompanha o post, `scripts/derivar_story.py` gera telas 9:16 estáticas com a mesma linguagem (e `textos.json` para um Story em vídeo). Para trocar uma frase em todas as peças, `scripts/trocar_texto.py` (simula antes; depois renderize o que mudou).
10. **Entrega:** telas finais, legenda em rascunho e registro. Com a aprovação do usuário, `scripts/entregar.py` copia os finais para a pasta de entrega (`entrega` no brand.json) com `registro.json` e sha256. **Nunca publique** sem autorização explícita.

## Comandos

```
python scripts/fotos.py recortar fotos/originais/capa.png --quadro 4:5 --out fotos/capa.png --origem "…" --registro fotos/fotos.json
python scripts/fotos.py recortar fotos/originais/pano.png --quadro 8:5 --foco 0.5,0.55 --out fotos/pano.png --registro fotos/fotos.json
python scripts/propostas.py layouts/L1.html layouts/L2.html layouts/L3.html layouts/L4.html --slides 5
python scripts/montar_final.py --base layouts/L1.html --tela 1=layouts/L3.html --out carrossel.html
python scripts/render_strip.py carrossel.html --slides 5 --out . [--video 4 --camadas-escala 2]
python scripts/video_slide.py --bg fundo-04.png --overlay overlay-04.png --out tela-04_1080x1350.mp4 --dur 6 --zoom 1.04 --loop
python scripts/loop_check.py tela-04_1080x1350.mp4 [--quadros pasta_png]
python scripts/qa_check.py carrossel.html --slides 5 --brand ../brand.json
python scripts/derivar_story.py carrossel.html --telas 1,5 --out story --foto 1=fotos/originais/capa.png --chamada 5
python scripts/trocar_texto.py --de "frase antiga" --para "frase nova" <pastas da campanha> [--aplicar]
python scripts/entregar.py . --id POST-02-tema --brand ../brand.json
```

`qa_check.py` aceita a faixa contínua (`.strip`) e telas empilhadas. Gera `qa-relatorio.md` na pasta das telas e sai com código 1 se houver erro. Use `data-qa-ignore` num elemento que deva ficar de fora (por exemplo, texto decorativo proposital).

Para telas de vídeo, marque com `data-media` a foto e o degradê que fica sobre ela. Com `--video`, o render gera `fundo-0k.png` (só mídia, a camada que se move) e `overlay-0k.png` (texto e vidro, transparente). Passe sempre o `fundo`, nunca a tela pronta, senão o texto sai duplicado.

Requisitos: Python 3 com Pillow e numpy, Google Chrome (ou Chromium/Edge; ou a variável `CHROME`), ffmpeg no PATH (só para vídeo). Fontes web precisam de internet no render; sem ela, instale as fontes localmente.

## Regras que não mudam

- Tamanho exato de cada tela (1080×1350). Sem numeração de página (`1/5`).
- Capa limpa: foto ou tipografia forte, sem vidro e sem chamada.
- Chamada de ação só na última tela.
- Texto legível em escala de feed: título ≥ 60 px, apoio ≥ 28 px, contraste localizado (degradê) quando o texto fica sobre foto.
- Ao corrigir um defeito, preserve fotos, paleta e material. Correção não autoriza nova direção de arte.
- Tela em vídeo: fim igual ao começo, texto fixo desde o quadro 0, PNG da tela igual ao quadro 0.
- Foto nunca ampliada além do original: recorte do original em alta.
