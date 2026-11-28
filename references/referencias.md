# Banco de referências visuais (Pinterest → análise → síntese)

O carrossel nasce da síntese das referências que o usuário junta no Pinterest. O caminho tem três etapas e cada uma deixa um arquivo em texto, para que quem cria o post leia **texto** e não abra imagens.

```
Pinterest (pastas autorizadas)
  └─ 1. captar  → pasta de entrada + ANALISE-AUTO.md (medidas) + PENDENTES.txt
       └─ 2. analisar → ANALISE-REFERENCIAS.md (uma ficha por imagem)
            └─ 3. sintetizar → SINTESE-REFERENCIAS.md (o que muda para a marca)
                 └─ criar carrossel (lê só a síntese)
```

Tudo que é da marca fica no **config** (fora do repositório; modelo em `config.example.json`) e no **contexto de análise** da marca. O `brand.json` aponta para os dois em `referencias.config` e `referencias.contexto`.

## 1. Captar (comando "Atualize o banco de imagens")

Só nas pastas de `boards_permitidos`. Nunca em buscas, recomendações ou outras pastas.

1. Gerar o extrator travado nas pastas autorizadas:
   `python scripts/pinterest_sync.py --config <config> --gerar-extrator`
2. No navegador **já logado pelo usuário** (o agente nunca digita senha), abrir cada pasta autorizada e rodar o extrator na página. Ele devolve só os pins novos. Se não estiver logado, pedir login e parar.
3. Se todas as pastas disserem `novos=0`, dizer que não há nada novo e ir para o passo 5.
4. Juntar as saídas num `.txt` ao lado do config e importar:
   `python scripts/pinterest_sync.py --config <config> --importar <lista.txt>`
   Baixa só de `i.pinimg.com`, no máximo `max_por_execucao` por vez, sem repetir, e mede cada imagem.
5. `python scripts/pinterest_sync.py --config <config> --status`: imagens no banco, pendentes de análise, data da última síntese.

O pedido do usuário para atualizar o banco autoriza só o download dos pins novos das pastas autorizadas.

## 2 e 3. Analisar e sintetizar

Quem analisa é definido pelo projeto (por exemplo, um agente separado indicado no `AGENTS.md` ou em `referencias.analista` do `brand.json`). Se o agente atual não for o analista, ele só capta e mede, e informa quantas imagens ficaram em `PENDENTES.txt`. Analisar aqui mesmo só se o usuário pedir, avisando que custa mais.

O analista lê o contexto de análise da marca, olha só as imagens de `PENDENTES.txt` e escreve nos formatos abaixo. Depois roda `--pendentes` para confirmar que a lista zerou.

**Ficha** (`ANALISE-REFERENCIAS.md`, uma por imagem; o título é o nome do arquivo, exatamente):

```
## pasta__ID.jpg
- Pasta: ...
- O que é: (uma frase concreta)
- Orgânico ou anúncio: orgânico | anúncio | misto — (por quê)
- Aproveitar: ...
- Evitar: ... ou "-"
- Arquétipo: (de references/arquetipos.md, ou "nenhum")
- Mecânica: (continuidade, vidro, micro-UI, profundidade, vídeo… ou "-")
- Relevância: alta | média | baixa
```

**Síntese** (`SINTESE-REFERENCIAS.md`, uma seção por lote, acrescentada ao fim):

```
## Lote AAAA-MM-DD — N imagens (modelo usado)
**O que este lote traz de novo:** ...
**Fazer (orgânico):** ... (citando arquivos)
**Evitar:** ...
**Ideias para os próximos posts:** ... (ligadas a arquétipos e mecânicas)
**Conflitos com o que já foi aprovado:** ... ou "nenhum"
```

## Ao criar um carrossel

1. `--status`. Se houver pendentes, ou captação mais nova que a última síntese, avisar o usuário e perguntar se atualiza/analisa antes. Não bloquear: ele pode seguir com a síntese atual.
2. Ler a síntese, do lote mais recente para trás. Abrir fichas só das imagens citadas; imagens só se o usuário pedir.
3. Nas 4 propostas de layout, dizer qual referência inspira cada uma.
4. Referência orienta. Não copiar peças de terceiros nem usar as imagens no post. A síntese não muda a identidade da marca.
