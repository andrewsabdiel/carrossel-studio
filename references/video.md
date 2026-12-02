# Telas em vídeo e loop perfeito

O Instagram repete o vídeo de uma tela de carrossel enquanto a pessoa está nela. Se o último quadro não emendar no primeiro, aparece um "pulo" a cada volta. Este guia diz como fazer a tela em vídeo para a emenda sumir.

## Quem faz o vídeo

1. **Skill de vídeo do projeto, se houver** (uma que anima HTML/CSS quadro a quadro e renderiza em MP4). É o caminho para animação de verdade: traços que se desenham, cartões de vidro que surgem, interface que muda de estado. A carrossel-studio entrega as camadas e a especificação; a skill de vídeo anima.
2. **`video_slide.py --loop`**, quando a tela só precisa de vida discreta: a câmera respira sobre a foto e o texto fica fixo. Rápido, sem dependências além do ffmpeg.

Se o projeto definir uma regra (por exemplo, "vídeos sempre pela skill de vídeo"), ela vale mais que esta ordem.

## Camadas

`render_strip.py --video k --camadas-escala 2` gera, para a tela *k*:

- `fundo-0k.png`: só as mídias (`data-media`): a foto e o degradê sobre ela. É a camada que se move.
- `overlay-0k.png`: texto, cabeçalho e vidro, com fundo transparente. Fica fixa.

Use `--camadas-escala 2` sempre que o vídeo ampliar a foto (zoom, respiração): a camada sai em 2160 × 2700 e o vídeo final continua em 1080 × 1350, nítido. Melhor ainda, quando houver, é a skill de vídeo usar a **foto original** em alta (ver `fotos.py`) e escrever o texto em HTML com o mesmo CSS do carrossel.

O PNG da tela (`tela-0k_1080x1350.png`) é a capa estática e a reserva caso o vídeo não seja usado. Ele precisa ser idêntico ao quadro 0 do vídeo.

## Regras do loop

1. **Tudo é função periódica do tempo.** O estado em `t = duração` é igual ao de `t = 0`. Na prática, cada movimento vai e volta: `escala = 1 + a·(0,5 − 0,5·cos(2π·t/D))`, nunca um zoom que só avança.
2. **O arquivo termina um quadro antes do período.** Com 6 s a 30 fps, são os quadros 0 a 179; o quadro 180 seria o 0 de novo.
3. **Texto fixo desde o quadro 0.** Texto que entra com fade "pisca" a cada volta. Se algo precisa surgir, que surja e suma dentro do vídeo (ex.: esboço → vidro → esboço), voltando ao estado do quadro 0.
4. **Comece e termine em repouso**, com movimento lento nas pontas: a emenda fica entre dois quadros quase iguais.
5. **Sem som relevante.** O carrossel toca mudo; uma faixa silenciosa basta.

## Encode sem salto na emenda

Mesmo com a animação perfeita, a compressão H.264 pode criar um salto: o primeiro quadro é um quadro-chave, o último não, e o controle de taxa desloca a cor ao longo do arquivo (medido: emenda de 0,66/255 com `crf 15` padrão, contra 0,03 entre vizinhos). Para evitar:

- Renderize os quadros em PNG (intermediário sem perda).
- Codifique com qualidade alta e sem mbtree: `-c:v libx264 -crf 8 -x264-params mbtree=0 -pix_fmt yuv420p`. A emenda cai para o nível dos vizinhos; o arquivo fica maior (~30 MB para 6 s em 1080 × 1350), o que o Instagram aceita e recomprime.
- `video_slide.py --loop` já usa esses parâmetros.

## Conferir

```
python scripts/loop_check.py tela-04_1080x1350.mp4 [--quadros pasta_dos_png]
```

Compara a emenda com a diferença entre quadros vizinhos nas pontas. Com `--quadros`, mede também os PNGs: se os PNGs emendam e o MP4 não, o problema é o encode, não a animação. Sai com código 1 se reprovar.

Registre no relatório o que foi medido (emenda e limite) e o que não foi: o comportamento depois que o Instagram recomprime o arquivo.
