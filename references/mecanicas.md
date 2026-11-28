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

- Tela de vídeo = foto ou cena em tela cheia + camada de texto. O texto entra com um fade curto; a foto tem movimento lento (zoom de 4–8%).
- Duração de 5 a 8 s. Movimento discreto: o vídeo dá vida, não compete com a leitura.
- Gere o overlay transparente da tela com `render_strip.py --video k` e o MP4 com `video_slide.py`.
- O PNG da mesma tela serve de prévia estática e de reserva caso o vídeo não seja usado.
- Para demonstrar um produto, use gravação real de tela, com aviso quando os dados forem fictícios. Não simule interface.
- Confira as especificações atuais do Instagram para vídeo em carrossel (duração máxima, codec, proporção) antes de publicar. O script gera H.264, yuv420p, 30 fps, com faixa de áudio silenciosa.

## Vidro

- Pílulas e cápsulas pequenas sobre foto, com `backdrop-filter: blur()` real (o Chrome renderiza o desfoque da foto de baixo).
- Nunca um painel gigante de vidro atrás de todo o texto.
- A chamada da última tela pode ser uma cápsula mais opaca para garantir contraste.
