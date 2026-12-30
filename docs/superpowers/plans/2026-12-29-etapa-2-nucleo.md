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
da 9, que dependiam dos nomes. A 8, a 9 e a 11 terminaram em 30/12.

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
| 11 | **API `2025-09-03` como padrão** | leituras iguais às da versão anterior no workspace real |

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
- **8 (feita):** todo comando que tem operação chama a operação, e a função `cmd_*` ficou com a
  leitura dos argumentos e o que é do terminal: arquivo, lote com progresso, `desfazer`.

## Como a parte 8 terminou

- **A operação ganhou as opções da CLI**, e com isso a ferramenta também. Todo parâmetro novo é
  opcional, e nenhum campo de resposta saiu.
- **`escrever --substituir` virou a operação `substituir_conteudo`**, destrutiva: a mesma ferramenta
  não pode ora acrescentar, ora apagar, porque o cliente decide o que confirmar pela anotação.
- **`aceitar_perda_de_formatacao` entrou no MCP.** Em 29/12 tinha ficado de fora para não liberar
  apagar uma menção. O padrão continua recusando e apontando `trocar_trecho`; a opção existe porque a
  paridade a pede, e a descrição exige o aval da pessoa para aquela perda.
- **Lote é da borda.** `--arquivo` lê um arquivo, mostra progresso e segue depois de um erro; cada
  item chama a mesma operação. Um cliente MCP chama a ferramenta uma vez por item.
- **O erro do MCP é o envelope da CLI** (spec 3.2), sem o prefixo do SDK. Antes, recusas como
  "a página contém um database" chegavam ao modelo como erro interno, sem motivo.
- O contrato desses comandos é `tests/contrato/test_delegacao_cli.py`, que passou sobre o código
  antigo antes da mudança.

## Como a parte 9 terminou

- **37 comandos ganharam operação**, e com ela ferramenta; a CLI chama a operação. O teste de
  paridade não tem mais lista de faltas: comando sem ferramenta reprova.
- **`importar_artigo` e `registrar_publicacao`** (parte 7) entraram como operações, com comando na
  CLI.
- **`criar` serve a qualquer database**, com colunas e corpo, como o `criar --database --set
  --conteudo` da CLI. A regra que morava na borda (preflight de `Projeto`, corpo da linha nova, erro
  com o ID) foi para `services/linhas.py`.
- **Orçamento medido em caracteres** do JSON de nome, descrição e entrada. As 31 ferramentas de antes
  ocupavam 26,6 mil; as 72 ocupam 53,8 mil, e o conjunto essencial, 12 mil. O aviso de confirmação
  saiu das descrições e é posto pelo servidor, a partir do efeito.
- **Padrão `completo`**, como na spec. `mcp start --conjunto essencial` troca.
- `explorar` continua só no REST: `linhas` com `completo` e `schema` cobrem o mesmo no MCP.

## Como a parte 11 terminou

- **O cliente fala a versão nova e responde no formato de antes.** Quem chama continua passando
  `database_id`: o `NotionClient` acha a fonte, junta as colunas ao database, troca cada
  `data_source` da busca pelo database dele e devolve o database como pai da linha. Nenhum serviço
  mudou.
- **Medido no workspace real em 30/12, só com leitura** (perfil `felipe`, toda requisição que não
  fosse leitura barrada antes de sair):
  - os 118 databases visíveis têm uma fonte só. ID, título, descrição, URL, pai e nomes de coluna são
    iguais nas duas versões, e a busca os traz na mesma ordem;
  - 73 respostas da CLI, com o código de antes e o de depois. Iguais, fora: 4 tarefas e 1 linha que
    outra sessão editou entre as duas rodadas (conferido pela hora da edição), o `pai_atual` do
    `mover-pagina --dry-run`, que ganhou `data_source_id`, e o título de dois databases sem nome, que
    a API nova chama de "New database". O último foi corrigido e conferido de novo;
  - 1 fórmula difere: a versão antiga devolve zeros no lugar do ID da fonte que ela cita;
  - 621 requisições no lugar de 590 (5% a mais): ler as colunas passou a pedir o database e a fonte.
    O ID da fonte fica em cache, e criar linhas em lote não relê o database.
- **Database com mais de uma fonte** é recusado com a lista das fontes. Antes, o Notion recusava com
  um 400 genérico.
- **Escrita provada em 30/12**, numa subpágina de teste que depois foi para a lixeira: criar, renomear
  e clonar database, criar e editar linha, renomear e remover coluna. A documentação não diz, mas a
  fonte herda o título do database ao criar e ao renomear, e `buscar`, `databases` e `schema` mostram o
  nome novo (a busca do Notion levou de 17 a 34 s para indexar).
- **Voltar atrás** é reverter este PR: nenhum dado, configuração ou formato de saída mudou.

## Depende do mantenedor

- **Se a leitura da CLI e do MCP adota as listas compactas e a numeração real** do modo artigo.
  Hoje cada item sai como `1.`, com linha em branco entre eles. Mudar altera a saída de `conteudo`.
