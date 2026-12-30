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

## Ferramentas expostas

São 32 ferramentas. A tabela traz as 20 de tarefas e conteúdo; as outras 12 estão no fim
deste documento: [biblioteca](#ferramentas-da-biblioteca-2026-10-20) (7),
[views e Registro diário](#views-e-registro-diário-2026-10-20) (4) e
[lote de tarefas](#lote-de-tarefas-2026-10-21) (1).

| Ferramenta | Acesso | Confirmação | O que faz |
|---|---|---|---|
| `listar` | read | não | Lista tarefas, com filtro opcional por status, duração e áreas |
| `criar` | write | sim | Cria uma nova tarefa |
| `mover` | write | sim | Move uma tarefa para outro status |
| `concluir` | write | sim | Conclui uma tarefa com o status informado |
| `atualizar_pagina_projeto` | write | sim | Atualiza metadados de uma página de projeto |
| `buscar` | read | não | Pesquisa páginas e databases visíveis à integração |
| `conteudo` | read | não | Lê as propriedades e o corpo (Markdown) de uma página; se o ID for um database, avisa e já traz as linhas; se a página contiver databases, lista-os em `databases_dentro`. O texto literal que a releitura tomaria por sintaxe sai com barra: marcador de ênfase (`a\*b e c\*d`), começo de bloco (`1\. passo`, `\- item`, `\---`), crase, link (`\[x](y)`), tag (`\<b>`) e entidade (`\&amp;`). Mantenha a barra ao regravar: é ela que devolve o mesmo texto |
| `linhas` | read | não | Lista as linhas de um database (resolve *data sources* do modelo novo do Notion); com `completo`, traz também as propriedades |
| `clonar_database` | write | sim | Clona um database com todas as propriedades, sem vínculo com a origem (auto-relações apontam pro clone, externas são preservadas; copia linhas opcionalmente, com as ligações entre elas). Se falhar no meio, o clone incompleto vai para a lixeira |
| `escrever` | write | sim | Acrescenta conteúdo (Markdown) ao fim de uma página, ao começo (`inicio`) ou depois de um bloco (`apos`); não apaga nada e recusa página que contém database; o recuo do Markdown é conteúdo e chega intacto (uma lista recuada por igual não vira lista aninhada); a barra escapa pontuação, como no CommonMark (`\*` é um asterisco no texto, não um marcador; `\<b>` e `\&amp;` ficam como texto). Devolve `id`, `blocos_anexados` (a contagem, um número), `blocos_criados` (`id` e `tipo` de cada bloco de topo) e `posicao` |
| `substituir_conteudo` | **delete** | **sim** | Troca o corpo inteiro de uma página (o `escrever --substituir` da CLI) — **destrutivo**: só executa com `confirmar=true`. Mantém o que não se recria a partir de Markdown, salvo com `apagar_tudo` |
| `editar_bloco` | write | sim | Substitui o texto de um bloco existente. Lê o bloco antes: texto sem prefixo mantém o tipo, `5. `, `- ` e `> ` de outro tipo são o começo do texto (`5. Desligar` num título grava o título `5. Desligar`), num bloco de código o texto inteiro é o código (com o recuo inicial) e a edição que perderia menção, equação, sublinhado ou cor é recusada (para ela, `trocar_trecho`), a não ser com `aceitar_perda_de_formatacao` |
| `trocar_trecho` | write | sim | Troca um trecho do texto de um bloco (`antigo` por `novo`) sem mexer no resto: menção, equação, link, cor e sublinhado ficam como estavam. O trecho é texto puro e precisa caber numa formatação só; se aparecer mais de uma vez, é recusado sem `todas`. Devolve `id`, `editado`, `tipo`, `ocorrencias`, `markdown` (o bloco como ficou) e `editado_em` |
| `apagar_bloco` | **delete** | **sim** | Apaga (arquiva) um bloco — **destrutivo**: só executa com `confirmar=true`, e subpágina ou database só com `forcar_tipos_arriscados` |
| `atualizar_github` | write | sim | Sincroniza o inventário de repositórios do GitHub (o `atualizar-github` da CLI; veja [GITHUB-DATABASE.md](GITHUB-DATABASE.md)) |
| `criar_database` | write | sim | Cria um database numa página, com schema tipado |
| `importar_planilha` | write | sim | Importa `.xlsx`/`.csv` local para um database, com upsert por `Origem` (`arquivo:linha`) ou pela coluna `chave`; `dry_run` só simula |
| `anexar_arquivo` | write | sim | Sobe um arquivo local (até 20 MB; 5 MB no plano gratuito do Notion) e o anexa numa propriedade de arquivos |
| `mover_pagina` | write | sim | Prevê o que muda nas colunas, move a página e confere o novo pai; recusa perder valores sem `aceitar_perdas`; `dry_run` só mostra a previsão. Página que contém databases não se move por aqui |
| `mover_database` | write | sim | Move um database inteiro para outra página |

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

As ferramentas declaram anotações MCP. Nas 20 da tabela:

- **read** (`listar`, `buscar`, `conteudo`,
  `linhas`): `readOnlyHint=True`, `destructiveHint=False`,
  `openWorldHint=True`
- **create** (`criar`, `escrever`, `trocar_trecho`, `clonar_database`,
  `criar_database`, `importar_planilha`, `anexar_arquivo`):
  `readOnlyHint=False`, `destructiveHint=False`, `idempotentHint=False`,
  `openWorldHint=True`
- **update** (`mover`, `concluir`,
  `atualizar_pagina_projeto`, `atualizar_github`, `editar_bloco`,
  `mover_pagina`, `mover_database`):
  `readOnlyHint=False`, `destructiveHint=False`, `idempotentHint=True`,
  `openWorldHint=True`
- **delete** (`apagar_bloco`, `substituir_conteudo`): `readOnlyHint=False`,
  **`destructiveHint=True`**, `idempotentHint=True`, `openWorldHint=True` — o
  host deve sempre confirmar antes de executar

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

## Ferramentas da biblioteca (2026-10-20)

Além das 20 ferramentas de tarefas e conteúdo, o servidor expõe a biblioteca como cascas
finas sobre os mesmos serviços da CLI: `aparencia` (ícone e capa; imagem
local acima do limite sobe comprimida), `coletar_artigos`, `artigo_markdown`
(o campo `markdown` traz só o miolo, pronto para a `artigo_pdf`),
`traduzir` (OpenRouter, código e recuo inicial intactos), `artigo_pdf`,
`gerar_capa` e `importar_artigos` (rascunhos para um database, sem duplicar;
`dry_run` por padrão). Geração de PDF, capas e redução de imagens pedem o extra
`[biblioteca]` (markdown, pyyaml, pillow) e, no caso do PDF, Edge ou Chrome instalado.

## Views e Registro diário (2026-10-20)

Quatro ferramentas sobre os serviços `views` e `registro_diario`, as mesmas dos comandos
`ordenar-view` e `registro-diario` da CLI:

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

## Lote de tarefas (2026-10-21)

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
