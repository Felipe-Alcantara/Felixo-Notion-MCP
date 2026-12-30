# 🔗 MCP — Ponte com o Felixo-AI-Core

> **O que é este documento**: descreve a camada MCP (Model Context Protocol)
> deste projeto — como as capacidades de Notion são expostas como ferramentas
> que agentes do Felixo-AI-Core consomem.
>
> **MCP e CLI são irmãos.** Ambos são **bordas finas sobre os mesmos `services/`** —
> nenhum reimplementa regra de negócio. O **MCP** serve os agentes do Felixo-AI-Core;
> a **CLI** ([Ciclo 2](AGENTES.md#-ciclo-2--agentes-do-front-rico-cli-e-multi-tabela),
> pasta `src/felixo_notion_mcp/api/cli/`) serve uso direto por linha de
> comando e uma IA local. Quem mexer numa
> operação deve garantir que a regra continue nos `services`, para as duas bordas
> herdarem o mesmo comportamento.

> **Estado em 2026-10-07:** o servidor MCP vive em
> `src/felixo_notion_mcp/api/mcp/server.py`, no pacote único do repositório. Na
> instalação publicada (pacote `notion-workspace-app`) ele é iniciado pela fachada
> `notion-automacoes mcp start`; no checkout, por `felixo-notion-mcp mcp start`.

---

## Visão geral

O [Felixo-AI-Core](https://github.com/Felipe-Alcantara/Felixo-AI-Core) é o
orquestrador de agentes. Este projeto é a **camada de dados do Notion**. A
comunicação entre os dois acontece via **MCP**: este projeto oferece
ferramentas; o Felixo-AI-Core decide qual agente usa qual ferramenta.

```text
┌─────────────────────────────────┐
│  Felixo-AI-Core (orquestrador) │
│  Decide quem faz o que         │
└──────────┬──────────────────────┘
           │ MCP (stdio)
┌──────────▼──────────────────────┐
│  api/mcp/server.py (este repo)  │
│  Uma ferramenta por operação    │
│  Invólucros sobre services/     │
└──────────┬──────────────────────┘
           │ integrations/notion_client.py
┌──────────▼──────────────────────┐
│  API do Notion                  │
└─────────────────────────────────┘
```

---

> **Por URL:** o servidor hospedado oferece 49 destas ferramentas, as que não mexem no disco nem na
> credencial da máquina ([HOSPEDADO.md](HOSPEDADO.md)).

## Ferramentas expostas

São 72 ferramentas, uma por operação. Todo comando da CLI que mexe no Notion tem a sua, com o mesmo
nome e `_` no lugar de `-` (`editar-linha` → `editar_linha`).

O cliente que carrega todas no contexto do modelo pode pedir só as do dia a dia, marcadas com ★:

```bash
felixo-notion-mcp mcp start --conjunto essencial
```

| Conjunto | Ferramentas | Tamanho das definições |
|---|---|---|
| `completo` (padrão) | 72 | ~54 mil caracteres, perto de 15 mil tokens |
| `essencial` | 16 | ~12 mil caracteres, perto de 3,5 mil tokens |

O teto dos dois está em `tests/contrato/test_orcamento_mcp.py`. A descrição completa de cada
ferramenta, com os argumentos, é a docstring da operação em `api/operations/`.

### Tarefas

| Ferramenta | Acesso | O que faz |
|---|---|---|
| `listar` ★ | lê | Lista as tarefas do database de tarefas, todas ou só as que passam nos filtros. |
| `ler` | lê | Lê uma tarefa do database de tarefas pelo ID. Para qualquer outra página, `conteudo`. |
| `criar` ★ | grava | Cria uma linha no database de tarefas ou em qualquer outro, com colunas e corpo. |
| `editar` ★ | grava (repetir não muda) | Edita um ou mais campos de uma tarefa; mover e concluir são mudar o `status`. |
| `opcoes` ★ | lê | Valores aceitos em status, duração e áreas do database de tarefas. |
| `database_atual` | lê | Database de tarefas em uso: id, título, URL e fontes de dados. |
| `mover` | grava (repetir não muda) | Move uma tarefa para outro status (o nome da etapa, como em `opcoes`). |
| `concluir` | grava (repetir não muda) | Conclui uma tarefa. `status_concluido` é a etapa de conclusão (ex.: "Concluída"). |
| `importar_tarefas` | grava | Grava um lote de rascunhos como tarefas num database, sem duplicar. |

### Páginas e blocos

| Ferramenta | Acesso | O que faz |
|---|---|---|
| `buscar` ★ | lê | Pesquisa páginas e databases visíveis à integração pelo título; sem `query`, lista tudo. |
| `conteudo` ★ | lê | Lê uma página completa: propriedades PRIMEIRO, depois o corpo em Markdown. |
| `blocos` ★ | lê | Lista os blocos de uma página COM o ID de cada um, para editar, inserir depois ou apagar. |
| `ler_bloco` | lê | Lê um bloco pelo ID: Markdown inteiro com os filhos, tipo, pai e datas. |
| `criar_subpagina` ★ | grava | Cria uma página dentro de outra. Para linha de database, use `criar`. |
| `escrever` ★ | grava | Acrescenta conteúdo (em Markdown) a uma página, no fim dela ou num ponto escolhido. |
| `substituir_conteudo` | **apaga** | Troca o corpo inteiro de uma página. |
| `editar_bloco` ★ | grava (repetir não muda) | Substitui o texto de um bloco existente por uma linha de Markdown. |
| `trocar_trecho` ★ | grava | Troca um trecho do texto de um bloco e preserva o resto. |
| `apagar_bloco` ★ | **apaga** | Manda um bloco para a lixeira. |
| `limpar` | **apaga** | Apaga de uma vez o corpo de uma página. |
| `restaurar_bloco` | grava (repetir não muda) | Tira blocos da lixeira pelo ID: desfaz `apagar_bloco`, `limpar` e `substituir_conteudo`. |
| `copiar_corpo` | grava | Copia o corpo de uma página para o fim de outra, bloco a bloco, sem passar por Markdown. |
| `reordenar_bloco` | grava | Move um bloco de texto para outra posição da mesma página. Ele ganha um ID NOVO. |
| `importar_artigo` | grava | Lê uma página como artigo para publicar: título, Markdown e imagens com legenda. |
| `registrar_publicacao` | grava (repetir não muda) | Grava na linha do artigo a URL do post e o status de publicado. |
| `mover_pagina` | grava (repetir não muda) | Move uma página para outra página ou database, prevendo o que muda nas colunas. |
| `anexar_arquivo` | grava | Sobe um arquivo local e o acrescenta numa coluna de arquivos de uma linha. |
| `aparencia` | grava (repetir não muda) | Define o ícone e/ou a capa de uma página (emoji, URL ou imagem local). |

### Databases

| Ferramenta | Acesso | O que faz |
|---|---|---|
| `databases` | lê | Lista os databases visíveis à integração, na ordem do Notion. |
| `linhas` ★ | lê | Lista as linhas (páginas) de um database. Use quando `conteudo` disser que o ID é um. |
| `schema` ★ | lê | Descreve as colunas de um database: tipo, opções válidas, calculadas e relações. |
| `editar_linha` ★ | grava | Edita as colunas de uma linha de qualquer database. Faça ISTO antes de escrever o corpo. |
| `relacionar` ★ | grava (repetir não muda) | Liga duas linhas por uma coluna de relação, NOS DOIS SENTIDOS. |
| `exemplo` | lê | Traz de 2 a 4 linhas de um database (o de tarefas, se omitido) com colunas e corpo. |
| `garantir_coluna` | grava (repetir não muda) | Acrescenta uma coluna a um database, se ela ainda não existir. Não apaga nada. |
| `renomear_coluna` | grava (repetir não muda) | Renomeia uma coluna de um database, sem tocar no tipo, nas opções nem nas linhas. |
| `remover_coluna` | **apaga** | Remove uma coluna de um database, com os valores dela em TODAS as linhas. |
| `renomear_database` | grava (repetir não muda) | Troca o título de um database. |
| `normalizar_nomes` | grava (repetir não muda) | Renomeia colunas e opções de um database (o de tarefas, se omitido) para nomes claros. |
| `modelos_listar` | lê | Lista os modelos nativos (templates) de um database. |
| `modelos_preencher` | grava (repetir não muda) | Preenche os modelos vazios de um database com nome, colunas e corpo. |
| `clonar_database` | grava | Clona um database com todas as colunas, sem vínculo com a origem. |
| `criar_database` | grava | Cria um database numa página, com colunas tipadas. |
| `importar_planilha` | grava | Importa uma planilha local (.xlsx/.csv) para um database do Notion. |
| `mover_database` | grava (repetir não muda) | Move um database inteiro para outra página. |
| `ordenar_view` | grava (repetir não muda) | Ordena uma view de database por uma propriedade e confere por releitura. |

### Workspace e estrutura

| Ferramenta | Acesso | O que faz |
|---|---|---|
| `mapear` | grava | Resume o que a integração vê: totais, raízes, títulos repetidos e órfãos. |
| `inventario` | grava | Grava num JSON local cada página e database visível, com datas, caminho e colunas. |
| `baixar_corpos` | grava | Baixa para uma pasta local o Markdown das páginas de um `inventario`. |
| `buscar_conteudo` | lê | Procura uma expressão regular no texto completo baixado por `baixar_corpos`. |
| `inspecionar_estrutura` | lê | Lê a árvore de subpáginas e databases de uma página, até `profundidade` níveis. |
| `clonar_estrutura` | grava | Copia a forma de uma página de projeto para outra, sem o conteúdo da origem. |
| `montar_estrutura_projeto` | grava | Aplica numa página o padrão fixo de projeto do workspace. |

### Relatórios diários

| Ferramenta | Acesso | O que faz |
|---|---|---|
| `relatorio_do_dia` | grava | Cria ou complementa a linha de um dia num database de Relatórios diários. |
| `relatorios_do_git` | grava | Reconstrói relatórios diários do histórico de vários repositórios locais, um por dia. |
| `exportar_docx` | grava | Exporta relatórios diários para DOCX numa pasta local, um arquivo por dia. |

### Registro diário

| Ferramenta | Acesso | O que faz |
|---|---|---|
| `registro_diario_garantir` | grava | Cria a linha de um dia no Registro diário só se ela não existir (nunca duplica). |
| `registro_diario_pendencias` | grava | Cria o dia no Registro diário levando as tarefas não concluídas do dia anterior. |
| `registro_diario_estimar` | grava (repetir não muda) | Estima horas, hora de acordar, sono e produtividade de cada dia do Registro diário. |

### Biblioteca

| Ferramenta | Acesso | O que faz |
|---|---|---|
| `coletar_artigos` | lê | Lista os artigos de um site (feed, sitemap e links da página inicial). |
| `artigo_markdown` | lê | Baixa uma página e extrai título, data, texto, links, imagens e markdown. |
| `traduzir` | lê | Traduz um Markdown por IA, com blocos de código e metadados intactos. |
| `artigo_pdf` | grava | Gera o PDF de um Markdown com metadados (Edge/Chrome headless). Cria arquivo local. |
| `gerar_capa` | grava | Desenha uma capa 1500x600 original (tipografia e formas abstratas). Cria arquivo local. |
| `importar_artigos` | grava | Grava rascunhos (`<chave>.json`/`.md`) numa biblioteca sem duplicar nem apagar. |
| `ajustar_imagem` | grava | Reduz largura e peso de uma imagem local (JPEG), até caber em `limite_mb` se informado. |
| `blog_para_biblioteca` | grava | Transforma os posts de um blog Hugo local em PDFs e rascunhos para `importar_artigos`. |
| `sinopses_pendentes` | grava | Separa as linhas sem sinopse e grava em `saida` os dossiês para quem vai redigir. |
| `sinopses_validar` | lê | Confere os `<id>.md` de sinopse de uma pasta antes de `sinopses_gravar`. |
| `sinopses_gravar` | grava | Grava as sinopses de uma pasta no corpo das páginas, sem apagar nada. |

### GitHub

| Ferramenta | Acesso | O que faz |
|---|---|---|
| `atualizar_pagina_projeto` | grava (repetir não muda) | Atualiza uma página de projeto com os metadados do GitHub informados. |
| `atualizar_github` | grava (repetir não muda) | Sincroniza o database GITHUB com os repositórios das contas: propriedades e README. |

Detalhes que valem para mais de uma:

- **Barra no Markdown.** O texto literal que a releitura tomaria por sintaxe sai com barra: marcador de ênfase (`a\*b e c\*d`), começo de bloco (`1\. passo`, `\- item`, `\---`), crase, link (`\[x](y)`), tag (`\<b>`) e entidade (`\&amp;`). Mantenha a barra ao regravar: é ela que devolve o mesmo texto Na escrita, a barra escapa pontuação, como no CommonMark (`\*` é um asterisco no texto, não um marcador; `\<b>` e `\&amp;` ficam como texto).
- **Só acrescentar, ou trocar tudo.** `escrever` nunca apaga; quem troca o corpo é
  `substituir_conteudo`. `escrever` recusa página que contém database, porque o conteúdo dela
  são as linhas.
- **Argumento que não existe é recusado**, com a lista dos que existem, e nada é feito. Um
  `dry_run` ou um `substituir` ignorado faria outra coisa e diria que deu certo.
- **Resposta cortada avisa.** O Notion para em 10 mil resultados por consulta. Quando isso acontece,
  a resposta traz `avisos` nos dados e no texto (na CLI, `avisos` ao lado de `dados`, ou no stderr).
  O REST só registra no log.
- **Lote.** O `--arquivo` da CLI não tem par no MCP: o cliente chama a ferramenta uma vez por item.
- **Arquivo local.** As ferramentas que recebem caminho (`importar_planilha`, `anexar_arquivo`,
  `inventario`...) leem e gravam no disco de quem roda o servidor.

As ferramentas de tarefas/projetos cobrem as **propriedades**; as de conteúdo
(`buscar`, `conteudo`, `escrever`, `editar_bloco`, `trocar_trecho`, `apagar_bloco`)
dão acesso ao **corpo** das páginas — qualquer página visível à integração, não
só os databases configurados. Assim a IA pesquisa, lê notas, escreve e edita
conteúdo, e — com confirmação — apaga blocos.

Cada ferramenta sai de uma operação declarada em `api/operations/` (em
`src/felixo_notion_mcp/`), que é um invólucro fino sobre os casos de uso de `services/`, como `tarefas.py`, `projetos.py` e `conteudo.py`, ou sobre o
`NotionClient` quando a operação é uma chamada só (criar database, mover página ou
database) — não reimplementa regra de negócio. Entradas
textuais obrigatórias são validadas na operação, e o servidor MCP sanitiza erros internos e
upstream.

### Anotações MCP

Saem do `efeito` da operação:

| Acesso na tabela | `readOnlyHint` | `destructiveHint` | `idempotentHint` |
|---|---|---|---|
| lê | `true` | `false` | — |
| grava | `false` | `false` | `false` |
| grava (repetir não muda) | `false` | `false` | `true` |
| **apaga** | `false` | **`true`** | `true` |

`openWorldHint` é sempre `true`. Ferramenta que só cria arquivo local conta como "grava".

Essas anotações são apenas **hints do protocolo**. A confirmação obrigatória é
responsabilidade do host ([quem pede a confirmação](#quem-pede-a-confirmação)). A
ferramenta destrutiva tem uma trava a mais: sem `confirmar=true` ela não faz nada e diz o
que aconteceria.

### Nomes antigos (`notion.*`)

Em 30/12/2026 as ferramentas trocaram de nome: sem ponto, em português e igual ao comando
da CLI (`editar-bloco` → `editar_bloco`), porque a API do Claude só aceita letras, números,
`_` e `-` em nome de ferramenta. `tools/list` traz só os nomes novos. `tools/call` **ainda
aceita os antigos**, com os mesmos argumentos, e registra um aviso no log do servidor. Eles
saem na versão 0.7.0.

Quem precisa mexer em algo:

- **Regra de permissão do cliente** (no Claude Code, `mcp__<servidor>__notion_delete_block`
  em `deny`, `ask` ou `allow`): troque pelo nome novo. Uma regra de bloqueio com o nome
  antigo **não bloqueia** o novo.
- **Prompt ou skill que cita `notion.*`**: continua entendido, mas o nome da lista é o novo.
- **Script que chama por MCP**: nada até a 0.7.0. As respostas ganharam campos e não perderam
  nenhum. `apagar_bloco` e `mover_pagina` passaram a conferir o alvo antes, também pelo nome
  antigo: subpágina, database e valor de coluna que se perderia são recusados sem a opção.

| Antes | Agora |
|---|---|
| `notion.append_content` | `escrever` |
| `notion.article_to_pdf` | `artigo_pdf` |
| `notion.carry_over_daily_log` | `registro_diario_pendencias` |
| `notion.clone_database` | `clonar_database` |
| `notion.conclude_task` | `concluir` |
| `notion.create_database` | `criar_database` |
| `notion.create_task` | `criar` |
| `notion.delete_block` | `apagar_bloco` |
| `notion.discover_articles` | `coletar_artigos` |
| `notion.edit_block` | `editar_bloco` |
| `notion.ensure_daily_log_day` | `registro_diario_garantir` |
| `notion.estimate_daily_log` | `registro_diario_estimar` |
| `notion.extract_article` | `artigo_markdown` |
| `notion.generate_cover` | `gerar_capa` |
| `notion.import_articles` | `importar_artigos` |
| `notion.import_spreadsheet` | `importar_planilha` |
| `notion.import_tasks` | `importar_tarefas` |
| `notion.list_database_rows` | `linhas` |
| `notion.list_tasks` | `listar` |
| `notion.move_database` | `mover_database` |
| `notion.move_page` | `mover_pagina` |
| `notion.move_status` | `mover` |
| `notion.read_page_content` | `conteudo` |
| `notion.replace_text` | `trocar_trecho` |
| `notion.search` | `buscar` |
| `notion.set_page_appearance` | `aparencia` |
| `notion.sort_view` | `ordenar_view` |
| `notion.translate_markdown` | `traduzir` |
| `notion.update_github_inventory` | `atualizar_github` |
| `notion.update_project_page` | `atualizar_pagina_projeto` |
| `notion.upload_file` | `anexar_arquivo` |

---

## Como rodar

### CLI irmã

A CLI do Ciclo 2 fica em `src/felixo_notion_mcp/api/cli/` e usa os mesmos casos de uso de
`src/felixo_notion_mcp/services/tarefas.py`. Ela é útil quando uma IA local ou script quer uma
saída JSON estável sem subir servidor MCP:

```bash
notion-automacoes --json tasks listar
notion-automacoes --json tasks criar "Nova tarefa" --status "Entrada"
notion-automacoes --json tasks editar <task_id> --status "Assim que possível"
notion-automacoes --json tasks opcoes
notion-automacoes --json tasks mapear
```

Contrato de saída:

```json
{ "ok": true, "dados": {} }
```

Em erro:

```json
{ "ok": false, "erro": { "mensagem": "..." } }
```

### Pré-requisitos

```bash
pipx install "notion-automacoes[app]"  # uso público
# ou, pelo checkout deste repositório:
uv sync --locked --all-extras
```

### Variáveis de ambiente

O servidor MCP lê do ambiente (ou do `.env` na raiz):

| Variável | Obrigatória | Descrição |
|---|---|---|
| `NOTION_TOKEN` | sim | Token de integração do Notion |
| `NOTION_DATABASE_ID` | sim | ID do database de tarefas |

### Execução

```bash
# Instalação pública: stdio (padrão; é o cliente MCP que inicia o processo)
notion-automacoes mcp start

# Checkout deste repositório:
uv run felixo-notion-mcp mcp start
# ou direto pelo módulo do servidor:
uv run python -m felixo_notion_mcp.api.mcp.server

# Streamable HTTP para debug local (endpoint http://127.0.0.1:8000/mcp)
uv run python -m felixo_notion_mcp.api.mcp.server --transport streamable-http
```

Ou pelo menu interativo:

```bash
python start_app.py
# → "Subir servidor MCP"
```

O menu abre o MCP em um terminal dedicado; o menu principal permanece livre para
subir a API web ou iniciar outras ações em paralelo.

---

## Configuração no Felixo-AI-Core

O Felixo-AI-Core não inicia este servidor por conta própria: ele chega a um agente quando a
pessoa o cadastra no app (Configurações > Integrações) ou na CLI do agente. A configuração
abaixo é o contrato esperado para o cliente de servidores MCP externos:

```json
{
  "notion": {
    "command": "notion-automacoes",
    "args": ["mcp", "start"],
    "env": {
      "NOTION_TOKEN": "${NOTION_TOKEN}",
      "NOTION_DATABASE_ID": "${NOTION_DATABASE_ID}"
    }
  }
}
```

### Quem pede a confirmação

As anotações são só avisos: quem pergunta à pessoa é o cliente. No Felixo-AI-Core (conferido
em 30/12/2026), um servidor cadastrado pela pessoa cai nas regras de
`app/electron/services/claude-ask-risky-rules.cjs`, que olham pedaços do **nome** da
ferramenta, em inglês (`delete`, `remove`, `trash`...). `apagar_bloco` casava com
`delete`; `apagar_bloco` só casa quando a lista ganhar `apagar`. Até lá, o que segura um
apagar acidental é o `confirmar=true`. O catálogo `felixo-tool-catalog.cjs`, que listava
cinco destas ferramentas, foi apagado do AI Core em 22/12/2026 porque nada o usava.

---

## Arquitetura e decisões

1. **Sem Django**: o servidor MCP cria a `TaskList` diretamente de
   `domain/tasks.py`, lendo token e database ID do ambiente. Não depende do
   Django — é um processo separado do servidor web.

2. **DI dos serviços**: as funções de `services.tarefas` aceitam um parâmetro
   `tasklist` injetável. O MCP server cria a `TaskList` e injeta, seguindo o
   mesmo padrão que os testes usam.

3. **Delete protegido**: `apagar_bloco` arquiva blocos e é destrutiva. A
   ferramenta declara `destructiveHint=True` e só executa com `confirmar=true`; o host
   deve exigir confirmação antes de executar. Mudanças de tarefa, conteúdo e páginas de projeto também requerem
   confirmação no host.

4. **Transportes**: `stdio` é o padrão local para o Felixo-AI-Core. Streamable HTTP
   existe apenas para depuração local. SSE legado não é exposto.

5. **Página de projeto por caso de uso**: `atualizar_pagina_projeto` constrói um
   `RepoInfo` normalizado e delega a `services.projetos.atualizar_pagina_projeto`.
   O serviço reutiliza `CamposProjeto` e o mapeamento da sincronização GitHub; o MCP
   não monta payload cru do Notion.

6. **SDK `mcp` 2.x** (`mcp>=2.3,<3`, classe `MCPServer`, que no 1.x se chamava
   `FastMCP`). O servidor atende as duas eras do protocolo: clientes que abrem com o
   handshake `initialize` (versões de 2025, como `2025-06-18` e `2025-11-25`) e
   clientes que usam `server/discover` (`2026-07-28`). O `serverInfo` anuncia o nome
   `notion` e a versão do pacote. Falha prevista (entrada inválida, Notion
   indisponível, configuração ausente) volta com `isError: true` e o texto é o
   envelope de erro da CLI: `{"ok": false, "erro": {"codigo", "mensagem",
   "proximo_passo", "http_status", "notion_code", "detalhes"}}`. Qualquer outro erro o SDK
   trata como queda: o traceback fica no log do servidor e o modelo só fica sabendo que
   a ferramenta falhou, sem detalhe interno.

---

## Testes

```bash
uv run python -m pytest tests/api/mcp/ tests/services/test_services_projetos.py tests/api/cli/test_cli_notion_tasks.py -v
```

Os testes cobrem:

- superfície pública (`tests/contrato/retrato_mcp.json`) e os nomes antigos, que ainda respondem
  (`tests/contrato/test_nomes_mcp.py`);
- anotações MCP de leitura, criação e atualização;
- serialização de `Tarefa` sem expor `bruto`;
- validação de entradas e variáveis de ambiente;
- ferramentas com Notion mockado (`responses`);
- seleção real do transporte passado ao SDK;
- metadata do servidor;
- o que o modelo lê quando uma ferramenta falha (falha prevista com a mensagem,
  queda sem detalhe interno);
- **o contrato no fio** (`test_mcp_stdio.py`): sobe o servidor por `stdio` e conversa
  em JSON-RPC cru, sem o SDK do lado do cliente. Confere a negociação de um protocolo
  da era do `initialize`, o `serverInfo`, as instruções, a lista de ferramentas, as
  anotações em camelCase, os esquemas de entrada, o erro de ferramenta como
  `isError` e a saída limpa ao fechar o stdin. Como não depende da versão do SDK, é
  ele que pega uma troca de versão que mude o que o host recebe.

Validação de 25 de junho de 2026: **32 testes focados** (`test_mcp_server.py` +
`test_services_projetos.py`) e handshake real por `stdio` listando as cinco
ferramentas `notion.*`.

Validação de 19 de outubro de 2026, na migração para o SDK `mcp` 2.3.0: os testes
de `tests/api/mcp/` passam em Python 3.10, 3.11 e 3.13. O cliente oficial do SDK 2.x
conectou por `stdio` nas duas eras (`2026-07-28` no modo `auto`, `2025-11-25` no
modo `legacy`), listando as 18 ferramentas. O transporte Streamable HTTP respondeu
ao `initialize` em `http://127.0.0.1:8000/mcp`.

## Biblioteca

As ferramentas da biblioteca são as mesmas operações dos comandos da CLI. `artigo_markdown` traz só
o miolo do artigo, pronto para a `artigo_pdf`; `importar_artigos` grava rascunhos num database sem
duplicar, com `dry_run` por padrão. Geração de PDF, capas e redução de imagens pedem o extra
`[biblioteca]` (markdown, pyyaml, pillow) e, no caso do PDF, Edge ou Chrome instalado.

## Views e Registro diário

- `ordenar_view` — ordena uma view pela Views API oficial (`/views`, versão `2026-03-11`)
  e confere por releitura. A API devolve a propriedade pelo ID, não pelo nome.
- `registro_diario_garantir` — cria a linha de um dia (`DD-MM-AAAA`) só se ela não
  existir, com propriedades antes do corpo; sem corpo, usa o do modelo "Dia padrão".
- `registro_diario_pendencias` (2026-10-21) — cria o dia levando as tarefas não concluídas
  do dia anterior (ou de `origem_id`), bloco a bloco: tarefa pendente vai inteira, com passos
  e notas, e a concluída fica na origem (sem check mas com todos os passos marcados também
  conta como concluída). `fecho` é o Markdown das anotações e do resumo;
  `dry_run` devolve a prévia sem criar nada. Nunca duplica o dia.
- `registro_diario_estimar` — estima horas por área, hora de acordar, sono e produtividade
  pelos commits do GitHub (`GITHUB_TOKEN` para repositórios privados) e pelos blocos
  `HH:MM–HH:MM` dos relatórios diários. Sem `aplicar` só mostra; com `aplicar` grava nos
  campos vazios. Banho nunca é estimado, e dia sem rastro fica vazio.

Criar modelo nativo de database e defini-lo como padrão continua fora da API pública e do
MCP oficial do Notion (medido em 2026-10-20): isso só pela interface.

## Lote de tarefas

`importar_tarefas` é o mesmo `importar-tarefas` da CLI (serviço `importacao_tarefas`):
uma pasta de rascunhos vira tarefas num database.

- `<chave>.json`: `chave` (igual ao nome do arquivo), `titulo`, `propriedades`
  (`coluna -> valor`; lista em multi_select e relação) e `relacoes` (`alvo`, `coluna`,
  `motivo`), em que `alvo` é `chave:<x>` de outro rascunho ou o ID/link de uma tarefa
  existente; `<chave>.md` é o corpo, já com o cabeçalho que o padrão local pedir.
- `lote.json` (opcional): `propriedades` comuns ao lote (as do rascunho vencem) e
  `simetricas`, as relações de mão única do próprio database que são simétricas (como
  "Subtarefas relacionadas"). O schema não distingue simétrica de hierarquia ("Subtarefas"),
  e gravar a volta numa de hierarquia criaria um ciclo, então relação de mão única sem
  declaração é recusada. A de mão dupla ("Bloqueada por" ↔ "Bloqueia") não precisa.
- Valida tudo pelo schema antes de escrever; pula títulos que já existem; escreve corpo só em
  página vazia, trocando `chave:x` por link; liga as relações em rodadas que nunca mexem na
  mesma página ao mesmo tempo; e acrescenta "Tarefas relacionadas" nas duas pontas, só com o
  que falta nessa seção (link no resto do corpo não conta, porque não traz o motivo).
  `dry_run` mostra o plano; `conferir` relê tudo e devolve `problemas`.
