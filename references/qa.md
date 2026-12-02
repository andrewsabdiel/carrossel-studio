# QA antes de entregar

Marque o que foi **medido** e o que **não foi verificado**. Não chame de aprovado o que o usuário ainda não viu.

## Medido pelos scripts

- [ ] `qa_check.py` sem ERRO: numeração, texto cortado, texto atravessando ou a menos de 80 px da divisa, texto fora da tela, contraste abaixo de 3:1 (texto grande) ou 4,5:1 (pequeno).
- [ ] ALERTAS do `qa_check.py` revistos: margem < 60 px, título < 60 px, apoio < 28 px, contraste que cai em parte da foto, foto parecida com a de um post anterior. Alerta pode ser aceito, com motivo.
- [ ] Cada tela tem exatamente 1080 × 1350 (o script avisa se não tiver).
- [ ] Divisas de continuidade: o script mostra a diferença média entre a última coluna de uma tela e a primeira da próxima. Valor baixo = junção contínua. Valor alto numa divisa planejada = algo deslocou.
- [ ] Vídeos: duração, resolução e codec conferidos com `ffprobe`.
- [ ] Vídeos em loop: `loop_check.py` OK (emenda do tamanho de quadros vizinhos); PNG da tela igual ao quadro 0.
- [ ] Fotos: `fotos.py conferir fotos/fotos.json` sem ampliação e com origem registrada.
- [ ] Montagem mista (`montar_final.py`): avisos lidos; a tela trocada não dependia de elemento fora da seção.

## Conferido no olho, na prévia

- [ ] Fotos carregaram (sem tela lisa onde deveria haver foto).
- [ ] Nenhum texto encostado ou cortado na divisa.
- [ ] Nada importante cortado ao meio na divisa (rosto, objeto principal).
- [ ] Texto legível sobre a foto, em escala de feed (prévia a 50%).
- [ ] Capa limpa; chamada só na última tela; sem numeração.
- [ ] Orçamento de mecânicas respeitado (`mecanicas.md`).
- [ ] Linguagem igual à do post anterior; layout diferente dele.

## Não verificado por padrão

- Leitura em celular real e no app do Instagram.
- Contraste WCAG completo (inspeção visual não é validação).
- Comportamento do vídeo após o upload (compressão do Instagram).
