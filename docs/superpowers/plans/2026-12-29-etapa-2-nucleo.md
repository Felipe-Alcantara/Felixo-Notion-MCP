# Etapa 2 — Contexto explícito e registro único: plano de implementação

**Objetivo:** cada operação do Notion declarada uma vez, com a credencial vindo de quem chama,
e o MCP, a CLI e o REST saindo dessa declaração. É a base do servidor hospedado (etapa 3).

**Spec:** [`2026-10-07-monolito-felixo-notion-mcp-design.md`](../specs/2026-10-07-monolito-felixo-notion-mcp-design.md),
seções 3, 7 e 8.

## Regras de todas as partes

- **Nada muda para quem usa hoje.** Comandos e saídas da CLI, ferramentas `notion.*` do MCP e
  rotas REST continuam iguais, e os testes de `tests/contrato/` provam isso.
- Uma parte por PR, completa e reversível sozinha, só com a CI verde. A spec previa uma branch
  única (`feat/paridade-mcp`); PRs pequenos dão o mesmo resultado com menos risco no `main`.
- Nenhuma parte publica versão ou pacote, nem mexe no atualizador nativo.

## Medido em 29/12/2026

- O MCP tem **31** ferramentas (eram 18 quando a spec foi escrita) e a CLI, **67** subcomandos.
- As bordas CLI e MCP já entregam o cliente a quase todo serviço. A credencial da máquina
  sobrevive como padrão em 22 serviços (`cliente or _cliente_padrao()`), e o REST depende dele.
- `os.environ` em 3 serviços, HTTP em 2 (`relatorios_docx`, `downloads`), e
  `domain/tasks.py` importa `integrations`.

## Decisões de desenho

1. **O `Contexto` para na operação.** A operação recebe o `Contexto` e entrega ao serviço o que
   ele já pede por nome (`cliente=`, `tasklist=`). Trocar a assinatura de todo serviço por
   `contexto` mexeria em centenas de chamadas sem isolar nada a mais: o que impede o
   multiusuário é o cliente global, e é ele que sai.
2. **O cliente do `Contexto` é criado no primeiro uso.** Entrada inválida continua recusada antes
   de exigir token.
3. **A entrada da operação é a assinatura da função.** O SDK do MCP já gera dela o modelo
   pydantic e o JSON Schema. Escrever o modelo à mão repetiria os mesmos campos.
4. **Campos do registro entram quando alguém os lê.** `disponibilidade` e o logger por conta são
   da etapa 3; `conjunto` entra com o orçamento de contexto (parte 9).

## Decisões de 30/12/2026

O mantenedor liberou as partes que dependiam dele ("pode ir fazendo tudo, de ponta a ponta"). Valeu
a recomendação da spec, com estas escolhas:

- **Nomes (parte 10):** a ferramenta tem o nome da função, igual ao comando da CLI com `_`. Só os
  nomes novos aparecem em `tools/list`, porque listar os dois dobraria o contexto. Os `notion.*`
  seguem aceitos em `tools/call`, com os argumentos de antes, e saem na 0.7.0. O contrato deles é
  `tests/contrato/nomes_antigos_mcp.json`.
- **Destrutiva pede `confirmar=true`**, como o `--sim` da CLI. O nome antigo não pede, porque não
  pedia.
- **`listar`, `criar`, `mover` e `concluir` devolvem os oito campos** da tarefa em toda borda. As
  cópias de cinco campos saíram.

## Partes

