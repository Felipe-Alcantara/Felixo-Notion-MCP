# 🗺️ PLANO — Roadmap e visão final do projeto

> **Como ler este plano:** a visão, a arquitetura e o "Estado atual" descrevem o código de
> hoje, num pacote único em `src/felixo_notion_mcp/`. As **fases e frentes marcadas com ✅
> são registro histórico**: os caminhos que elas citam (`src/notion_starter/`, `server/`,
> `cli/`) são os da época, e a tabela origem → destino de
> [ARQUITETURA.md](ARQUITETURA.md#-origem--destino) diz onde cada arquivo está agora. As
> próximas etapas do pacote único (paridade entre CLI e MCP, modo hospedado, distribuição)
> estão na [spec do monólito](superpowers/specs/2026-10-07-monolito-felixo-notion-mcp-design.md).

> **O que é este documento**: o plano de longo prazo do projeto — para onde ele caminha,
> como cada peça se encaixa e como fica no final. Cataloga o que já existe, as ideias
> levantadas e as fases previstas.
>
> **Documento vivo**: deve ser atualizado junto com [`README.md`](../README.md) e
> [`IA.md`](../IA.md) sempre que uma decisão ou fase mudar. Não é uma lista de tarefas
> fechada — o trabalho futuro está aberto a quem quiser contribuir.
>
> **Tom**: as fases abaixo são **próximos passos abertos à comunidade**, não obrigações
> internas. Cada uma pode ser pegada de forma independente.
>
> **Documentos irmãos** (em [`docs/`](README.md)): [MODELOS-DE-USO.md](MODELOS-DE-USO.md),
> [PORTABILIDADE.md](PORTABILIDADE.md), [SAAS.md](SAAS.md), [ESCALA.md](ESCALA.md),
> [OTIMIZACAO.md](OTIMIZACAO.md) e [IDEIAS-EXTRAS.md](IDEIAS-EXTRAS.md).

---

## 📋 Índice

- [🎯 Visão final — como o projeto fica no final](#-visão-final--como-o-projeto-fica-no-final)
- [🏛️ Arquitetura-alvo](#️-arquitetura-alvo)
- [✅ Estado atual — o que já está pronto](#-estado-atual--o-que-já-está-pronto)
- [🧭 Decisões fixadas](#-decisões-fixadas)
- [🚀 Roadmap em fases](#-roadmap-em-fases)
- [💡 Catálogo de ideias / brainstorm](#-catálogo-de-ideias--brainstorm)
- [🛡️ Princípios e guarda-corpos](#️-princípios-e-guarda-corpos)
- [📚 Glossário e projetos do ecossistema](#-glossário-e-projetos-do-ecossistema)

---

## 🎯 Visão final — como o projeto fica no final

No estado-alvo, **o Notion é o banco de dados**, um **front web próprio** é a interface,
e a **IA é o cérebro**. A pessoa lê e adiciona tarefas no todolist; a partir daí,
**agentes** pegam tarefas, executam o trabalho (código, artigos, roteiros, anotações,
estudos, pesquisas, resumos, ideias) e **registram o resultado de volta no Notion**.

O usuário não precisa operar os agentes na mão: ele **vê, lê e adiciona tarefas**, e os
agentes fazem e registram. Os modelos vêm de vários provedores via **OpenRouter**,
escolhidos por custo/objetivo.

### Exemplo concreto

```text
Tarefa:  Criar módulo em tal projeto
Tags:    GitHub, Programação
Fonte:   Página do Notion sobre aquele projeto — o que é, estado atual,
         como pode evoluir; a IA atualiza essa página enquanto trabalha
```

Cada projeto do GitHub vira uma **página no Notion** (explicando do que se trata, como
está e como pode evoluir) e um **tópico no todolist**. Conforme a IA trabalha, ela
atualiza essa página com o progresso.

### Separação de responsabilidades

A peça-chave da visão é **não concentrar tudo num lugar só**:

- **Este repositório** é a **camada de dados do Notion + tasklist + front web**.
- O **cérebro/orquestrador de agentes** é o projeto irmão
  **[Felixo-AI-Core](https://github.com/Felipe-Alcantara/Felixo-AI-Core)**.
- A conversa entre os dois acontece via **MCP** (Model Context Protocol): este projeto
  oferece ferramentas de Notion; o Felixo-AI-Core decide qual agente usa qual ferramenta.

---

## 🏛️ Arquitetura-alvo

```text
┌──────────────────────────────────────────────────────────────┐
│  Felixo-AI-Core (projeto irmão) — orquestra agentes, escolhe │
│  modelos via OpenRouter, mantém memória. Fala via MCP.       │
└───────────────┬──────────────────────────────────────────────┘
                │ MCP (camada de ferramentas "notion")
┌───────────────▼──────────────────────────────────────────────┐
│  src/felixo_notion_mcp/ (este repositório)                   │
│  Bordas finas sobre services/ (não reimplementam regra):     │
│   • api/http/      API REST em Django                        │
│   • api/cli/       CLI completa para IA (ler/editar/mover/…) │
│   • api/mcp/       ferramentas notion.*                      │
│  Miolo:                                                      │
│   • services/      casos de uso (tarefas, conteúdo…)         │
│   • domain/        regras puras (propriedades, tarefas…)     │
│   • integrations/  Notion, GitHub, OpenRouter                │
│   • repositories/  estado operacional em SQLite (jobs, locks)│
│   • core/          config, perfis, logging, exceções         │
│  front/: SPA React + Tailwind + Vite (consome a API REST)    │
└───────────────┬──────────────────────────────────────────────┘
                │ API do Notion
┌───────────────▼──────────────────────────────────────────────┐
│  Notion — a fonte da verdade do conteúdo (tarefas, páginas)  │
└──────────────────────────────────────────────────────────────┘
```

O detalhe das camadas e a direção das dependências estão em
[ARQUITETURA.md](ARQUITETURA.md). A biblioteca (cliente, helpers, schema, inventário,
tasklist) é a base das três bordas e continua importável sozinha, por
`from felixo_notion_mcp import …`. É o princípio "ferramenta antes da solução específica":
primeiro a ferramenta reutilizável, depois a aplicação concreta por cima.

---

## ✅ Estado atual — o que já está pronto

| Peça | Onde | O que faz |
|---|---|---|
| **`NotionClient`** | [`integrations/notion_client.py`](../src/felixo_notion_mcp/integrations/notion_client.py) | Cliente HTTP tipado: buscar, ler/criar/mover databases, consultar (paginação), criar/atualizar/mover/arquivar páginas, blocos e envio de arquivos |
| **Helpers de propriedade (escrita)** | [`domain/properties.py`](../src/felixo_notion_mcp/domain/properties.py) | Montam os payloads de `title`, `email`, `select`, `status`, `date`, `relation`… sem decorar o JSON do Notion |
| **Helpers de leitura** | [`domain/readers.py`](../src/felixo_notion_mcp/domain/readers.py) | Par de leitura: `ler_title/ler_select/ler_status/ler_date/ler_relation…` e `extrair_valores(pagina)` → mapa coluna→valor simples (Fase 0) |
| **Conteúdo (blocos)** | [`domain/content.py`](../src/felixo_notion_mcp/domain/content.py) | Markdown ↔ blocos do Notion: `markdown_para_blocos` e `blocos_para_markdown` |
| **`comparar_schema`** | [`domain/schema.py`](../src/felixo_notion_mcp/domain/schema.py) | Valida se um database tem as colunas/tipos esperados antes de escrever |
| **`construir_inventario` / `assinatura_perfil`** | [`services/inventory.py`](../src/felixo_notion_mcp/services/inventory.py) | Lógica pura: árvore do workspace, duplicatas, órfãos e assinatura de perfil (colunas + opções) para distinguir databases parecidos |
| **`TaskList` / `Tarefa` / `CamposTarefa`** | [`domain/tasks.py`](../src/felixo_notion_mcp/domain/tasks.py) | Camada de alto nível sobre um database de tarefas: listar/criar/editar/atualizar_status/concluir |
| **CLI, MCP e API REST** | [`api/`](../src/felixo_notion_mcp/api/) | As três bordas: `felixo-notion-mcp` e `notion-tasks` ([README](../README.md)), as ferramentas `notion.*` ([MCP.md](MCP.md)) e as rotas de [CONTRATOS.md](CONTRATOS.md) |
| **Menu de entrada** | [`start_app.py`](../start_app.py) | Porta de entrada única: Iniciar/Rodar, Mapear, Instalar/Setup, Configurar, Status |
| **Exemplos executáveis** | [`examples/`](../examples/) | `export_rows`, `check_schema`, `sync_from_csv`, `gerenciar_tarefas`, `listar_paginas`, `relatorios_do_git` |

O gate (lint, testes, build do front e CI) está em [QUALIDADE.md](QUALIDADE.md), e o que
está publicado, em [DISTRIBUICAO.md](DISTRIBUICAO.md).

---

## 🧭 Decisões fixadas

Decisões que orientam todo o roadmap (registradas para que o próximo a contribuir não
precise reler o histórico):

1. **Alcance** — uso pessoal (single-user, sem multiusuário ou autenticação complexa),
   porém **hospedado num servidor**, não só local. Inclui a capacidade de **analisar
   arquivos locais → enviar ao servidor → organizar no Notion**.
2. **Prioridade** — o primeiro "momento aha" é o **front web mostrando e editando as
   tarefas reais** do Notion.
3. **Papel da IA** — no estado final, **vários agentes** trabalham; a pessoa só lê e
   adiciona tarefas. Domínios além de programação: artigos, roteiros, anotações,
   estudos, pesquisas, resumos e ideias.
4. **Stack do servidor** — **Django + SQLite**, seguindo o padrão de qualidade adotado
   no projeto (Django como backend padrão; SQLite como banco inicial para sistemas
   locais/baixa concorrência).
5. **Orquestração de agentes** — **não** é reimplementada aqui. Integra-se ao
   [Felixo-AI-Core](https://github.com/Felipe-Alcantara/Felixo-AI-Core) via **MCP**:
   este projeto vira o backend de uma camada de ferramentas `notion`.
6. **Camada de IA** — **provedor plugável**, com dois mundos: **OpenRouter**
   (pague por uso) **e assinaturas** que a pessoa já paga (Codex, Claude Code Pro,
   Cursor; futuramente Gemini CLI e Copilot CLI). **Espelha/reaproveita** os padrões já
   validados no [Openia](https://github.com/Felipe-Alcantara/Openia) — que trata tanto a
   chave do OpenRouter quanto o modo assinatura — em vez de reinventar.

---

## 🚀 Roadmap em fases

Cada fase é independente e entregue em passos pequenos e rastreáveis (um módulo por vez,
com testes). As assinaturas abaixo são **esboços** para guiar a implementação, não
contratos finais.

### Fase 0 — Helpers de leitura ✅

> **Entregue** [2026-06-25] em [`readers.py`](https://github.com/Felipe-Alcantara/notion-starter/blob/main/src/notion_starter/readers.py),
> com testes puros em [`tests/test_readers.py`](https://github.com/Felipe-Alcantara/notion-starter/blob/main/tests/test_readers.py). O contrato está
> em [CONTRATOS.md](CONTRATOS.md) §5.

**Objetivo**: hoje há helpers de *escrita* de propriedade, mas ler valores de volta de
uma página ainda é manual. Esta fase fecha o par.

**Esboço** (em `properties.py` ou novo `readers.py`):

```python
ler_title(prop) -> str
ler_select(prop) -> str | None
ler_status(prop) -> str | None
ler_date(prop) -> str | None
ler_relation(prop) -> list[str]
extrair_valores(pagina) -> dict[str, Any]   # mapa nome_coluna → valor simples
```

**Reusar**: o padrão puro e testado de `tarefa_de_pagina` em
[`tasks.py`](https://github.com/Felipe-Alcantara/notion-starter/blob/main/src/notion_starter/tasks.py).

**Pronto quando**: leitura coberta por testes (sem rede) para cada tipo, espelhando os
helpers de escrita.

---

### Fase 1 — Robustez do cliente ✅

> **Entregue** [2026-06-25]: `NotionClient` com retry configurável e backoff
> exponencial para operações idempotentes, suporte a `Retry-After`, tratamento dos
> status transitórios documentados pelo Notion, cache defensivo de schema com TTL e
> invalidação explícita. Criações só repetem após 429/529; falhas ambíguas de rede
> ou 5xx não são retentadas para evitar duplicatas quando a resposta se perde.

**Objetivo**: tornar o `NotionClient` resistente a rate limit e falhas temporárias.

**Esboço**: parâmetros `max_retries` e `backoff_base` no construtor; tratamento de
HTTP 429 respeitando `Retry-After`; idempotência em escritas sujeitas a reprocessamento.

**Reusar**: o padrão de cliente resiliente (retry com backoff, tratamento de rate limit)
já documentado no guia de integração com API do GitHub do padrão de qualidade.

**Pronto quando**: testes simulam 409/429/5xx/529, falhas de rede, backoff, cache,
retry seguro de rate limit e proteção contra repetição ambígua de criação. ✅

---

### Fase 2 — Servidor Django + front web (o momento aha) ✅

> **Entregue** [2026-06-25]: esqueleto Django (`server/`) com config por ambiente,
> SQLite operacional e ação "Subir servidor" no menu (Infra — `e68a6db`); casos de uso
> e rotas REST (`GET/POST /api/tarefas`, `PATCH /api/tarefas/{id}`) com envelope de
> erro padronizado e 14 testes (Backend — `d60d428`); **front web** servido em `/`
> (templates/estáticos Django, JS vanilla consumindo a API REST, acessibilidade e
> 4 testes de integração — Agente 4, Onda 3).
>
> **Atualização [2026-06-26]:** a API REST e os casos de uso permanecem a base; o **front
> vanilla é substituído por uma SPA React + Tailwind + Vite** no Ciclo 2 (ver abaixo),
> alinhada ao design system do padrão de qualidade. O contrato das rotas evoluiu
> (campos `duracao`/`areas`, rota `GET /api/opcoes`) — ver [CONTRATOS.md](CONTRATOS.md).

**Objetivo**: abrir o navegador e ver/editar as tarefas reais do Notion num front
próprio.

**Estrutura** (por camadas, conforme o padrão): `api/` (rotas/serialização),
`services/` (casos de uso), `integrations/` (o `notion_starter`), `core/` (config,
logging, token). SQLite para estado operacional.

**Esboço de casos de uso** (`services/tarefas.py`, finos sobre a `TaskList`):

```python
listar_tarefas(status: str | None = None) -> list[Tarefa]
criar_tarefa(nome: str, status: str | None, prazo: str | None) -> Tarefa
mover_status(task_id: str, status: str) -> Tarefa
concluir_tarefa(task_id: str) -> Tarefa
```

**Esboço de rotas REST**:

```text
GET    /api/tarefas            lista (filtro opcional por status)
POST   /api/tarefas            cria
PATCH  /api/tarefas/{id}       move status / conclui
```

**Menu**: `start_app.py` ganha a ação "Subir servidor", mantendo o contrato de porta de
entrada única.

**Pronto quando**: o front lista e edita tarefas reais; casos de uso cobertos por testes
(Notion mockado); controllers/views finos.

---

### Fase 3 — Ingestão de arquivos locais → Notion ✅

> **Entregue** [2026-06-25] em `server/services/ingestao.py`: contrato `Fonte`,
> estratégias `FonteArquivos`/`FonteGitHub`, prévia textual limitada, caminhos relativos
> e criação/atualização idempotente pela propriedade `Origem`.

**Objetivo**: analisar arquivos locais, enviá-los ao servidor e organizá-los no Notion.

**Esboço** (`services/ingestao.py`): varre uma pasta, extrai metadados/resumo, cria ou
atualiza páginas. O **tipo de fonte** é um ponto de extensão (estratégia), para crescer
sem reescrever o núcleo:

```python
class Fonte(Protocol):
    def coletar(self) -> Iterable[ItemColetado]: ...

FonteArquivos(...)   # uma pasta local
FonteGitHub(...)     # repositórios (ver Fase 4)
```

**Pronto quando**: ao menos uma fonte funcionando ponta a ponta, com a parte pura
(montar o item a partir do arquivo) testada sem rede. ✅

---

### Fase 4 — Conector GitHub ✅

> **Entregue** [2026-06-25] em `server/integrations/github.py` e
> `server/services/sincronizar_github.py`: públicos/privados do próprio usuário,
> paginação/deduplicação, retry seletivo, rate limit, linguagens/README e sincronização
> idempotente de página + tarefa. Guia: [INTEGRACOES.md](INTEGRACOES.md).

**Objetivo**: cada repositório vira uma **página no Notion** (o que é, estado atual,
como pode evoluir) e um **tópico no todolist**.

**Esboço**:

```python
# integrations/github.py
listar_repos(usuario: str) -> list[RepoInfo]
detalhar_repo(repo: str) -> RepoInfo      # linguagens, README, tópicos…

# services/sincronizar_github.py
sincronizar(usuario: str) -> ResumoSync   # mapeia repo → página + tarefa
```

**Reusar**: o padrão reutilizável de integração com a API do GitHub do padrão de
qualidade (token, cliente resiliente, descoberta de repos públicos/privados,
enriquecimento, orquestração, tratamento de erro/rate limit) e os helpers de leitura da
Fase 0.

**Pronto quando**: um repositório de exemplo vira página + tarefa, com o mapeamento
testado. ✅

---

### Fase 5 — Camada de IA: OpenRouter **e assinaturas** (provedor plugável)

> **Entregue em parte:** o contrato `ProvedorIA`, o provedor e o catálogo do OpenRouter e o
> copiloto linguagem natural → tasklist existem (veja [IA-CAMADA.md](IA-CAMADA.md)). Do modo
> assinatura, só o Codex, na tradução. Falta expor o copiloto na CLI, no MCP ou no app.

**Objetivo**: a IA lê o estado, decide e atua — começando como copiloto, evoluindo para
autônoma com limites. A camada **não assume um único provedor**: suporta tanto
**pague-por-uso (OpenRouter)** quanto **assinaturas/ferramentas que a pessoa já paga**.

**Dois mundos de provedor:**

- **OpenRouter (pague por uso)** — multi-modelo, catálogo ao vivo com preço por modelo.
- **Assinaturas / CLIs com conta própria** — apontar para a conta da pessoa em vez de
  consumir tokens cobrados à parte. Alvos: **Codex** (OpenAI), **Claude Code Pro**
  (Anthropic), **Cursor**, e — futuramente — **Gemini CLI** (Google) e
  **Copilot CLI** (GitHub).

**Esboço** (interface `ProvedorIA` única, para trocar de provedor/modo num lugar só):

```python
class ProvedorIA(Protocol):
    def completar(self, prompt: str, modelo: str) -> str: ...

# Implementações: ProvedorOpenRouter(...) e ProvedorAssinatura(...)
listar_modelos() -> list[Modelo]   # OpenRouter: via /api/v1/models, cache local
```

Cada provedor/assinatura é registrado de forma declarativa (Open/Closed): adicionar
"Copilot CLI" ou "Gemini CLI" depois é registrar mais um, sem mexer no núcleo.

**Reusar / espelhar o [Openia](https://github.com/Felipe-Alcantara/Openia)**, que já
resolve **os dois mundos** (chave do OpenRouter *e* modo assinatura):

- **Catálogo de modelos** via `https://openrouter.ai/api/v1/models` (não exige chave
  para listar), com **cache de 24h** e ordenação por preço, escolha em dois passos
  (empresa → modelo) — referência: `openia/models.py`.
- **Chave fora do repositório** e **chaves nomeadas**, repassadas por variável de
  ambiente — referência: `openia/config.py`.
- **Modo assinatura** (rodar a ferramenta com o login da própria conta, sem OpenRouter)
  e **contrato declarativo em registry** (Open/Closed) com a flag de suporte a
  assinatura — referência: `openia/interfaces/base.py`.

Vale avaliar **depender do / extrair do Openia** em vez de duplicar. Detalhes de
economia em [OTIMIZACAO.md](OTIMIZACAO.md) e [SAAS.md](SAAS.md).

**Casos de uso**: linguagem natural → operações de tasklist; resumir/priorizar tarefas;
gerar rascunhos (artigos, roteiros, estudos, pesquisas).

**Guarda-corpos**: começa como **copiloto que sugere e a pessoa confirma**; só então
evolui para **autônomo com limites** (nunca apagar; só transições de status permitidas).
Os limites devem ficar registrados aqui e cobertos por teste.

**Pronto quando**: um caso de uso (ex.: "criar tarefa a partir de uma frase") funciona
com o provedor mockado em teste, e o modo confirmar-antes-de-escrever está garantido.

---

### Fase 6 — Integração com Felixo-AI-Core via MCP (o estado final)

> **Servidor e contrato MCP entregues** [2026-06-25]: este repositório publica
> `notion.list_tasks`, `notion.create_task`, `notion.move_status` e
> `notion.conclude_task` sobre os casos de uso de tarefas, com validação, erros
> sanitizados, anotações MCP e transportes `stdio`/Streamable HTTP.
> `notion.update_project_page` também está disponível sobre o caso de uso de projetos
> estabilizado na Fase 4. O catálogo do Felixo-AI-Core incorporou as cinco entradas
> no commit `75c8a12`, exigindo confirmação nas quatro operações de escrita. A conexão
> operacional de servidores MCP externos permanece uma evolução do cliente do host.

**Objetivo**: vários agentes trabalhando; a pessoa só lê e adiciona tarefas.

O [Felixo-AI-Core](https://github.com/Felipe-Alcantara/Felixo-AI-Core) já mantém um
**catálogo de ferramentas MCP em camadas** (`project`, `git`, `memory`, `summary`,
`terminal`…), cada ferramenta com `access` (read/write) e, quando escreve,
`requiresConfirmation`. Esta fase adiciona uma **camada `notion`** a esse catálogo, com
este projeto como backend:

```text
notion.list_tasks            (read)
notion.create_task           (write, requiresConfirmation)
notion.move_status           (write, requiresConfirmation)
notion.update_project_page   (write, requiresConfirmation)
```

Este repositório **não** orquestra agentes — fornece as ferramentas e o estado; o
Felixo-AI-Core decide quem faz o quê. O resultado é a visão final: agentes executam e
registram no Notion, e a pessoa só lê e adiciona tarefas.

**Pronto quando**: as ferramentas `notion` respondem pelo seam MCP e escritas pedem
confirmação, mantendo a fronteira entre os dois projetos.

---

## 🔄 Ciclo 2 — front rico, CLI para IA e multi-tabela

> As Fases 0–6 entregaram a base (cliente, robustez, API + front mínimo, ingestão, GitHub,
> IA e MCP). O **Ciclo 2** aprofunda a experiência sem descartar nada: o `notion_starter`,
> os `services` e a API continuam a fundação. As frentes abaixo são **independentes o
> bastante para andar em paralelo** (escopos de pasta distintos), lendo o mesmo contrato
> em [CONTRATOS.md](CONTRATOS.md). O detalhamento por agente está em [AGENTES.md](AGENTES.md).
>
> Tom: próximos passos abertos à comunidade — cada frente pode ser pegada de forma
> independente.
>
> **Estado [2026-06-26]**: Frente A concluída (`64aae8e`, `3ad9675`, `185d811`,
> `986ab46`, `3733f1d`); Frente B concluída (`bd35500`); Frente C concluída
> (`bed3ba2`); Frente D concluiu a higiene transversal inicial (`77be263`) e a revisão
> final de coordenação/qualidade após A/B/C.

### Frente A — Mapear as colunas que se usam de verdade (núcleo + API)

> **Status:** ✅ entregue no Ciclo 2.

O front e a CLI passam a refletir o **uso real**: o database principal preenche `Etapa`,
`Esforço` (status) e `Áreas da vida` (relation) em 100% das tarefas, enquanto
`Prazo`/`Prioridade`/`Projeto`/`Subitens` ficam vazios. Estende `Tarefa`/`CamposTarefa`
(`duracao`, `areas`), adiciona o **writer `properties.relation`** (já existe o reader), a
edição ampla no `PATCH /api/tarefas/{id}` e a rota `GET /api/opcoes`. Contrato em
[CONTRATOS.md](CONTRATOS.md) §1–2.

### Frente B — Front SPA React + Tailwind + Vite (design system)

> **Status:** ✅ entregue em `front/` no commit `bd35500`.

Substitui o front vanilla por uma SPA em `front/`, seguindo o **design system de front do
padrão de qualidade** (React 18 + Tailwind + Framer Motion + Vite). Várias **visualizações**
(grade / lista / kanban por status), **busca**, **filtros persistentes** (por status,
duração, área), ordenação e modais de criar/editar — espelhando os padrões de um dashboard
rico. Consome a API REST; sem regra de negócio no front.

### Frente C — CLI completa para IA

> **Status:** ✅ entregue no commit `bed3ba2`.

Uma CLI em `cli/` com **todas as funções** (listar, ler, criar, editar, mover, concluir,
mapear, escolher database), **borda fina sobre os mesmos `services`** que a API usa — para
uma IA local ou um script operar o todolist por linha de comando. A CLI e o **MCP**
(`server/mcp_server.py`) são duas cascas finas sobre `services/`: MCP para os agentes do
Felixo-AI-Core, CLI para uso direto/IA local — sem duplicar regra.

### Multi-tabela / multi-caso-de-uso

O todolist da home é o caso **principal hoje**, mas a arquitetura nasce pronta para outras
tabelas: `CamposTarefa` torna o mapeamento de colunas configurável e a seleção de database
já é genérica (`start_app.py` → grava `NOTION_DATABASE_ID`). Generalizar para qualquer
database arbitrário fica como ponto de extensão aberto à comunidade.

**Pronto quando**: o front mostra/edita etapa+esforço+área com múltiplas visualizações e
filtros; a CLI cobre todas as operações sobre os `services`; tudo coberto por testes (HTTP
mockado) e alinhado ao contrato. Em 2026-06-26, A/B/C fecharam e D concluiu a revisão
transversal final do ciclo.

---

## 💡 Catálogo de ideias / brainstorm

Ideias levantadas ao longo do projeto, abertas a quem quiser contribuir:

- **Mais tipos de propriedade do Notion** — ler `rollup` e `formula` em `readers`
  (`relation`, `people` e `files` já têm leitura e escrita).
- **Sincronização bidirecional real** — hoje os fluxos são, em geral, de mão única.
- **Comando "renomear o pacote"** — automatizar a adaptação para quem usa o projeto como
  template.
- **Mais receitas de fonte de dados no menu** — banco, API, planilha, plugáveis.
- **Domínios além de programação** — artigos, roteiros, anotações, estudos, pesquisas,
  resumos e ideias, tudo registrado no Notion.

---

## 🛡️ Princípios e guarda-corpos

Valem para todas as fases:

- **Módulos coesos** — cada parte com uma responsabilidade clara; nada de arquivo
  "faz-tudo".
- **Integrações isoladas** — o core não depende do formato cru de nenhum provedor.
- **Contratos estáveis** — mudança quebradora é explícita, documentada e justificada.
- **Segredos fora do repositório** — token via variável de ambiente / `.env` ignorado
  pelo git; nada de IDs, caminhos ou chaves hardcoded.
- **Testar comportamento crítico** — HTTP mockado (`responses`), sem token nem rede real.
- **Porta de entrada única** — todo programa rodável passa pelo `start_app.py`.
- **Documentação viva** — `README.md` e `IA.md` atualizados junto com as mudanças.
- **Entregas pequenas e rastreáveis** — Conventional Commits, um passo coeso por vez.

---

## 📚 Glossário e projetos do ecossistema

- **`felixo_notion_mcp`** — o pacote deste repositório; reúne a biblioteca, a CLI, o
  servidor MCP e o app.
- **`notion_starter`** — o nome da biblioteca antes do pacote único. O pacote
  `notion-starter` do PyPI ainda usa esse import (veja [DISTRIBUICAO.md](DISTRIBUICAO.md)).
- **`TaskList` / assinatura de perfil** — abstrações já prontas em
  [`domain/tasks.py`](../src/felixo_notion_mcp/domain/tasks.py) e
  [`services/inventory.py`](../src/felixo_notion_mcp/services/inventory.py).
- **OpenRouter** — gateway que dá acesso a vários modelos de IA; lista modelos em
  `https://openrouter.ai/api/v1/models`.
- **[Openia](https://github.com/Felipe-Alcantara/Openia)** — launcher de CLIs de IA
  sobre o OpenRouter (chaves nomeadas, catálogo de modelos, registro de interfaces).
  Fonte dos padrões da Fase 5.
- **[Felixo-AI-Core](https://github.com/Felipe-Alcantara/Felixo-AI-Core)** — aplicativo
  orquestrador de agentes com camada MCP. Consome as ferramentas `notion` da Fase 6.
- **MCP (Model Context Protocol)** — o contrato pelo qual o Felixo-AI-Core chama as
  ferramentas expostas por este projeto.
