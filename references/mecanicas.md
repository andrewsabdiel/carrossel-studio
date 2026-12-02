# Mecânicas e orçamento

Várias mecânicas num carrossel só funcionam se a linguagem segurar o conjunto. Use este orçamento como teto, não como meta.

| Mecânica | Teto por carrossel de 5 telas |
| --- | --- |
| Continuidade (divisa atravessada) | 1 ou 2 divisas |
| Telas em vídeo | 1 ou 2 |
| Vidro (cápsula, pílula, chamada) | 2 telas, incluindo a chamada |
| Mecânica de destaque por tela | 1 |

Uma tela nunca acumula duas mecânicas de destaque (ex.: vídeo **e** divisa atravessada).

## Continuidade

O carrossel é montado como uma faixa de `N × 1080` px. A tela *i* ocupa `x ∈ [(i-1)·1080, i·1080)`. Qualquer elemento que cruze `x = k·1080` aparece metade numa tela, metade na outra.

Formas boas, da mais simples à mais ousada:

1. **Foto panorâmica em duas telas:** uma imagem de 2160 × 1350 (ou uma faixa horizontal) que começa numa tela e termina na outra. O texto fica longe da divisa.
2. **Foto que espia:** a foto da tela seguinte invade 80–160 px da tela atual, convidando a deslizar.
3. **Elemento atravessando:** um quadro de foto, uma linha ou uma forma de cor cruzando a divisa. Use no máximo um por divisa.

Regras:

- **Nada de texto na divisa.** Mantenha títulos e apoios a pelo menos 80 px de `x = k·1080`.
- **Ponto de interesse fora da divisa:** rosto, objeto principal ou produto não podem ser cortados ao meio.
- **A divisa não toca tela de vídeo.** O vídeo se move e a junção deixaria de bater.
- **Cada tela também se sustenta sozinha.** O Instagram pode mostrar uma tela isolada (prévia, compartilhamento).
- Planeje a foto panorâmica na proporção certa antes de gerar ou escolher a imagem.

## Telas em vídeo

- Tela de vídeo = foto ou cena em tela cheia + camada de texto. Duração de 5 a 8 s. Movimento discreto: o vídeo dá vida, não compete com a leitura.
- **O Instagram repete o vídeo: o fim tem de emendar no começo.** Texto fixo desde o quadro 0, movimento que vai e volta, encode sem salto. Detalhes e números em `references/video.md`; confira com `loop_check.py`.
- Camadas com `render_strip.py --video k --camadas-escala 2`; MP4 pela skill de vídeo do projeto ou por `video_slide.py --loop`.
- O PNG da mesma tela é a capa estática e a reserva caso o vídeo não seja usado; deve ser igual ao quadro 0.
- Para demonstrar um produto, use gravação real de tela, com aviso quando os dados forem fictícios. Não simule interface.
- Confira as especificações atuais do Instagram para vídeo em carrossel (duração máxima, codec, proporção) antes de publicar.

## Profundidade (tirar os elementos do mesmo plano)

Quando tudo fica reto e no mesmo plano, o carrossel parece template. Sobreponha camadas, de trás para frente:

1. **Fundo com luz:** cor de base + 2 a 3 manchas de luz ambiente desfocadas (`filter: blur(70px)`, gradiente radial) atrás dos cartões.
2. **Palavra-fantasma:** uma palavra do tema em corpo gigante (220–260 px), cor da paleta a ~7% de opacidade, parcialmente coberta pelo cartão. Só palavras que já estão no conteúdo. Nunca numeração.
3. **Cartões de foto sobrepostos:** cada cartão cobre uma ponta do anterior (60–100 px), com rotação de ±0,8–1°, alturas e posições levemente diferentes e `z-index` crescente. Cada cartão pode atravessar uma divisa, o que junta profundidade e continuidade.
4. **Sombra empilhada:** três sombras por cartão (contato `0 2px 3px`, média `0 14px 26px -6px`, longa `0 46px 80px -18px`) e um filete interno claro no topo. Uma sombra só parece colada.
5. **Escurecer as bordas da foto:** `inset 0 0 90px` escuro sobre cada foto, para ela "afundar" dentro do cartão.
6. **Vidro na frente:** o cartão de vidro (agenda, chamada) fica no plano mais próximo, com rotação leve e sombra longa; pode cobrir parte da foto de trás.
7. **Grão por cima de tudo:** ruído fino (SVG `feTurbulence`) a ~10% com `mix-blend-mode: multiply`, para unir as camadas.

Limites: continua valendo o orçamento (vidro em até 2 telas, texto longe da divisa). Profundidade não é efeito em cada elemento: o texto fica reto e nítido no plano mais legível.

## Vidro

- Pílulas e cápsulas pequenas sobre foto, com `backdrop-filter: blur()` real (o Chrome renderiza o desfoque da foto de baixo).
- Nunca um painel gigante de vidro atrás de todo o texto.
- A chamada da última tela pode ser uma cápsula mais opaca para garantir contraste.