Feitas em 29/12/2026: 1 ([#32](https://github.com/Felipe-Alcantara/Felixo-Notion-MCP/pull/32)), 2 ([#33](https://github.com/Felipe-Alcantara/Felixo-Notion-MCP/pull/33)), 3 ([#34](https://github.com/Felipe-Alcantara/Felixo-Notion-MCP/pull/34)), 4
([#35](https://github.com/Felipe-Alcantara/Felixo-Notion-MCP/pull/35)), 5
([#36](https://github.com/Felipe-Alcantara/Felixo-Notion-MCP/pull/36)), 6
([#37](https://github.com/Felipe-Alcantara/Felixo-Notion-MCP/pull/37)) e 7
([#38](https://github.com/Felipe-Alcantara/Felixo-Notion-MCP/pull/38)), esta sem ferramenta nem comando ainda.
A 8 está feita em parte: tarefas ([#39](https://github.com/Felipe-Alcantara/Felixo-Notion-MCP/pull/39)),
databases ([#40](https://github.com/Felipe-Alcantara/Felixo-Notion-MCP/pull/40)) e páginas
([#41](https://github.com/Felipe-Alcantara/Felixo-Notion-MCP/pull/41)). A 10 veio antes do resto da 8 e
da 9, que dependiam dos nomes.

| # | Parte | Pronta quando |
| --- | --- | --- |
| 1 | **Contratos antes de mexer:** função de cada subcomando e `set_defaults` da CLI, retrato das ferramentas MCP, rotas e respostas do REST | os três contratos passam sobre o código de hoje |
| 2 | **Camadas presas por teste:** `os.environ` e HTTP fora de `domain/` e `services/`, `domain/tasks.py` sem `integrations`, `_servico_do_starter` simplificado | `tests/test_arquitetura.py` verde, sem exceção registrada |
| 3 | **Serviços sem cliente global:** cliente e tasklist passam a ser obrigatórios, e o REST os entrega | nenhum serviço cria o cliente do Notion |
| 4 | **`Contexto` e registro (`api/operations/`) gerando o MCP**, com os nomes de hoje, e a paridade MCP × CLI medida por teste | retrato do MCP idêntico; o teste lista o que ainda só existe na CLI |
| 5 | **REST a partir do registro** | contrato REST idêntico |
| 6 | **Detecção semântica de colunas** (do AI Core): título, status, "concluída" e prazo em qualquer database | tarefas funcionam num database sem `Etapa`/`Esforço`; no database atual nada muda |
| 7 | **`importar_artigo` e `registrar_publicacao`** (do Felixo Editor) e o **conversor único de Markdown**, por testes de caracterização com os casos dos dois | casos do blog e do starter passam no mesmo conversor |
| 8 | **CLI a partir do registro**, um grupo de comandos por PR | retrato da CLI e testes de saída idênticos |
| 9 | **As operações que só a CLI tem entram no MCP**, com `essencial`/`completo` e orçamento de contexto | teste de paridade sem lista de faltas |
| 10 | **Nomes sem ponto** no MCP (`editar_linha`) | nomes novos na lista, antigos aceitos na chamada |
| 11 | **API `2025-09-03` como padrão** | ver "Depende do mantenedor" |

As partes 5 a 9 não dependem umas das outras, só da 4.

Pontos a resolver dentro das partes:

- **5 (resolvido):** o REST filtra por `duracao` e `area` e devolve oito campos por tarefa;
  `notion.list_tasks` aceitava só `status` e devolvia cinco. A parte 10 juntou os pares.
- **6 (resolvido):** `listar` com filtro e `editar` não leem o schema. Eles tentam com as colunas
  padrão e só o leem se o Notion recusar (400, que não grava nada). Quem usa as colunas padrão
  continua com uma requisição.
- **7 (feita até onde não depende de nome):** `services/publicacao.py` tem `importar_artigo` e
  `registrar_publicacao`, e o conversor ganhou `artigo=True`. Falta declará-las como operações, o
  que exige o nome no MCP; só o comando na CLI também não dá, porque a paridade recusa comando
  sem ferramenta.
- **8 (parada num ponto limpo):** 11 comandos chamam a operação, e a função `cmd_*` ficou só com a
  leitura dos argumentos. O que falta está em "O que a CLI ainda não tira do registro".
- **9:** operação nova precisa de nome no MCP. Decidir a parte 10 antes evita criar nome que
  depois muda.

## O que a CLI ainda não tira do registro

Já saem dele: `listar`, `ler`, `criar`, `editar`, `opcoes`, `criar-database`, `clonar-database`,
`mover-database`, `buscar`, `anexar-arquivo` e `aparencia`. O contrato deles é
`tests/contrato/test_saida_cli.py`: antes de mover outro comando, acrescente-o ali e prove que o
teste passa sobre o código antigo.

Nestes, a operação existe, mas chamá-la hoje mudaria a CLI ou tiraria uma opção dela:

| Comando | O que difere |
| --- | --- |
| `mover`, `concluir` | a operação devolve cinco campos da tarefa; a CLI, oito |
| `databases` | a operação ordena por título e devolve `""` sem URL; a CLI mantém a ordem do Notion e `null` |
| `database-atual` | a operação usa a chave `id` e recusa quando não há database; a CLI usa `database_id` e responde vazio |
| `linhas` | falta `--completo` |
| `conteudo` | o aviso é outro, e a CLI ainda lista as databases dentro da página |
| `escrever`, `editar-bloco`, `apagar-bloco` | faltam as opções da CLI, como `--apos`, `--substituir`, o lote e `--forcar-tipos-arriscados` |
| `mover-pagina` | a CLI prevê perdas, simula e confere o pai; a operação só move |
| `ordenar-view` | falta `--tipo` |
| `importar-planilha` | faltam `--chave` e `--dry-run`, e a resposta da CLI tem mais campos |
| `importar-tarefas` | a operação recusa pasta vazia (`""`); na CLI, ela vale como a pasta atual |
| `registro-diario` | a operação corta o recuo do começo do corpo; a CLI não. `estimar` usa o token do `gh` |
| `atualizar-github` | falta `--sem-readme` por conta |
| `coletar-artigos`, `artigo-pdf`, `traduzir`, `importar-artigos` | faltam opções ou campos da CLI |
| `artigo-markdown`, `gerar-capa` | quase nada difere (a recusa de link vazio, no primeiro), mas trocar só os dois não apaga código repetido |

Completar uma dessas operações muda a ferramenta do MCP. Criar uma segunda, sem ferramenta, só
para a CLI não elimina repetição nenhuma. As duas saídas dependem da parte 10. Os outros comandos
não têm operação: ela nasce com a ferramenta, na parte 9.

## Depende do mantenedor

- **Se a leitura da CLI e do MCP adota as listas compactas e a numeração real** do modo artigo.
  Hoje cada item sai como `1.`, com linha em branco entre eles. Mudar altera a saída de `conteudo`.
- **Medir a API nova no workspace real (parte 11).** O critério de aceite da spec exige a medição
  antes da troca, com o token do mantenedor.
