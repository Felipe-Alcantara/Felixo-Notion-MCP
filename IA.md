# 🤖 IA.md — Contexto operacional do projeto

> **O que é**: Memória técnica do projeto para retomada de contexto por IA ou por
> um novo mantenedor, sem precisar reler todo o código ou o histórico de conversa.
> Baseado no template de contexto do Felixo System Design.

> ⚠️ **NOTA DE ESTRUTURA (2026-07-02)**: o monorepo descrito neste documento foi
> separado em módulos. Os caminhos citados abaixo (`src/`, `cli/`, `server/`,
> `front/`) hoje vivem em repositórios próprios — veja o mapa de roteamento no
> **`AGENTS.md`** deste hub, que é o guia operacional atual. Este arquivo permanece
> como **histórico de decisões** (as decisões continuam válidas; só os caminhos
> mudaram): `src/notion_starter` → repo `notion-starter`; `cli/` + `core/` +
> `integrations/` + `services/` → repo `notion-tasks-cli`; `server/` + `front/` +
> `start_app.py` → repo `notion-workspace-app`.

> ⚠️ **NOTA DE ESTRUTURA (2026-10-07)**: a separação acima foi desfeita. Os três
> módulos voltaram para este repositório como um **pacote único**,
> `felixo-notion-mcp` (import `felixo_notion_mcp`), organizado em camadas em
> `src/felixo_notion_mcp/`. Quando uma entrada datada abaixo citar `notion_starter`,
> `cli/`, `server/` ou `modules/`, o caminho de hoje está na tabela origem → destino
> de [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md). O registro completo da mudança é a
> entrada "Etapa 1 do monolito", no fim deste arquivo.

---

## 📊 ESTADO ATUAL (RESUMO VIVO)

<!--
  EXCEÇÃO à regra append-only: esta seção é um RESUMO reescrevível.
  Ela responde "onde o projeto está AGORA" em poucas linhas. Reescreva-a
  livremente a cada mudança de estado — o histórico detalhado continua
  protegido nas seções datadas abaixo e nos archives.
-->

Última atualização: [2026-10-26] — fase, gate, distribuição, segurança do app local,
instalação do `notion-tasks` dos agentes e próximos passos; dependências, ferramentas
aposentadas e roteamento são de 2026-10-19 e 2026-10-07 e não foram reconferidos.

- **Fase**: etapa 1 do monolito concluída e no `main` (PR #4, mesclado em 2026-10-08). O hub e
  os três módulos (`notion-starter`, `notion-tasks-cli`,
  `notion-workspace-app`) viraram um pacote só, `felixo-notion-mcp` `0.6.0.dev0`, em
  camadas `domain`, `services`, `repositories`, `integrations`, `api` e `core`. Não há
  mais `modules/`: o código vive em `src/felixo_notion_mcp/`. As etapas 2 a 4 (paridade
  MCP, modo hospedado, migração dos consumidores e distribuição) seguem a spec de
  `docs/superpowers/specs/2026-10-07-monolito-felixo-notion-mcp-design.md` (o andamento
  delas não foi reconferido em 2026-10-26).
- **Gate**: `uv sync --locked --all-extras`, `uv run ruff check .` e
  `uv run python -m pytest` (2036 passed, 4 skipped em 2026-10-26), mais
  `uv run python -m scripts.qualidade.verificar_links` quando a mudança toca Markdown; no
  `front/`, `npm run lint` e `npm run build`. A CI roda em Ubuntu, Windows e macOS com
  Python 3.11 a 3.13 (o 3.10 saiu em 2026-10-21), a conferência de links, `pip-audit` em
  três passos e `npm audit`. Nenhum check exige token real.
- **Dependências** (2026-10-19): SDK `mcp` 2.x (`mcp>=2.3,<3`, `MCPServer`), ruff 0.17 e
  lock Python e `front/` atualizados dentro das faixas. Os majors do `front/` (React 19,
  framer-motion 14) ficaram para depois. Nesta máquina, desde 2026-10-26, o `notion-tasks` dos
  agentes roda de um clone fixo do `main` num venv próprio (o `mcp` 2.3.0 fica só lá), não do
  checkout de trabalho; receber correção é `git pull --ff-only` nesse clone (entrada desse dia
  e `AGENTS.md`). Detalhes do `mcp` 2.x na entrada datada de 2026-10-19.
- **Ferramentas aposentadas**: `bootstrap.py`, `check-dev.py`, `sync.py` e `SYNC.md`
  saíram. A pergunta do `check-dev.py` ("o código que roda é o que eu edito?") virou
  `felixo-notion-mcp doctor` e a linha de origem do Status do `start_app.py`; os dois
  só informam, não avisam como o `check-dev.py` fazia.
- **Roteamento de agentes**: `AGENTS.md` e `CLAUDE.md` roteiam por camada
  (`src/felixo_notion_mcp/<camada>/<arquivo>`). O mapa de camadas e a tabela origem →
  destino estão em `docs/ARQUITETURA.md`.
- **Distribuição**: os pacotes publicados continuam `notion-automacoes` `0.5.0`,
  `notion-starter` e `notion-workspace-app`, e os binários continuam
  `notion-automacoes-<alvo>`; nada disso muda até a etapa 4. O auto-update e o rollback
  dos binários foram validados em Linux, macOS (Intel e Apple Silicon) e Windows (entrada de
  2026-10-21); nada foi validado com binário assinado.
- **Segurança do app web local** (2026-10-26): escuta por padrão em `127.0.0.1`, aceita só
  hosts locais (também em debug), exige `Content-Type: application/json` nas rotas que
  escrevem e não tem login nem limite de requisições, por ser de uma pessoa na própria
  máquina. A decisão e a medição estão na entrada datada de 2026-10-26.
- **Histórico**: registros de junho/2026 (era monorepo) arquivados em
  [`docs/ia-archive/IA-ARCHIVE-2026-06.md`](docs/ia-archive/IA-ARCHIVE-2026-06.md); os
  `IA.md` dos três módulos, na íntegra, em
  [`docs/ia-archive/`](docs/ia-archive/) (`IA-notion-starter.md`,
  `IA-notion-tasks-cli.md`, `IA-notion-workspace-app.md`).
- **Estado legal**: o pacote e o repositório identificam `Felipe Alcantara` como
  titular; colaboradores não alteram essa titularidade.
- **Próximos passos**: seguir as etapas 2 a 4 da spec. As pendências pontuais estão como
  tasks no Notion, inclusive a compactação deste arquivo para `docs/ia-archive/` (passa de
  1900 linhas) e o que a auditoria de 2026-10-26 deixou de fora. Melhorias de produto
  continuam abertas à comunidade.

[2026-08-21] O setup do hub passou a instalar `notion-starter` antes de
`notion-tasks-cli`, ambos em modo editável a partir de `modules/`. Isso evita
que o executável global use uma cópia antiga em `site-packages` e mantém a CLI
alinhada ao working copy preparado pelo `bootstrap.py`. O README documenta o
fluxo multiplataforma e o gate foi validado com 352 testes do starter e 168 da
CLI, além do `ruff` da CLI.

[2026-07-18] Registros de junho/2026 (era monorepo) movidos na íntegra para
`docs/ia-archive/IA-ARCHIVE-2026-06.md` (compactação sem perda do template).

---

## 🎯 OBJETIVO DO PROJETO

[2026-06-24] `notion-starter-boilerplate` é um boilerplate/template open source para
iniciar projetos sobre a API do Notion. Traz um cliente Python tipado, helpers de
propriedade, validação de schema e exceções claras como base pronta para clonar e
adaptar. Independente de framework, uma única dependência de runtime (`requests`).
Público: desenvolvedores que vão começar uma integração com o Notion.
Distribuição: como TEMPLATE (clone/"Use this template" e renomeie), não como pacote
PyPI fechado. O `pyproject.toml` segue funcional para `pip install -e` local.

[2026-06-29] O repositório público `Automa-es-do-Notion` passou a ser documentado como
aplicação local de automações para Notion, GitHub e IA, não como template genérico.
O core `notion_starter` continua sendo a base importável, mas README, metadados do
`pyproject.toml`, CONTRIBUTING e `start_app.py` agora descrevem o produto real.

---

## 🏁 METAS & MILESTONES

_Registros de junho/2026 no [archive](docs/ia-archive/IA-ARCHIVE-2026-06.md)._

---

## 🛠️ STACK & DEPENDÊNCIAS

_Registros de junho/2026 no [archive](docs/ia-archive/IA-ARCHIVE-2026-06.md).
Stack atual do hub: Python 3.10+ (scripts de workspace, sem dependência de
runtime além de `requests`/`pytest` para dev); código e dependências reais nos
módulos._

---

## 📐 DECISÕES DE ARQUITETURA

_Registros de junho/2026 no [archive](docs/ia-archive/IA-ARCHIVE-2026-06.md).
As decisões continuam válidas — só os caminhos mudaram para os módulos (ver
nota de estrutura no topo)._

---

## 🎨 DECISÕES DE DESIGN & CONVENÇÕES

_Registros de junho/2026 no [archive](docs/ia-archive/IA-ARCHIVE-2026-06.md).
Convenções vigentes resumidas no `AGENTS.md` (português, Conventional Commits,
fronteiras de camada)._

---

## 🧪 TESTES IMPORTANTES

_Registros de junho/2026 no [archive](docs/ia-archive/IA-ARCHIVE-2026-06.md).
As suítes vivem nos módulos; o gate do hub é `check-dev.py`._

---

## 🐛 BUGS & FIXES RELEVANTES

_Registros de junho/2026 no [archive](docs/ia-archive/IA-ARCHIVE-2026-06.md)._

---

## 🔗 INTEGRAÇÕES & SERVIÇOS EXTERNOS

_Registros de junho/2026 no [archive](docs/ia-archive/IA-ARCHIVE-2026-06.md).
Integrações (Notion, OpenRouter, GitHub, MCP) configuradas nos módulos; nenhum
segredo versionado._

---

## 📝 NOTAS GERAIS

_Registros de junho/2026 no [archive](docs/ia-archive/IA-ARCHIVE-2026-06.md)._

---

## 🧠 RESUMOS DE DECISÃO

_Resumos de junho/2026 no [archive](docs/ia-archive/IA-ARCHIVE-2026-06.md).
Abaixo, os registros da era hub (julho/2026 em diante)._

[2026-07-06] CONTEXTO: Rodada de padronização do hub segundo o Felixo System Design
("Padrão de qualidade"). O hub tinha diretórios fantasma remanescentes da divisão do
monorepo (`cli/`, `server/`, `src/`, `tests/` contendo apenas `__pycache__`), caches de
tooling (`.pytest_cache/`, `.ruff_cache/`) e o `operacional.sqlite3` (estado do app antigo,
gitignorado) na raiz — ruído que não pertence a um repositório que é só documentação e
roteamento. O README já era forte, mas faltavam seções obrigatórias do padrão de README.
DECISÃO: (1) remover o resíduo local do monorepo, deixando na raiz apenas docs + roteamento
+ ferramentas de bootstrap (`bootstrap.py`, `sync.py`, `check-dev.py`); (2) completar o
README com as seções ⭐ obrigatórias que faltavam — Índice, Estrutura do Projeto (árvore do
hub), Autor e o rodapé de Contribuições + CTA — e padronizar o header (badges
`for-the-badge`, descrição em negrito, links rápidos). Não alterei a titularidade do
`LICENSE` (copyright "André Gustavo" difere do autor Git "Felipe Martin"): mudança de
titularidade de licença é decisão do dono, fica registrada aqui como pendência a confirmar.
VALIDAÇÃO: âncoras do Índice conferidas contra os cabeçalhos `##` do README; `git status`
antes da limpeza estava limpo (o resíduo era não rastreado/ignorado, então a remoção não
afeta o histórico versionado). Nenhum código foi tocado — funcionalidade continua vivendo
nos módulos, conforme AGENTS.md.

[2026-07-06b] CONTEXTO: Ergonomia de desenvolvimento dos módulos (task "verificar se está
fácil tanto para uso quanto para desenvolvimento"). Observado que os módulos estavam
clonados em DOIS lugares — em `modules/` (cópia feita pelo bootstrap dentro do hub) e na
pasta acima (`../notion-starter`, `../notion-tasks-cli`, `../notion-workspace-app`), mesmos
remotes e commits. O `bootstrap.py` antigo sempre criava a cópia dentro do hub, ignorando o
clone que já existia, gerando duplicação e ambiguidade sobre "onde eu desenvolvo".
DECISÃO: `bootstrap.py` passa a reusar o clone existente. Ordem de preferência por módulo:
(1) já preparado em `modules/<nome>` → `git pull --ff-only`; (2) já clonado em `../<nome>` →
cria um LINK em `modules/<nome>` apontando para lá (junction no Windows via `mklink /J`, que
não exige admin; symlink no POSIX), reusando o mesmo working copy; (3) não existe →
`git clone` do GitHub. `modules/<nome>` segue sendo o caminho canônico de dev, então
check-dev.py e todo o roteamento do AGENTS.md continuam válidos sem mudança — o `.git` é
resolvido através do link. Escolhi o link (em vez de "só usar ../<nome>") para não quebrar
nada que já aponta para `modules/`.
VALIDAÇÃO: removido `modules/`, rodado `python bootstrap.py` → detectou os três clones em
`../` e criou junctions (confirmado por `os.path.realpath('modules/notion-starter')` →
`...\Github\notion-starter`); `git pull --ff-only` rodou dentro de cada link ("Already up to
date"); `python check-dev.py` reporta os três `[OK]` (o `.git` é encontrado através da
junction). Docs vivas atualizadas no mesmo passo: README (seção "Primeiro passo") e AGENTS.md
(pré-requisito bootstrap).

[2026-07-06c] CONTEXTO: Lote de tarefas de uso/dev vindas de agentes que operavam o Notion:
(1) "resolver as propriedades" — ao editar uma página que é linha de database, os agentes só
mexiam no conteúdo (blocos), nunca nas propriedades, a menos que explicitados; (4) proposta de
um comando "editar-linha" no notion-tasks-cli (o CLI cobria conteúdo e tarefas, mas não editava
propriedades de linhas genéricas, forçando ir à API crua com o token do hub); (3) tornar o
append de conteúdo seguro (preservar o existente, respeitar limites, verificar pós-PATCH).
DECISÃO: as tarefas 1 e 4 têm a mesma raiz — faltava um caminho de propriedades para linha
genérica. Adicionado `NotionClient.obter_pagina` no notion-starter (GET /pages/{id} já traz o
`type` de cada coluna) e o comando `editar-linha <page_id> --set "Nome=valor"` no
notion-tasks-cli (`services/propriedades.py`), que infere o tipo da própria página, converte o
valor (title, rich_text, number, checkbox, select, status, multi_select, relation, people, date
com intervalo "inicio..fim", email, phone, url), limpa com valor vazio e recusa tipos calculados.
O `--help`/guia passou a recomendar "comece pelas propriedades, depois o conteúdo" — atacando a
raiz da tarefa 1 (agora há caminho e ele é o recomendado). Tarefa 3: `escrever_conteudo` passou a
anexar em lotes de 100 (limite do Notion por requisição; o limite de 2000 chars/rich_text já era
tratado por `content.py` na lib) e a confirmar, pela resposta da API, que todos os blocos foram
criados (erro em escrita parcial); o append sempre entra ao final, preservando o existente. A
correção de conteudo.py foi espelhada em notion-workspace-app/server (camada services duplicada).
VALIDAÇÃO: notion-starter 21/21 testes; notion-tasks-cli 72/72 (incl. novos test_services_
propriedades e test_services_conteudo, e casos de editar-linha no test_cli); notion-workspace-app
test_services_conteudo 12/12 (novo teste de lotes via callback do `responses`). Smoke test:
`python -m cli editar-linha --help` e `guia` mostram o comando e a nova dica. Os três repos foram
commitados e publicados no main. PENDÊNCIA de runtime: o notion_starter instalado (site-packages,
via git+https) ainda não tem `obter_pagina` — é preciso reinstalar a dependência para o
`editar-linha` funcionar em execução real (os testes usam doubles e não dependem disso).

[2026-07-06d] CONTEXTO: Ao atualizar o relatório diário no Notion (database "Relatórios
diários"), caí exatamente no vício da tarefa 1: atualizei o CONTEÚDO (blocos, via `escrever`)
e esqueci as PROPRIEDADES (colunas rich_text "O que fiz", "Resumo", "Próximos passos"). O
usuário apontou. Além disso pediu que a PRÓPRIA ferramenta recomende, de forma explícita,
mexer nas propriedades primeiro e no conteúdo depois.
DECISÃO: (1) Atualizei as propriedades preservando o conteúdo original — peguei os objetos
rich_text originais de cada coluna e anexei um item novo ao final (respeitando o teto de 2000
unidades por item), via `atualizar_pagina`; isso é exatamente o comportamento que a tarefa 3
descrevia para rich_text. (2) Reforcei o guia do CLI: novo campo estrutural
`fluxo_recomendado` (guia --json e humano) com a REGRA "propriedades primeiro (editar-linha),
conteúdo depois (escrever)", e os `--help` de `editar-linha` e `escrever` passaram a apontar a
ordem. Commit `feat` no notion-tasks-cli (add8e33), com teste garantindo a ordem no guia.
LIMITAÇÃO REGISTRADA (próximo passo): o comando `editar-linha` faz FULL-REPLACE do valor e o
builder `properties.rich_text` cria um único item — ou seja, não fatia texto >2000 nem anexa
preservando o existente. Para colunas rich_text longas (como as do relatório) hoje é preciso ir
via `atualizar_pagina` montando o array. Ideia: dar ao `editar-linha` um modo "append" e fazer
o builder de rich_text fatiar em ≤2000 como o `content.py` já faz para blocos.
VALIDAÇÃO: notion-tasks-cli 74/74 testes; guia humano mostra o fluxo em destaque; relatório
06/07 conferido via API — "O que fiz" (6932 chars, 5 itens: 4 originais + 1 novo), "Resumo"
(2064, 2 itens) e "Próximos passos" (1355, 2 itens) com o texto original íntegro no início e a
seção Automações do Notion ao final; Status/Área/Data mantidos.

[2026-07-06e] CONTEXTO: Fechar a lacuna registrada em [2026-07-06d]: o `editar-linha` fazia
full-replace e não fatiava rich_text >2000, então atualizar propriedades longas (como as do
relatório) exigia montar o array via API na mão. Pedido: deixar tudo preparado para uso da
forma mais otimizada, seguindo o padrão.
DECISÃO: (1) Na lib (notion-starter): centralizei a fatia UTF-16 em `utils.fatiar_utf16` e o
teto em `constants.MAX_RICH_TEXT` (antes privados em content.py — agora reusados sem duplicar,
content.py passou a importá-los), e os builders `properties.title`/`rich_text` passaram a
fatiar texto >2000 em vários itens que o Notion concatena. Texto curto segue gerando 1 item
(compatível). (2) No CLI (notion-tasks-cli): `editar-linha` ganhou `--append "Nome=texto"`, que
acrescenta ao final de colunas de texto preservando os itens rich_text originais (lê via
obter_pagina, limpa os itens para forma gravável, junta o texto novo fatiado, num único PATCH);
`--set` segue substituindo. Valida conflito set+append na mesma coluna e append em coluna não
textual. O append NÃO apara espaços (preserva o separador \n\n), diferente do --set.
(3) Dev: instalei o notion-starter em modo EDITÁVEL apontando para o clone local (via o junction
de modules/), então mudanças na lib valem na hora para o CLI, sem reinstalar do git a cada vez —
o setup de desenvolvimento mais otimizado, alinhado ao fluxo de junctions do bootstrap.
VALIDAÇÃO: notion-starter 171/171 (novos testes de fatia: 4500 chars→[2000,2000,500], emoji
conta 2 unidades UTF-16, vazio→1 item); notion-tasks-cli 79/79 (append preserva original,
fatia em 2000, erro em coluna não-texto, erro set+append na mesma coluna, set+append juntos em
colunas diferentes). End-to-end real na Notion: `editar-linha <relatório> --append "Resumo="`
(no-op) reenviou os itens originais e o Resumo continuou com 2 itens/2064 chars — preservação
confirmada sem poluir. Commits e push: notion-starter (d278d3d), notion-tasks-cli (ad2e52a).

[2026-07-06f] CONTEXTO: Fechamento da rodada — garantir que git, docs e a database (relatório
no Notion) reflitam tudo, seguindo o padrão de qualidade.
DECISÃO: (1) Git: os quatro repositórios (hub + três módulos) já estavam commitados (Conventional
Commits, docs no mesmo passo) e sincronizados com o origin/main — confirmado por fetch, sem
ahead/behind. (2) Docs vivas atualizadas: hub AGENTS.md (roteamento MODO USO ganhou `editar-linha`
com a ordem propriedades→conteúdo; MODO DEV ganhou linhas para `obter_pagina`/`atualizar_pagina`
e `services/propriedades.py`), hub README (comandos e tabela de roteamento com editar-linha e
obter_pagina), e notion-starter README/AGENTS (obter_pagina, builders de propriedade que fatiam
>2000, `utils.fatiar_utf16`). (3) Database: o relatório de 06/07 foi atualizado com o trabalho
mais recente usando a PRÓPRIA CLI — `escrever` para o conteúdo e `editar-linha --append` para as
colunas "O que fiz", "Resumo" e "Próximos passos" (dogfooding do modo append), preservando o
conteúdo original.
VALIDAÇÃO: relatório conferido via API — "O que fiz" 6 itens/7311 chars, "Resumo" 3/2387,
"Próximos passos" 3/1510, todos com o texto original íntegro no início e a atualização ao final.
Commits/push: notion-starter docs (81ecb75); hub (docs de roteamento) neste passo.

[2026-07-07] CONTEXTO: Task do Notion "Colocar um módulo de github para notion" (Prioridade
Hiperfoco/Urgente) pedia um módulo que importasse repositórios do GitHub para uma database do
Notion e fosse fácil de atualizar. Investigação mostrou que a FUNCIONALIDADE JÁ EXISTIA madura no
`notion-tasks-cli` (`services/inventario_github.py` + `integrations/github.py`, exposta pelo
comando `atualizar-github`): upsert por URL, ~20 propriedades ricas, README em subpágina com
detecção de mudança por hash. O trabalho real foi documentar/expor e estender, não recriar.
DECISÃO: (1) Documentar/expor — novo guia `docs/GITHUB-DATABASE.md` (uso, rotina, FAQ), linkado no
README e no AGENTS (a tabela MODO USO não citava `atualizar-github`; agora cita). (2) Estender — o
serviço e o CLI ganharam `ignorar_arquivados`/`--sem-arquivados` para manter a database só com
repositórios ativos; filtro aplicado no ponto compartilhado `_coletar_repos` (vale para
`exportar_repos` e `atualizar_repos`), com testes de serviço e de CLI. (3) Qualidade do hub
(Felixo): o hub ganhou `start_app.py` — menu interativo obrigatório (contrato #11) que instala a
CLI, sincroniza módulos, configura o `.env` e opera o Notion; documentado no README como forma
principal de rodar. `docs/QUALIDADE.md` estava desatualizado (descrevia o gate do antigo monorepo:
`scripts/quality_check.py`, `front/`, npm, `CONTRIBUTING.md` — nada disso existe no hub); reescrito
para a realidade do hub (gate = `check-dev.py`/`start_app.py`; gate de código = `pytest` por módulo).
VALIDAÇÃO: suíte do `notion-tasks-cli` verde (82 passed); `--sem-arquivados` aparece no `--help` e é
propagado ao serviço (teste de CLI); `start_app.py` valida sintaxe, helpers e renderiza o Status.
Commit/push do código vai no repo do módulo (`notion-tasks-cli`), não no hub.

[2026-07-07b] CONTEXTO: Pedido de portar as funções de coleta/análise do app React
`Felipe-Alcantara/Git-Hub-Repositories` para o Notion — "principalmente importar vários perfis de uma
vez, verificando duplicatas". INVESTIGAÇÃO: a função destacada JÁ existia no ecossistema
(`atualizar-github --contas a,b,c`: multi-conta, dedup por URL/upsert, privados do usuário
autenticado, resiliente por conta). Cruzando o app com o módulo, faltavam de fato duas coisas: (1)
aceitar URL de perfil/`@handle` (o app tem `extractUsername`); (2) sync incremental por data
(`updated_at`) que o app usa para pular repos sem mudança e reportar novos/atualizados/pulados.
DECISÃO — ONDE MORAR (seguindo o padrão de qualidade #9, evitar duplicação): `integrations/github.py`
era byte-idêntico nos dois repos (`notion-tasks-cli` e `notion-workspace-app/server`) e
`inventario_github.py` só divergia pela minha edição `--sem-arquivados` de [2026-07-07] que eu tinha
esquecido de espelhar (drift proibido pelo AGENTS). Consolidar a camada no `notion-starter` é o
passo de roadmap, mas é refactor grande/arriscado (imports de 3 repos + Django/MCP) —
desproporcional. Escolhi: escrever a lógica nova como FUNÇÕES PURAS reutilizáveis no ponto DRY que
cobre todos os callers, e manter as duas cópias byte-idênticas (política vigente), corrigindo o
drift. IMPLEMENTAÇÃO: (a) `extrair_login(texto)` em `integrations/github.py`, chamada por
`_validar_usuario` — logo TODO caller (CLI, serviço, app/MCP) passa a aceitar URL/@handle/nome sem
mudar; (b) `apenas_mudancas` em `atualizar_repos` + helpers puros `_parse_data` (tolera `Z` e
`+00:00`) e `_repo_mudou_desde_pagina` (compara `updated_at` do GitHub com a coluna "Atualizado em"
gravada; na dúvida atualiza), novo contador `paginas_puladas`; (c) flags CLI `--apenas-mudancas` (a
`--sem-arquivados` já existia) e o resumo humano/JSON ganhou `pulados`. Aplicado nos DOIS repos
(cópias idênticas de novo); testes espelhados nas suítes de cada um (o app tinha suíte bem mais
rica). Expor as flags no MCP/REST do workspace-app fica como dívida anotada.
VALIDAÇÃO: `notion-tasks-cli` 96 passed; `notion-workspace-app` 66 passed nos testes de
github/inventário (as 3 falhas restantes são as pré-existentes conhecidas do Windows —
`test_start_app`×2, `test_services_ingestao`×1). Ruff sem erros novos (só o `I001` pré-existente em
`inventario_github.py`, idêntico nos dois repos). `github.py` e `inventario_github.py` confirmados
byte-idênticos entre os repos após a mudança.

[2026-07-07c] CONTEXTO: Fechamento da dívida anotada em [2026-07-07b]: versionar melhor o
`notion-tasks-cli`, expor as flags novas no MCP/REST do `notion-workspace-app` e reduzir duplicação
entre CLI e app. Havia uma tensão de arquitetura: o hub fala em consolidar `integrations/services`
no `notion-starter`, mas o AGENTS local do `notion-starter` proíbe regra de negócio de produto
nessa biblioteca base.
DECISÃO: consolidar agora apenas os ADAPTADORES puros e reutilizáveis (`GitHubClient`/`RepoInfo` e
OpenRouter) no `notion-starter`, mantendo os imports públicos antigos como shims compatíveis em
`notion-tasks-cli/integrations/*` e `notion-workspace-app/server/integrations/*`. Os `services/*`
continuam nos consumidores por enquanto, porque carregam regra de negócio de produto e movê-los
para a lib base violaria a fronteira local; a próxima consolidação deve ser desenhada como pacote
compartilhado ou como camada explicitamente aceita no `notion-starter`, não como despejo automático.
O `notion-tasks-cli` foi bumpado para `0.1.1`; o `notion-starter` também para `0.1.1` por expor
novos módulos públicos. O workspace-app ganhou `POST /api/github/atualizar` e a ferramenta MCP
`notion.update_github_inventory`, ambas com `sem_readme`, `sem_arquivados` e `apenas_mudancas`,
delegando finas para `services.inventario_github.atualizar_repos`.
VALIDAÇÃO: `notion-starter` 171/171; `notion-tasks-cli` 96/96; `notion-workspace-app`
269/272, restando só as três falhas Windows já documentadas no AGENTS (`test_services_ingestao`
encoding cp1252 e `test_start_app`×2 normalização de paths POSIX em Windows). Testes focados das
novas bordas passaram: `tests/test_api_tarefas.py` + `tests/test_mcp_server.py` = 63/63, e
`tests/test_integrations_openrouter.py` = 15/15 após ajustar o shim para preservar monkeypatch do
cache.

[2026-07-07d] CONTEXTO: Fechamento da dívida restante de [2026-07-07c]. Depois de expor as flags
no REST/MCP e consolidar adaptadores, ainda restava a duplicação de `services/*` entre
`notion-tasks-cli` e `notion-workspace-app/server`. O usuário pediu resolver de vez e atualizar a
nota do relatório.
DECISÃO: mover os 10 serviços byte-idênticos para `notion-starter/src/notion_starter/services/`
(`clonagem`, `conteudo`, `exploracao`, `ia`, `ingestao`, `inventario_github`, `normalizacao`,
`projetos`, `sincronizar_github`, `tarefas`) e transformar os arquivos correspondentes nos dois
consumidores em shims de compatibilidade. `services/propriedades.py` permanece no CLI porque não
é duplicado e representa funcionalidade específica da borda CLI. `integrations/notion.py` também
permanece em cada consumidor: é a fábrica de configuração/ambiente, não regra compartilhada. O
`notion-starter` foi bumpado para `0.1.2`; o `notion-tasks-cli` também para `0.1.2` para distinguir
a build com shims. AGENTS/README dos quatro repos foram atualizados para remover a regra antiga
de "aplique bugfix nos dois" e apontar a implementação real para `notion_starter.services`.
VALIDAÇÃO: `notion-starter` 171/171; `notion-tasks-cli` 96/96; `notion-workspace-app` 269/272,
restando somente as três falhas Windows já documentadas (`test_services_ingestao` e
`test_start_app`×2). Falha intermediária por mojibake foi corrigida restaurando os serviços do
Git com leitura/escrita UTF-8 explícita antes dos testes finais.

[2026-07-07e] CONTEXTO: Pedido de transformar a exportação one-off de relatórios diários do
Notion para DOCX em módulo padronizado. A nota da task exigia: sem token hardcoded, sem paths/IDs
fixos, unificar propriedades + corpo sem `props.json`, preferir Python, testes e documentação.
DECISÃO: a regra de negócio ficou em `notion-starter/src/notion_starter/services/relatorios_docx.py`
porque já é a camada compartilhada consolidada; o `notion-tasks-cli` ganhou apenas a borda fina
`exportar-docx`. O serviço consulta o database por período (`Data` por padrão), lê blocos
recursivamente como Markdown, renderiza um DOCX por relatório com capa, sumário manual, tabela de
propriedades, seções de destaque (Resumo/Bloqueios/Próximos passos) e relatório completo. A
dependência escolhida foi `python-docx` por coesão com o ecossistema Python. O CLI aceita
`--database` ou `NOTION_REPORTS_DATABASE_ID` (fallback `NOTION_DATABASE_ID`), `--de`, `--ate`,
`--saida` e `--campo-data`. `notion-starter` e `notion-tasks-cli` foram bumpados para `0.1.3`.
VALIDAÇÃO: testes focados criados para o serviço (`test_services_relatorios_docx.py`) e para a CLI
(`test_cli_notion_tasks.py -k exportar_docx`). Renderização visual DOCX via LibreOffice não foi
possível no ambiente local porque `soffice` não está instalado; a validação estrutural abre o
arquivo com `python-docx` e verifica propriedades/corpo/tabelas.

[2026-07-08] CONTEXTO: Pedido de colocar todos os repositórios do ecossistema no padrão de
qualidade (Felixo System Design). A separação do monorepo deixou os módulos sem os artefatos
obrigatórios que viviam na raiz: CONTRIBUTING, IA.md, CI, `.env.example` (starter) e menu de
entrada (CLI). O workspace-app ainda carregava 13 erros de ruff pós-consolidação e 3 falhas de
teste "conhecidas" no Windows.
DECISÃO: cada módulo ganhou `CONTRIBUTING.md`, `IA.md` próprio (linha do tempo a partir da
separação, apontando para este IA.md como histórico) e CI GitHub Actions (ruff + pytest em
Python 3.10–3.13; o app também valida o front com oxlint + build Vite, recuperando o gate do
monorepo). `notion-starter` ganhou `.env.example`; a exceção "sem start_app.py por ser
biblioteca" foi registrada no IA.md dele. `notion-tasks-cli` ganhou `start_app.py` (menu
interativo: Instalar / Configurar .env / Status / Usar). No `notion-workspace-app`, o ruff foi
zerado (imports pós-shims + E501) e as 3 falhas Windows foram corrigidas de vez — eram bugs de
portabilidade dos TESTES (escrita sem `encoding="utf-8"` e comparação de caminhos POSIX
literais com `Path` do Windows), não do produto; a nota de "falhas pré-existentes" saiu do
AGENTS.md do hub.
VALIDAÇÃO: `notion-starter` 183/183 + ruff limpo; `notion-tasks-cli` 109/109 + ruff limpo +
smoke do menu (Status/Usar); `notion-workspace-app` 272/272 + ruff limpo + `npm run lint` +
`npm run build` verdes — primeira vez com as três suítes 100% verdes no Windows. Commits
pushados nos três módulos (Conventional Commits, direto no main).

[2026-07-13] CONTEXTO: Numa sessão de MODO USO, um agente recebeu um link válido de página
("Relatórios") e a CLI devolveu "Recurso não encontrado" mesmo após trocar o `NOTION_TOKEN`
exportado pelo token correto. O agente diagnosticou errado ("página não compartilhada com a
integração") e só depois descobriu a causa real: havia um **perfil ativo** salvo na CLI
(`notion-tasks perfis`), e o perfil ativo vence silenciosamente a variável de ambiente — os dois
tokens testados nunca chegaram a ser usados. `--perfil relatorios` resolveu na hora.
DECISÃO: documentar a precedência (perfil ativo > `NOTION_TOKEN` do ambiente/`.env`) no
AGENTS.md (seção MODO USO, com troubleshooting do sintoma "mesmo workspace com tokens
diferentes") e no README (bloco de configuração do token), e rotear `perfis`/`--perfil` na tabela
de comandos do AGENTS.md — o hub documentava apenas a variável de ambiente, que não é a fonte de
verdade quando há perfis salvos.
VALIDAÇÃO: reprodução real na sessão (busca idêntica com dois tokens diferentes; acesso imediato
com `--perfil relatorios`). Melhoria de código correspondente (avisar quando `NOTION_TOKEN` é
ignorado e indicar o perfil em uso nos erros) pertence ao `notion-tasks-cli`/`notion-starter`,
registrada aqui como pendência para PR futuro nos módulos.

[2026-07-18] CONTEXTO: conclusão da padronização de qualidade do hub e dos três módulos.
O hub já atendia ao padrão de README, mas o `IA.md` havia crescido a ponto de dificultar
retomadas; os módulos ainda tinham READMEs mínimos e não possuíam um contrato `QUALIDADE.md`.
DECISÃO: compactar sem perda os registros de junho do hub em
`docs/ia-archive/IA-ARCHIVE-2026-06.md`; adicionar resumo vivo; elevar os três READMEs ao
Felixo System Design; criar `QUALIDADE.md` por módulo; registrar como exceção motivada o uso
de versões mínimas em pacotes Python instaláveis, mantendo o lockfile do frontend.
VALIDAÇÃO: todas as linhas não vazias do `IA.md` anterior continuam no arquivo vivo ou no
archive; links locais e comandos do CLI foram conferidos; `check-dev.py` e compilação do hub
passaram; `notion-starter` 235 testes, `notion-tasks-cli` 127, `notion-workspace-app` 256 com
2 skips, Ruff limpo nos três, Oxlint e build Vite verdes, e `npm audit` sem vulnerabilidades.

[2026-08-10] CONTEXTO: a página **Artigos** (`1fc91f95497e81d68ed0fd5befb68b0b`) vai virar a central
de escrita do blog e precisava estar pronta antes da produção começar. Estado encontrado: uma
database com duas colunas apenas (`Nome` e `Data de inicio da escrita`) e duas linhas — um artigo
completo com fontes e uma pauta só com título. Sem etapa, sem tema, sem resumo, sem URL: não dava
para saber o que estava pronto, o que estava parado nem o que já tinha ido ao ar.
DECISÃO: organizar a database no lugar, sem recriá-la, seguindo o `DESIGN-WORKSPACE-NOTION.md`.
Sete colunas tipadas acrescentadas com `garantir-coluna` (idempotente, não apaga nada): `Etapa`
(select — Ideia, Rascunho, Revisão, Publicado, Modelo), `Temas`, `Resumo`, `Data de publicação`,
`URL publicada`, `Tempo de leitura (min)` e `Observações`. As duas linhas existentes foram
padronizadas com `editar-linha`, e toda inferência foi para `Observações` em vez de virar dado
silencioso — a regra do design de que informação ambígua nunca é descartada. O modelo de artigo
virou **uma linha** (Etapa `Modelo`, criada por `importar-planilha`), não uma subpágina: a API do
Notion não cria template nativo de database, e a regra da página é que o trabalho acontece nas
linhas, nunca em blocos soltos abaixo da tabela. O fluxo foi documentado na subpágina "Como
funciona a central de artigos", pendurada num tópico `## Como usar` + divisória, no formato de
tópico do design.
VALIDAÇÃO: tudo executado pela CLI (`garantir-coluna`, `editar-linha`, `importar-planilha`,
`escrever`, `criar-subpagina`, `editar-bloco`, `apagar-bloco`), nenhuma mudança manual. Releitura
das três linhas e da subpágina depois de escrever. A revisão encontrou um defeito de dado que não
estava no pedido: o título do artigo publicável tinha a letra "ê" gravada como caractere de
substituição (U+FFFD), de uma gravação anterior com codificação errada — corrigido, com o motivo
registrado em `Observações`, e uma varredura confirmou que não sobrou nenhum outro na página.
PENDÊNCIA: a database continua sem ícone, descrição e `unique_id` com prefixo, que o design pede.
A CLI só define os três na criação (`criar-database`) e não expõe alteração posterior; o
`unique_id`, além disso, não pode ser acrescentado a uma database existente pela API do Notion —
retrofitá-lo exigiria recriar a database e mover as linhas, ao custo dos links e do histórico das
páginas atuais. Fica como pedido de comando novo na CLI (atualizar metadados de database), não
como esquecimento. `reordenar-bloco --inicio` também não conseguiu pôr um heading acima da
database (`child_database` não é reordenável pela API): os dois blocos criados para isso foram
apagados e a página ficou com a database no topo, que é o conteúdo principal dela de qualquer
forma.

[2026-08-10] CONTEXTO: pergunta de acompanhamento sobre a central de artigos — dá para criar um
template NATIVO de database no Notion (o menu do botão "Novo") em vez de um modelo em linha comum?
DECISÃO: verificar contra a API antes de responder, em vez de repetir a suposição registrada no
dia. Sondagem: `POST /pages` com `is_template: true` responde 400 ("should be not present");
`GET /data_sources/{id}/templates` existe e responde 200 (lista vazia), mas não há `POST`
correspondente ("Invalid request URL"); e o campo `template` do `POST /pages` aceita apenas
`none`, `default` ou `template_id` — serve para APLICAR um template existente, nunca para criar.
Conclusão: criar só à mão pela interface; uma vez criado à mão, o template passa a ser listável e
aplicável pela API, então linhas novas podem nascer dele programaticamente. Isso muda a
recomendação registrada antes, que tratava o template nativo como inviável de ponta a ponta.
O modelo em linha (Etapa `Modelo`) foi então elevado de esqueleto a especificação executável:
tese com teste de validade, resumo em três frases, leitor único, estrutura por seção com regra de
fonte e ressalva metodológica, voz, lista de anti-padrões que reprovam o rascunho, definição de
pronto e uma seção final com as regras que valem quando quem escreve é um modelo de IA
(não inventar número nem link, declarar a lacuna em `Observações`, entregar sem as instruções do
modelo). Renomeado para "🧩 Template para artigos — duplicar para começar".
VALIDAÇÃO: sondagem executada com o token do perfil, sem criar nada no workspace (todas as
tentativas de criação retornaram erro de validação). Corpo do modelo reescrito com
`escrever --substituir`, propriedades por `editar-linha`, subpágina de fluxo atualizada por
`editar-bloco` e `escrever`. Releitura da linha e da subpágina depois de gravar.

[2026-08-13] CONTEXTO: Felipe notou que as entradas na database
[Relatórios](https://app.notion.com/p/Relat-rios-32591f95497e812bb975d9f8c8999dcc?source=copy_link)
registram bem o dia, mas nem sempre a hora — enquanto alguns agentes mais cuidadosos já anotavam
manualmente hora e duração (ex.: "Commit automático do Fetch All das 08:36"). Pedido: tornar isso
o padrão.
DECISÃO: automatizar em vez de depender de cada agente lembrar — `git_historico.py` no
`notion-starter` já extraía a hora de cada commit; ganhou `DiaDeTrabalho.duracao_minutos` e
`.duracao_por_extenso()` (diferença entre primeiro e último commit do dia, formatada como
`"5h30"`/`"35 min"`), e `resumo_markdown()` passou a incluir isso na linha de resumo. Novo
`docs/PADRAO-RELATORIOS.md` registra a regra (hora sempre; duração quando houver mais de um
commit; registro manual `HH:MM–HH:MM` quando não há commits associados) e é referenciado a partir
do `AGENTS.md`, na linha de roteamento de `relatorios_diarios.py`.
VALIDAÇÃO: testes novos em `test_git_historico.py` (5), 295 testes do `notion-starter` verdes,
`ruff` limpo. Correção de processo: a mudança nasceu em branch por engano — pequena e coesa,
não se encaixava em nenhuma das três exceções de `docs/GIT-POLITICA-DE-VERSIONAMENTO.md` (feature
grande, refatoração significativa ou alto risco) — corrigida com fast-forward para o `main` e a
branch apagada (local e remota) nos dois repositórios (`notion-starter` e este hub).

---

## [2026-08-17] Lacunas de uso viradas em ferramenta — sessão de trabalho real

**Contexto.** Uma sessão longa operando o Notion pela CLI (17 tarefas criadas
com corpo rico, 16 reescritas e 48 ligações simétricas montadas entre elas)
serviu de teste de uso real do ecossistema. Toda fricção encontrada virou
mudança nos módulos, não anotação. Detalhes técnicos nos `IA.md` de
`notion-starter` e `notion-tasks-cli`, mesma data.

**O que faltava e passou a existir:**

1. **Ler o schema.** Não havia comando para descobrir as colunas de um database
   — foi preciso chamar `/v1/databases/<id>` cru para saber os valores de
   `Prioridade` e a configuração das relações. Virou `notion-tasks schema`.

2. **Ligar duas linhas.** Foi preciso escrever à mão um script que gravasse as
   duas pontas de cada ligação. Virou `notion-tasks relacionar`, que **confere**
   a outra ponta em vez de deduzir do tipo declarado — porque o tipo não prevê o
   comportamento (experimento registrado no `IA.md` do `notion-starter`).

3. **Reescrever sem destruir.** `escrever --substituir` apagava imagem e
   `child_database` em silêncio; foi preciso escrever uma limpeza sob medida
   para preservar a imagem de uma tarefa. Virou o padrão da biblioteca.

4. **A regra do link virou guarda.** Escrever numa página que contém database
   agora **falha** com a lista das databases e o caminho pronto para as linhas.
   Era regra escrita no `AGENTS.md` que modelos mais fracos ignoravam — regra em
   documento não segura modelo fraco, ferramenta que recusa segura.

5. **Criar linha completa numa chamada.** `criar --set --conteudo` fecha o ciclo
   que eram três comandos. E o erro pós-criação passa a trazer o ID da linha, em
   vez de deixar órfã.

**Decisão de fundo registrada:** quando uma regra de operação do Notion for
importante o bastante para estar no `AGENTS.md`, avaliar se ela pode virar
**comportamento da ferramenta**. Documentação orienta quem lê; guarda protege
quem não leu. As duas coisas juntas é o padrão daqui em diante.

---

## [2026-08-17] Publicação em lote no Notion: o que só aparece depois de publicar

**Contexto.** Publicação de **201 relatórios diários** reconstruídos do git (115
criados, 86 complementados) na database `62971953…`. Três lições que só
apareceram porque o resultado foi **lido** depois de escrito.

### 1. Ler o resultado publicado é parte da entrega

A ferramenta tinha 20 testes verdes e um `--dry-run` conferido — e mesmo assim
publicou o mesmo repositório **duas vezes por dia**, uma com o nome de produto
(`--repo`) e outra com o nome da pasta (`--descobrir`). Os testes cobriam a
agregação; o defeito estava na **montagem da lista de entrada**, que nenhum
teste tocava. O bug foi encontrado abrindo um relatório publicado, não pela
suíte. Corrigido deduplicando por caminho resolvido, com teste de regressão.

**Regra que fica:** escrita em lote sobre dados que já existem termina com uma
leitura de amostra do que foi gravado, não com o "ok" do comando.

### 2. `select` do Notion aceita valor inválido — e cria a opção

A publicação passou `--area "Projetos"`, que não existe naquele database (as
opções são Trabalho, Pessoal, Estudos, Saúde, Outro). A API **não recusou**:
criou a opção nova e poluiu o schema. Corrigido nas 115 páginas e a opção foi
removida.

Isso reforça a regra do `schema`: rodar `notion-tasks schema <id>` **antes** de
escrever responde exatamente essa pergunta — e teria evitado o estrago.

### 3. Retry sem espera não é retry

O script de limpeza tinha `for tentativa in range(5)` com `continue` puro no
429. As cinco tentativas queimavam no mesmo instante e o rate limit virava
falha fatal no meio do lote. Corrigido com espera exponencial respeitando
`Retry-After`, e paralelismo reduzido de 6 para 3 trabalhadores.

### Padrão de escrita em lote adotado daqui em diante

1. `--dry-run` primeiro, sempre.
2. Script **idempotente e retomável** — ele vai ser interrompido.
3. Backoff de verdade em cima de 429/409/5xx.
4. Amostrar o resultado publicado antes de considerar concluído.

---

## [2026-08-23] Precedência perfil × ambiente: fica como está, e o porquê

**Contexto.** A tarefa *"Qualidade — deixar a suíte e o lint verdes numa máquina
com perfil configurado"* nasceu de uma medição feita hoje mais cedo: um teste do
`notion-tasks-cli` vermelho (`test_database_atual_traz_titulo_real`) e 8 erros de
`ruff`. O teste falhava porque `aplicar_perfil` sobrescreve `NOTION_DATABASE_ID`
no ambiente do processo, e o teste tentava isolar só o ambiente.

### Medição de hoje, no clone local

| Verificação | Resultado |
| --- | --- |
| `notion-tasks-cli` **com o store de perfis real na raiz do módulo** | **168 passaram** |
| `notion-starter` | **354 passaram** |
| `ruff check .` (antes) | 8 erros, todos em `check-dev.py` |

O teste **não falha mais**: `tests/conftest.py` ganhou, em `03f2980`
(17/08/2026), a fixture `perfis_isolados`, que aponta `workspaces.ARQUIVO_PADRAO`
para um `tmp_path` e limpa `NOTION_TOKEN`/`NOTION_DATABASE_ID`/`NOTION_PROFILE`.
Ou seja, o item "isolar o perfil no teste" já estava resolvido antes da tarefa
ser escrita — a medição que a originou pegou outro estado da máquina (a cópia
instalada em `site-packages`, cujo store fica ao lado do pacote).

Verificado copiando o store **real** para a raiz do módulo e rodando a suíte:
168/168. O isolamento segura o caso que a tarefa temia.

### A decisão

**A precedência fica como está:** `--perfil` > perfil ativo salvo > ambiente
(`NOTION_TOKEN`/`NOTION_DATABASE_ID`, inclusive vindos do `.env`).

O comportamento usual de CLI seria o inverso (ambiente vence arquivo de
configuração), e foi por isso que a alternativa foi levada ao dono do projeto com
o efeito colateral **medido**: o `.env` deste repositório define
`NOTION_DATABASE_ID=30296e2d…` (o To Do da HOME), e `core/config.py` só exporta a
chave quando ela ainda não está no ambiente. Inverter a ordem faria **todo comando
rodado de dentro do repositório** mirar a HOME em vez do perfil ativo — troca de
alvo silenciosa, exatamente o tipo de surpresa que a mudança pretendia evitar.

Decisão do dono, em 23/08/2026: **manter**. O custo aceito é conhecido e já está
documentado no `AGENTS.md` ("vence mesmo que `NOTION_TOKEN` esteja exportado,
silenciosamente") e na regra 8 da skill de operação do Notion — quando um ID
válido devolve "Recurso não encontrado", o primeiro passo é `perfis listar`.

### Lint

Os 8 erros eram todos de `check-dev.py`, que veio no pull: `import subprocess`
sem uso, cinco f-strings sem placeholder e os imports-sonda `pytest`/`requests`.
Os dois últimos viraram `importlib.util.find_spec` — a pergunta ali é
*disponibilidade*, e importar de verdade só para descobrir isso executa o módulo
inteiro; de quebra, agora o script diz **qual** pacote falta em vez de parar no
primeiro. `ruff check .`: **All checks passed**.

### Achado fora do escopo, registrado

`notion-workspace-app` tem **3 testes vermelhos** (`test_services_conteudo.py`
×2 e `test_mcp_server.py::test_append_content_conta_blocos`): esperam um `PATCH`
e o código faz um `GET` de leitura antes de escrever. **Não** é divergência entre
cópias do `notion_starter` — o `client.py` instalado e o do módulo são iguais no
trecho envolvido. São testes desatualizados em relação ao comportamento de
"ler antes de escrever". Fora do critério desta tarefa (que cobre `notion-starter`
e `notion-tasks-cli`); virou tarefa própria.

---

## [2026-08-24] As três cópias do `notion-starter`: a ordem de instalação era o bug

**Correção de rota da entrada [2026-08-21] acima.** Aquela entrada registrou que o
setup passou a instalar `notion-starter` **antes** de `notion-tasks-cli` "para evitar
que o executável use uma cópia antiga em `site-packages`". Medido agora, a ordem faz
exatamente o contrário do que a entrada prometia.

### O que foi medido (24/08/2026, venv limpo, Python 3.12)

O `pyproject.toml` do `notion-tasks-cli` declara
`notion-starter @ git+https://github.com/Felipe-Alcantara/notion-starter.git`.
Consequência: **instalar a CLI baixa o starter do GitHub e desinstala o editável**.

| Ordem | Resultado de `notion_starter.__file__` |
| --- | --- |
| starter, depois CLI (a documentada) | `site-packages/notion_starter/__init__.py` — a cópia do GitHub |
| CLI, depois starter | `modules/notion-starter/src/notion_starter/__init__.py` — o código local |

A saída do pip é explícita no passo errado: `Attempting uninstall: notion-starter` →
`Successfully uninstalled` → instala a baixada. Nada falha, nada avisa.

Instalar os dois de uma vez (`pip install -e A -e B`) **não é alternativa**: falha com
`ResolutionImpossible`, e não por defasagem de versão — as duas cópias já estavam em
0.2.0, no mesmo commit `55c866d`. O conflito é o *pin por URL direta* em si.

### Decisão

Fonte de verdade continua sendo **o GitHub publicado** — é o que faz
`pip install git+…/notion-tasks-cli` funcionar em qualquer máquina, e é o que o
`bootstrap.py` clona. Descartada a dependência por caminho relativo: tornaria o
repo autossuficiente ao preço de quebrar a instalação de quem não tem o hub clonado.
O que muda é o **ambiente de desenvolvimento**, que passa a sobrepor o starter pela
cópia editável de `modules/`.

### O que mudou

- `start_app.py`: `_instalar_cli_dos_modulos` instala `(CLI_DIR, STARTER_DIR)` — starter
  por último, com o porquê na docstring.
- `check-dev.py`: `origem_do_starter` responde de onde o `notion_starter` vem e, quando
  não vem de `modules/`, diz como consertar. Este é o guarda: o modo de falha era
  silencioso, agora tem quem grite.
- `tests/test_check_dev.py`: três casos de comportamento do guarda (editável, cópia
  errada, não instalado). Primeira suíte do hub.
- `README.md` e `AGENTS.md`: ordem corrigida e o motivo explicado onde ele é lido.

### Efeito colateral que quase passou por perdido

Trocar o modo de instalação **parece apagar os perfis salvos**: `perfis listar` passou a
dizer "Nenhum perfil configurado". Não apaga — `core/workspaces.py` define
`ARQUIVO_PADRAO = Path(__file__).resolve().parents[1] / ".notion-workspaces.json"`, ou
seja, o arquivo mora **ao lado do pacote instalado**, e mudar a instalação muda o
endereço. Bastou copiar o arquivo da pasta antiga para `modules/notion-tasks-cli/`
(o `.gitignore` do módulo já o cobre; nada disso vai para commit). Que o estado do
usuário siga o local de instalação é frágil por si só — virou tarefa própria.

### Estado final da máquina

`notion_starter` e `cli` importando de `modules/`, ambos 0.2.0, `pip check` sem
nenhuma quebra envolvendo notion, `check-dev.py` em `[OK]`, e uma marca inserida em
`modules/notion-starter` apareceu no import sem reinstalar nada (marca revertida).

---

## [2026-08-24] Perfis migrados para a pasta de configuração do usuário

Complemento da entrada anterior. O efeito colateral ali registrado — trocar o modo de
instalação parecer apagar os perfis — foi corrigido na origem: o `notion-tasks-cli`
0.2.1 (`e6206c1`) passou a guardar o store em `~/.config/notion-tasks/`
(`%APPDATA%\notion-tasks\` no Windows), com migração automática do endereço antigo.

O aviso que este README trazia, mandando copiar o arquivo à mão, deixou de valer e foi
substituído. Medido na máquina: instalação trocada de editável para não editável e de
volta, `perfis listar` idêntico nos dois modos, e uma única cópia do store restante no
disco — fora de qualquer repositório git.

---

## [2026-08-27] A ordem de instalação validada em Windows — Linux não bastava

**Continuação de [2026-08-24] acima.** Aquela entrada corrigiu a ordem de instalação
(CLI antes do `notion-starter`) e mediu só em Linux, Python 3.12, com a ressalva
explícita: "isso não se supõe, se mede". Ficou tarefa própria até cobrir Windows e
macOS. Esta entrada fecha o Windows; macOS continua sem máquina disponível para medir.

### O que foi medido (Windows, Python 3.14 — não o mesmo Python da medição original)

Ambiente isolado: hub clonado do zero num diretório novo, ao lado dos três módulos já
clonados nesta máquina (`E:\Programação\Github\{notion-starter,notion-tasks-cli,
notion-workspace-app}`), para exercitar de propósito o caminho de risco que o próprio
ponto de atenção da task citava — o `bootstrap.py` criando **junction**, não clonando
separado.

| Verificação | Resultado |
| --- | --- |
| `bootstrap.py` cria junction (não clone separado) | ✔ — `icacls`/`Get-Item` confirmam `LinkType=Junction`, sem privilégio de administrador |
| `check-dev.py` depois do setup pela ordem nova | `[OK] notion_starter vem de modules/notion-starter (editável)` |
| Marca inserida em `modules/notion-starter/src/notion_starter/__init__.py` aparece no import sem reinstalar | ✔ — testado no arquivo real do clone-irmão (via junction), revertido com `git checkout --` em seguida |
| `.notion-workspaces.json` — `pasta_configuracao()` | `%APPDATA%\notion-tasks`, o valor real do ambiente, não o fallback |

A instalação foi disparada chamando `_instalar_cli_dos_modulos()` diretamente (a mesma
função que o menu do `start_app.py` chama) num venv limpo — o menu em si usa `rich` e
não tem modo não interativo para automação; a função é o que estava sob teste, não a
navegação do menu.

### O que ficou fora

**macOS não foi medido** — sem máquina disponível nesta sessão. Continua exatamente a
mesma lacuna que a entrada de 24/08 já declarava, agora restrita a um sistema em vez de
dois.

### Um achado que não estava no escopo original, mas é do mesmo trabalho

A parte da task sobre o endereço dos perfis (item acrescentado em 24/08) pedia
confirmar se a ACL herdada no Windows é aceitável para guardar token. **Não é, nesta
máquina**: `%APPDATA%\Roaming` concede Leitura e Execução ao grupo
`CodexSandboxUsers` (sandbox do Codex CLI já presente aqui), e isso propaga para
qualquer arquivo criado em `%APPDATA%\notion-tasks\` — incluindo o store de token.
`os.chmod`, que o código já sabia ser no-op no Windows, não protege disso. Detalhe
completo e commit no `IA.md` do `notion-tasks-cli` (`51bf659`); virou task própria lá,
não consertada aqui em cima da hora.

### Critério de aceite — como ficou (até 27/08)

- `check-dev.py` responde `[OK]` no Windows depois do setup pelo menu. **Feito.**
  Linux já estava medido (24/08). macOS **não medido** — sem máquina.
- A marca aparece sem reinstalação nos três sistemas. **Feito em Linux e Windows.**
  macOS **não medido**.
- Se algum sistema divergir, o motivo fica registrado — não divergiu em nenhum dos
  dois sistemas medidos até aqui.

## [2026-08-27] macOS validado — os três sistemas fecham sem divergência

**Continuação da entrada acima, mesmo dia.** Máquina Apple ficou disponível na
sessão seguinte; fecha a lacuna que a validação de Windows deixou.

### O que foi medido (macOS, Python 3.14.7, Darwin 24.5.0)

Ambiente isolado em `/tmp/notion-macos-validation/`: os três módulos
(`notion-starter`, `notion-tasks-cli`, `notion-workspace-app`) clonados do zero
como irmãos do hub, também clonado do zero ali — para exercitar de propósito o
caminho de risco citado no ponto de atenção da task: `bootstrap.py` criando
**symlink** de verdade (não junction — isso é coisa de Windows), reusando o
clone-irmão em vez de duplicar.

| Verificação | Resultado |
| --- | --- |
| `bootstrap.py` cria symlink (não clone separado), sem privilégio elevado | ✔ — `ls -la modules/` mostra `lrwxr-xr-x` apontando para `/private/tmp/notion-macos-validation/<módulo>`; nenhum `sudo` envolvido |
| `check-dev.py` depois do setup pela ordem nova | `[OK] notion_starter vem de modules/notion-starter (editável)` |
| Marca inserida em `modules/notion-starter/src/notion_starter/__init__.py` aparece no import sem reinstalar | ✔ — `import notion_starter` enxergou o atributo novo direto do clone-irmão via symlink; revertido com `git checkout --` em seguida, `git status` limpo |
| `pasta_configuracao()` sem `XDG_CONFIG_HOME` definido | `~/.config/notion-tasks` — o fallback documentado, medido com `env -i` para garantir que a variável não estava setada por acidente no shell |

A instalação foi disparada chamando `_instalar_cli_dos_modulos()` diretamente (mesma
função do menu do `start_app.py`), mesmo motivo já registrado na entrada de Windows:
o menu usa `rich` e não tem modo não interativo para automação.

### Nada divergiu

Symlink em vez de junction é a única diferença estrutural entre macOS e Windows, e já
era esperada (é o próprio código que faz essa distinção por `os.name`). Fora isso, os
três sistemas — Linux (24/08), Windows e macOS (27/08) — concordam: ordem de instalação
(CLI antes do `notion-starter`) resolve o problema original, `check-dev.py` confirma
editável, marca aparece sem reinstalar, pasta de configuração cai no padrão XDG.

### Critério de aceite — fechado nos três sistemas

- `check-dev.py` responde `[OK]` depois do setup pelo menu (ou pela função direta) em
  Linux, Windows e macOS. **Feito nos três.**
- A marca aparece sem reinstalação nos três sistemas. **Feito nos três.**
- `pasta_configuracao()` medida (não suposta) nos três sistemas. **Feito nos três** —
  Linux e macOS caem no fallback XDG, Windows usa `%APPDATA%`.
- Se algum sistema divergir, o motivo fica registrado — **nenhum divergiu** além da
  diferença esperada symlink/junction.

### Evidência de origem

Task: `3c991f95-497e-81af-bec1-e86f4febbec6` (subtarefa de
`3c691f95-497e-81e0-ab46-fd05af43fd36`). Validação de Windows: entrada acima, mesmo
`IA.md`, 27/08/2026.

## [2026-09-04] Distribuição única publicada e documentação alinhada

### Decisão técnica

O caminho de uso sem clone ficou publicado como a distribuição `notion-automacoes`
(versão `0.3.0`), com `notion-tasks` preservado como alias. O núcleo
`notion-starter` é publicado como dependência versionada; o extra `app` instala o
`notion-workspace-app`, que leva o bundle da SPA React dentro do wheel. O primeiro
release é Python puro para Python 3.10+, usando `pipx`/`uv`; binários nativos foram
deliberadamente deixados fora até existir decisão separada de manutenção,
assinatura, update e rollback.

### O que foi implementado

- `notion-starter`, `notion-automacoes` e `notion-workspace-app` receberam
  metadados de build e versão coerente `0.3.0`;
- `cli/unificada.py` reúne `tasks`, `auth`, `doctor`, `app start`, `mcp start` e
  `update`, sem duplicar regra de negócio;
- a dependência Git direta foi removida do CLI e do app;
- o app passou a incluir `start_app.py`, entry points públicos e a SPA compilada;
  no wheel, o launcher serve o bundle via Django e não consulta Node/npm;
- workflows `release.yml` constroem, validam com `twine check`, exercitam smoke em
  Ubuntu/Windows/macOS e publicam apenas por Trusted Publishing após os gates;
- foi corrigido o conflito de importação entre os pacotes legados `core` da CLI e
  do app, e os testes do app passaram a representar a leitura de schema feita por
  `TaskList.criar`.

### Evidência e limites

Localmente: starter **355 testes**, CLI **198 testes**, app **256 testes + 2 skips**;
`ruff` limpo nos três; `npm run lint`, `npm run build` e `twine check` aprovados.
Os workflows de release passaram nos três sistemas suportados e publicaram os
wheels/sdists por Trusted Publishing. Um ambiente limpo instalou os wheels,
respondeu a `--version`, `--help`, `doctor`, `auth listar` e confirmou a rota
Django `/` servindo o bundle.

Na mesma rodada, a documentação do hub e dos módulos foi atualizada para separar
uso público e desenvolvimento, corrigir links do antigo monorepo e manter
`README`, `QUALIDADE`, `CONTRIBUTING`, `AGENTS` e `IA` coerentes. O `LICENSE` do
hub agora também identifica `Felipe Alcantara`; a menção histórica a André
Gustavo não representa titularidade.

## [2026-09-04] Gate final da documentação e da distribuição

O gate oficial do app foi reexecutado após alinhar o fixture REST ao schema do
`notion-starter==0.3.0`: **279 testes passaram** em Python 3.10, 3.11, 3.12 e
3.13, e o frontend passou por lint/build. As CIs finais do starter e da CLI
também passaram; os links das execuções estão em `docs/DISTRIBUICAO.md`.

## [2026-09-08] Contrato de atualização dos binários nativos

A task de distribuição definiu o mecanismo compatível com PyInstaller sem
alterar o contrato publicado Python `0.3.0`: a entrada nativa consulta a Release
estável do GitHub, escolhe um asset por sistema/arquitetura, valida SHA-256 e
faz troca atômica. A versão anterior fica em `<executável>.previous`; no
Windows, um helper espera o processo pai terminar antes de substituir o arquivo
bloqueado. O rollback de produto continua manual pela Release anterior, que
deve manter pelo menos os dois releases estáveis mais recentes.

O mecanismo foi implementado no módulo `notion-tasks-cli`, em
`cli/atualizacao_nativa.py`, integrado em `cli/unificada.py` e documentado em
`docs/DISTRIBUICAO.md`. A suíte offline valida os quatro alvos e os caminhos de
checksum/troca/helper. A aceitação física — executáveis PyInstaller assinados,
notarização, execução nos quatro sistemas e rollback com asset real — permanece
dependente das tasks irmãs de empacotamento e assinatura; nenhum binário nativo
foi publicado nesta etapa.

## [2026-09-26] Manipulação de blocos sem perda de dados (starter 0.4.0, CLI 0.5.0, app 0.3.1) e limpeza de backups pessoais

Uma auditoria da manipulação de blocos, com 3 verificadores por achado, confirmou falhas de **perda de dados**.
Entre elas: `reordenar-bloco` apagava antes de copiar, perdia filhos e mandava `--inicio` para o fim;
`escrever --substituir` apagava antes de validar; `relacionar` perdia relações acima de 25; `editar-bloco`
perdia menções e formatação; `importar-planilha` usava a posição da linha como chave. As correções saíram no
notion-starter 0.4.0 e na CLI notion-automacoes 0.5.0 (PyPI e binários nativos). A CLI ganhou
`escrever --apos/--inicio`, `blocos --metadados/--completo/--recursivo/--contendo`, `ler-bloco`,
`editar-bloco --trocar/--por` e `--arquivo`, `restaurar-bloco`, IDs sem hífen e links, e envelope de erro com
`codigo`. O notion-workspace-app 0.3.1 só amplia a faixa do starter (`<0.5.0`), para o extra `[app]` resolver
a CLI nova. O `AGENTS.md` e o `README.md` foram atualizados com os comandos novos.

**Backups pessoais no repositório público:** o backup do `reordenar-bloco` caía no diretório atual, e 2 JSON
com texto do workspace entraram aqui no commit automático de 28/07/2026. A CLI 0.5.0 grava os backups em
`~/.local/state/notion-automacoes/backups`. A pedido do mantenedor, os 2 arquivos foram removidos também do
histórico da `main` (`git filter-repo`, com force-push). Um backup espelho completo do repositório anterior
foi guardado antes. Os PRs #2 e #3 ainda referenciam o commit antigo; as refs de PR são somente leitura, e
a remoção delas (e do cache de commits por SHA) depende do Suporte do GitHub. Clones antigos precisam de
`git fetch && git reset --hard origin/main`.

## [2026-09-27] Ferramentas para organizar o workspace viram features (starter + CLI)

**Pedido do mantenedor.** Todo script, feature ou decisão nova usada para editar
os workspaces precisa virar feature dos repositórios, não código de tarefa. A
organização de artigos de 2026-09-27 tinha sido feita com um pacote de tarefa
(fora dos repositórios); o que ele fazia foi portado com testes, sem rede.

**Fatos medidos no workspace real em 2026-09-27 (base dos testes e da doc).**

- `PATCH /pages/{id}` com `parent` responde 200 e o Notion **ignora** o campo.
  O que move é `POST /pages/{id}/move` (versão `2025-09-03`); a releitura
  mostra `{"type": "database_id", ...}` quando o destino é data source.
- Mover uma linha para outro database **cria no destino** as colunas da origem
  que faltam lá e **descarta** valores com opção inexistente e relações.
- `GET /data_sources/{id}/templates` lista os modelos (`"New page"` quando sem
  título); a API não cria modelo nem define o padrão, mas escrever num modelo
  existente funciona.
- Copiar blocos: a leitura traz `null` que a escrita recusa, e o lote de 100 é
  atômico.
- `/search` sem termo: 3.841 itens em 62 s; corpos de ~1.800 páginas: ~30 min.

**O que entrou.**

- notion-starter: `mover_pagina` verificado (`3130d5e`); `copia_corpo`
  (`445f3cc`); `listar_modelos`, `valor_de_texto` e `modelos` (`9cfe49e`);
  `inventario_workspace`, `corpos` e `busca_conteudo` (`576d323`); leitores de
  `created_time`/`created_by`/`unique_id` e `remover_coluna` (`42da753`).
- notion-tasks-cli: `mover-pagina` com previsão e `--aceitar-perdas`
  (`3b3d875`); `copiar-corpo` (`db6b8c7`); `modelos listar|preencher`
  (`38fe516`); `criar --database` (`0511757`); `inventario`, `baixar-corpos` e
  `buscar-conteudo` (`cd9df88`); `remover-coluna` (`2deae46`).

**Decisão de contrato.** As APIs novas entraram no `main` do starter **sem**
mudar a versão (`0.4.1`), por instrução do mantenedor (nada de release, tag ou
versão nesta entrega). Como a CI da CLI resolve o starter do PyPI, a CLI
importa esses serviços **dentro do comando** (`_servico_do_starter`): com o
starter publicado, só os comandos novos recusam (`configuracao`) e os testes
deles pulam. Para publicar: release do starter com as APIs novas, faixa da CLI
subindo junto, e então a importação pode voltar ao topo.

**Validação.** starter 677 testes, CLI 363 (342 + 23 pulados com o starter do
PyPI, como na CI), app 279 com o starter novo; `ruff` limpo nos três; CI verde
em cada push. Nada foi escrito no Notion real.

**Incidente registrado.** O disco E: encheu durante o trabalho (28 KB livres) e
um `git pull` dos módulos parou no meio, deixando arquivos com 0 byte
(inclusive `cli/notion_tasks.py`, o que derrubou a CLI editável por alguns
minutos). O reparo foi concluir o fast-forward depois de apagar só caches
regeneráveis; o desenvolvimento seguiu em clones no C:, e os checkouts de E:
ficaram para ser sincronizados quando houver espaço. Outro achado: o
`notion-tasks` do PATH importava a CLI de um scratchpad de outra sessão
(0.4.1), não do checkout — por isso o `editar-bloco` parecia não conferir o
tipo do bloco, coisa que o `main` 0.5.0 já faz.

## [2026-09-28] Sessão "Organizar artigos": ideias de conteúdo num database só e tasks de artigos fechadas

Registro da sessão de uso (27/09 22:26 → 28/09 ~01:10) feita com a CLI e os
serviços deste ecossistema. O registro técnico das features que nasceram dela
está na entrada anterior; aqui ficam o estado, as decisões e os becos sem saída.

**Estado:** concluído. O database "Artigos" (`1fc91f95-497e-80d3-8dbd-ebbdcca5fec7`)
virou **Ideias criativas**, mudou de Estudo para a HOME e reúne 17 ideias (8 artigos,
9 vídeos), cada uma com **Criado em** igual à data da primeira anotação, e 16 modelos
nativos. Das tasks de artigo, 5 foram fechadas e 4 continuam abertas. Relatório com
linha do tempo e 11 figuras: subpágina do "Relatório — 27/09/2026".

**Decidido:**

- Renomear para Ideias criativas e colocar vídeos e outros formatos no mesmo database,
  com a coluna **Formato** — pedido do Felipe, para achar tudo num lugar. Ficou aberta
  a decisão sobre o pipeline de produção de vídeo descrito na página *youtube*.
- **Criado em** é coluna de data editável, com a data da fonte original (tarefa, página,
  vídeo, repositório). A coluna automática `created_time` marcaria 27/09 nas linhas
  criadas na organização e perderia a cronologia, que era o objetivo.
- Mover os 9 vídeos com `POST /pages/{id}/move`, e não copiar e arquivar: preserva ID,
  links e corpo. A coluna `Tema/Pilar`, criada no destino como efeito do movimento, foi
  removida depois de conferir que os 9 valores estavam preservados em Temas e Observações.
- Não mexer no GitHub (`felixo-blog` é público) — decisão do Felipe.
- Fechar task só quando o trabalho principal é escrita. Foram 7 lentes de busca sobre
  503 tarefas abertas, 3 verificadores independentes por candidata e decisão por maioria.
  Antes de fechar, as seções que faltavam ("O que fazer", "Critérios de aceite") foram
  copiadas para a linha da pauta. Tasks de ferramenta, infraestrutura ou decisão abertas
  na mesma noite continuam abertas.

**Descoberto (além da entrada anterior):**

- `PATCH /data_sources/{id}` com `default_template_id` responde 200 e **ignora** o
  pedido. O modelo padrão só se define pela interface.
- Nenhuma ideia estava escondida nos corpos. As 306 páginas com sinais de artigo, lidas
  por inteiro, deram 0 ideias novas e 1 texto começado: um relato de 02/07/2026 em
  Arquivos / Lixeira, levado para a pauta do júnior.
- "Vault" (1.020 páginas) e "Blog" (12) são exemplos de um template duplicado três vezes
  (23/05/2025, 25/05/2025, 16/03/2026), não escrita do Felipe.
- O conector Notion do claude.ai desta máquina aponta para **outro workspace** (404 no
  database de artigos). Para o workspace do Felipe, só a CLI serve.
- Linhas de teste criadas pela interface (uma em branco, uma a partir do modelo) entram
  nas consultas. Por isso "ideia" passou a ser "linha com Criado em" nos scripts da tarefa.

**Becos sem saída (não repita):**

- Filtrar tarefas por "Áreas da vida = Artigos": não existe essa área. O ID que parecia
  ser dela é da área Projetos.
- `editar-bloco` pela CLI do PATH em lista ou citação: falha enquanto a CLI instalada for
  o clone 0.4.1 de outra sessão. Reinstale a partir do checkout, ou edite pelo cliente
  preservando o tipo.
- Definir o modelo padrão pela API: o pedido é aceito e ignorado.
- Idempotência de acréscimo por "marca única por linha": deixava passar texto repetido
  quando um segundo acréscimo diferente ia para a mesma coluna. Compare o próprio trecho.

**Em aberto:**

- Falta fazer (tarefas abertas no To Do List da HOME): liberar espaço no E: (1,9 MB
  livres), sincronizar os checkouts (`git pull --ff-only` nos três repositórios) e
  reinstalar a CLI editável (CLI primeiro, starter por último).
- Falta decidir (Felipe): release do notion-starter com os serviços novos; onde vive o
  pipeline de produção de vídeo.
- Três cliques na interface: modelo padrão, ordenação da view por Criado em e as duas
  linhas de teste.
- Não verificado: páginas renderizadas no Notion (só relidas pela API); o Felixo Editor
  com o database misturando formatos.

**Próximo passo:** liberar espaço no E: e rodar
`git -C "E:/Programação/Github/<repo>" pull --ff-only` nos três repositórios, depois
`python -m pip install -e "E:\Programação\Github\notion-tasks-cli"` e
`python -m pip install -e "E:\Programação\Github\notion-starter"`.

## [2026-10-02] Validação Linux do auto-update nativo e relançamento pós-troca em macOS/Linux

A validação física no Linux x64 (asset `v0.4.1` publicado, cópia isolada) confirmou update real para a
`v0.5.0`, checksum, permissão e rollback pelas duas vias (`.previous` e Release anterior), mas revelou que o
**auto-update disparado por comando comum** quebrava o próprio comando com `Error -3 while decompressing
data`: o onefile do PyInstaller lê módulos do próprio arquivo sob demanda, e a troca acontecia com o processo
antigo vivo. A correção ficou no `notion-tasks-cli` (`cli/atualizacao_nativa.py` `relancar_atualizado`,
`cli/unificada.py`): depois da troca, o comando continua no executável novo, com os mesmos argumentos e
`PYINSTALLER_RESET_ENVIRONMENT=1`. O contrato em `docs/DISTRIBUICAO.md` foi atualizado com o comportamento e
com o estado da aceitação física (Windows e Linux validados; macOS, assinatura e VM limpa pendentes). A
correção só vale para binários publicados a partir da próxima Release; a `v0.5.0` ainda falha uma vez ao se
atualizar.

## [2026-10-07] Empacotamento nativo aponta para o pacote único (build Linux validado)

O build PyInstaller (`scripts/empacotamento/build_native.py`) passou a apontar para `felixo_notion_mcp`:
metadata de `felixo-notion-mcp`, `--collect-submodules felixo_notion_mcp` e o arquivo de versão
`felixo-notion-mcp-version.txt` em `felixo_notion_mcp/api/cli/` dentro do bundle (onde `versao.py` o lê). O nome
do arquivo tem uma fonte só, em `versao.py`. A raiz do repositório que o build usa como diretório de trabalho
subiu de `parents[1]` para `parents[2]`, porque o script saiu de `scripts/` para `scripts/empacotamento/`. Nomes
de asset (`notion-automacoes-<alvo>`) e `REPOSITORIO_GITHUB` não mudaram.

Medido num build real em Linux x64 (Python 3.13, PyInstaller 6): `--version` responde `0.6.0` (vem do arquivo
embutido, não da metadata, que diz `0.6.0.dev0`), `auth listar` e `--json doctor` rodam sem traceback, e o
`doctor` descreve o pacote como `binário nativo`, nunca como checkout. Sem `--collect-submodules`, o serviço
carregado por `importlib.import_module` (`buscar-conteudo`) some do binário (27 MB contra 48 MB) e o `doctor`
continua verde; por isso o smoke agora também roda `buscar-conteudo` e confere a origem do pacote.

**Limite:** só o Linux x64 foi construído e testado nesta etapa. Windows e macOS (x64 e arm64) ficam com a CI de
release da etapa 4, que é quem vai rodar este mesmo build e este mesmo smoke nos três sistemas.

## [2026-10-07] Etapa 1 do monolito: hub e três módulos viram um pacote só

**Decisão.** O ecossistema já foi um monorepo até 02/07/2026 e foi separado de propósito (`docs/MODULARIZACAO.md`).
A separação custou três pacotes com faixas de versão casadas, `bootstrap.py`, `check-dev.py` e o bug das "três
cópias do starter" (entrada de 24/08/2026). A spec
`docs/superpowers/specs/2026-10-07-monolito-felixo-notion-mcp-design.md` (seção 8) divide a volta em quatro
etapas; esta é a **etapa 1**: só reorganizar, sem mudar comportamento. As etapas 2 a 4 (registro único de
operações e paridade do MCP; modo hospedado; migração do AI Core e do Editor mais a distribuição) ficam para
outras branches, cada uma com plano e gate próprios.

**O que foi feito** (branch `refactor/monolito`, base `23d9ebb`, tarefas 1 a 10 do plano da etapa):

- Os três módulos entraram com o **histórico preservado** (`git filter-repo --to-subdirectory-filter` e merge
  com `--allow-unrelated-histories`), e `git log --follow` e `git blame` continuam funcionando.
- O código foi movido por **script** para as camadas `domain`, `services`, `repositories`, `integrations`,
  `api/{cli,mcp,http}` e `core`, em `src/felixo_notion_mcp/`. A tabela de movimentos
  (`scripts/migracao/mapa_modulos.py`) é a fonte única; os imports foram reescritos pelo mesmo mapa
  (`scripts/migracao/reescrever_imports.py`), não à mão. O resumo origem → destino está em
  `docs/ARQUITETURA.md`.
- Um pacote só, `felixo-notion-mcp` `0.6.0.dev0`, com `uv.lock`, um `start_app.py` na raiz (que abre sem nada
  instalado) e CI em matriz (Ubuntu, Windows, macOS × Python 3.10 a 3.13, `pip-audit`, `npm audit`, conferência
  do conteúdo do wheel).
- `bootstrap.py`, `check-dev.py`, `sync.py` e `SYNC.md` saíram. `AGENTS.md` e `CLAUDE.md` passaram a rotear
  por camada.

**Imports e contagens.** SHAs importados (`main` de cada repositório, em 07/10/2026): `notion-starter`
`42da753`, `notion-tasks-cli` `73ffcd9`, `notion-workspace-app` `0e958ba`; merges `881b531`, `f9f9473` e
`2177b4d`.

| Suíte | Antes (linha de base) | Depois |
| --- | --- | --- |
| `notion-starter` | 678 passed | movida inteira |
| `notion-tasks-cli` | 370 passed | movida inteira, menos 2 testes de faixa do starter, trocados pelo contrato novo do `pyproject` |
| `notion-workspace-app` | 256 passed, 2 skipped | movida inteira |
| hub | 3 passed (`test_check_dev.py`) | saíram junto com o `check-dev.py` |
| **Pacote único** | **1307 passed (soma) + 2 skipped** | **1677 passed, 1 skipped** |

O skip que sobra é por desenho: `tests/scripts/test_migracao.py` pula quando `_importado/` já não tem arquivos
rastreados (a migração terminou). A diferença para cima vem de testes novos: retrato da CLI, scripts de
migração, `doctor` e origem do pacote, `start_app.py` da raiz, conferência do wheel e smoke do binário (1676 no
fim da tarefa 9; a tarefa 10 acrescentou 1, o da mensagem do extra de planilha). Nenhuma suíte migrada perdeu
teste além dos 5 acima, que saíram de propósito.

**Decisões do controlador durante a etapa (Rulings).**

1. **Sobras ignoradas só no checkout principal.** O afastamento de `cli/ front/ server/ src/` ignorados não se
   aplica ao worktree (checkout limpo); roda no checkout principal antes de ele receber o merge, porque é ali
   que essas pastas colidiriam com o layout novo.
2. **`apenas_mapear` na tabela de movimentos.** Shims de 21 linhas e duplicatas do app saem por `git rm`, mas
   os nomes antigos deles entram no mapa apontando para o módulo real; sem isso os `from services.tarefas
   import` da CLI e do app não seriam reescritos.
3. **A execução vai até a tarefa 10 e a revisão final.** Push, PR, merge e renomeação do repositório
   (tarefa 11) são efeitos externos e pedem confirmação do mantenedor (ver o item 13).
4. **Imports relativos viram absolutos.** O plano dizia que relativos não mudam, mas 25 imports relativos em 9
   arquivos do starter quebram quando os arquivos vão para pacotes diferentes; o reescritor passou a
   convertê-los pelo mapa (script em vez de edição manual repetida).
5. **Guardas de string no reescritor.** Extensões de arquivo e de site, e nomes de uma palavra comuns, não são
   trocados fora de um nome pontuado maior; sem isso `api.notion.com` e `RAIZ / "mcp_server.py"` virariam
   caminhos de módulo quebrados. Ficaram 30 avisos, 4 corrigidos à mão.
6. **Ruff com `src = ["src"]`.** Com `tests/core` presente, o isort tratava `core` como pacote de primeira
   parte e reordenava imports de `scripts/`; a raiz `tests` saiu da lista.
7. **O logger passa de `notion_starter` para `felixo_notion_mcp`**, acompanhando o nome do pacote, porque o
   pacote antigo deixa de existir no monolito. Quem configurava o logger pelo nome antigo precisa trocar.
8. **`_servico_do_starter` fica como está.** A função (import dinâmico de serviço que podia faltar no starter do
   PyPI) já aponta para `felixo_notion_mcp.services`; simplificar as 8 chamadas é refatoração da etapa 2. Na
   tarefa 10 só as mensagens mudaram: num pacote único, serviço ausente significa instalação quebrada.
9. **Versão embutida e `--add-data` do binário na tarefa 9.** O caminho `_MEIPASS/"cli"` de `versao.py` e o
   `--add-data` do build ficaram para a tarefa dona do empacotamento nativo.
10. **Commits de movimento mistos ficam.** `ba61283` e `0d2e2de` misturam arquivamento de `IA.md` e remoção de
    READMEs de módulo com o movimento do código; separar exigiria reescrever o histórico da branch. A partir
    da tarefa 6, documentação e código vão em commits separados.
11. **`felixo_notion_mcp/__init__.py` exporta por `__getattr__` preguiçoso (PEP 562).** O launcher precisa
    abrir sem dependência instalada e a tarefa 7 o chama no mesmo processo; mantém `__all__` e todo nome
    público. O custo é que um erro de import só aparece no primeiro uso do nome (coberto por teste que
    importa todos os nomes de `__all__`).
12. **Três achados da CI corrigidos.** `permissions: contents: read` e `persist-credentials: false`; segundo
    passo do `pip-audit` avaliando os marcadores do Python 3.10; `conferir_wheel` exige `static/js/app.js` e
    todo asset que o `index.html` da SPA cita. O plano previa aceitar como lacuna os pins que só existem em
    Windows e macOS (`pywin32`, `pefile`, `macholib`, `colorama`, `tzdata`); como o `uv export` não tem opção
    de plataforma, a CI os extrai do mesmo arquivo e os audita por nome e versão num terceiro passo.
13. **A tarefa 11 foi autorizada pelo mantenedor** (instrução de 07/10: etapa completa, push, PR, CI, merge e
    apagar a branch). A renomeação do repositório ainda recebe um clique de confirmação imediatamente antes,
    porque afeta remotes de outros agentes e o canvas. O mantenedor também decidiu parar ao fim da etapa 1
    para avaliar antes de começar as etapas 2 a 4.
14. **A marca "Automações do Notion" fica na interface até a etapa 4.** O banner do menu
    (`api/launcher.py`), o `templates/tarefas.html` e a descrição do `pyproject.toml` seguem com o nome
    antigo, porque é a etapa 4 que troca a identidade pública publicada (nome da distribuição no PyPI,
    binários e Releases). O custo, se isso estiver errado, é ter telas locais com o nome antigo por uma etapa.

**Bugs achados e corrigidos na etapa.**

- **Token ausente virava "Erro interno".** A fábrica do cliente passou a levantar a `ImproperlyConfigured`
  própria da biblioteca (`RuntimeError`), mas a view capturava só a do Django; sem token, a resposta era "Erro
  interno inesperado" em vez da orientação para iniciar o app. A view captura as duas, com teste que usa a rota
  real sem token (`ed147b3`).
- **`REPO_RAIZ` congelado apontava para fora da pasta privada.** No binário (PyInstaller), `parents[3]` saía
  de `_MEIPASS` para a pasta que a contém (no Linux, a temporária do sistema, gravável por qualquer usuário),
  e um `.env` plantado ali seria carregado a cada execução; congelado, a raiz é a própria `_MEIPASS`
  (`2d3ee4c`).
- **O launcher não abria sem dependências.** Importar o pacote carregava `requests` pelo `__init__`,
  `_pacote_instalado()` era sempre verdadeiro e o `execv` trocava para um `.venv` sem checar se ele importava
  o pacote (`b8b5f5c`; Ruling 11).
- **O smoke do binário disparava o auto-update.** `tasks buscar-conteudo` não estava na lista de comandos
  isentos e chamaria a Release real, gravaria cache e poderia trocar o binário em teste; o smoke agora isola a
  variável de update e a pasta do usuário (`71d04ef`).
- **O retrato da CLI mudava entre versões do Python.** O argparse deriva `required` de posicionais por versão
  (até 3.12, `REMAINDER` e `*` saem obrigatórios; na 3.13, não), o que quebraria o teste de contrato na CI; o
  posicional é obrigatório se, e só se, o `nargs` não admite zero argumentos, e o JSON ficou idêntico em
  3.10, 3.11, 3.12 e 3.13 (`4d35afe`).
- **O launcher instalaria por nome uma distribuição que ninguém registrou.** Fora do checkout,
  `_comando_pip_projeto` montava `pip install felixo-notion-mcp[app]` e o Iniciar tudo o rodava sem perguntar;
  quem registrasse o nome no PyPI ganharia execução de código em quem instalou do código-fonte. Agora fora do
  checkout nada roda `pip`, o Iniciar tudo pergunta antes, e as mensagens apontam o checkout (`e457c02`).
- **O `update` ainda imprimia a receita por nome.** Achado pela revisão do item anterior:
  `_gerenciador_atualizacao` montava `pip install --upgrade`, `pipx upgrade` e `uv tool upgrade` a partir de
  `DISTRIBUICAO` em qualquer ambiente (o `.venv` do checkout inclusive), e `felixo-notion-mcp update` os
  imprimia. Nada era executado, mas era a mesma receita, e a varredura de mensagens não via o nome que vinha da
  constante. Fora do binário nativo, `update` descreve o ambiente e imprime a receita do checkout (`git pull` e
  `uv sync --all-extras`) ou, fora dele, que a distribuição ainda não está publicada e como instalar do
  código-fonte; no JSON `comando` é `null` e a receita vem em `instrucao`, com `executado` sempre `false`. A
  varredura passou a ler o AST e pega o comando montado a partir de `DISTRIBUICAO`. A asserção
  `pipx upgrade felixo-notion-mcp` de `test_cli_unificada.py` (citada em "Mudanças de propósito" abaixo) saiu
  por isso; os comandos por gerenciador voltam na etapa 4, quando o nome estiver publicado (`2c6e1a0`).
- **A instalação comum lia e gravava o `.env` e o banco uma pasta acima.** Numa instalação (wheel, pipx), a
  raiz de `core/config.py` caía em `<venv>/lib/pythonX.Y` em vez de `site-packages`, onde a CLI e o app antigos
  os guardavam; um `pipx upgrade` reaproveita o venv, e um token salvo pelo menu instalado sumia em silêncio.
  A raiz agora é a do checkout só se há `pyproject.toml` ali, e `site-packages` numa instalação (`8de2a28`).
- **A suíte podia mover um store de perfis real e carregava o `.env` real do checkout.** `_migrar_legado` usa
  `shutil.move`, e a fixture de isolamento não zerava `ARQUIVOS_LEGADOS`: um store antigo com tokens iria para
  uma pasta temporária do pytest, apagada no fim (reproduzido com um arquivo falso). Além disso, `notion_tasks`
  e o servidor MCP carregam o `.env` ao serem importados, na coleta, e o checkout principal tem um de verdade.
  O `conftest.py` zera os endereços legados e troca `carregar_env_file` antes da coleta por uma versão que
  pula o `.env` padrão (`e3e9b53`).
- **Também corrigidos:** teste de import preguiçoso com `parents[1]` que apontava para um `src` inexistente e
  era mascarado pela instalação editável (`a0c9cc9`); raiz do build nativo (`parents[1]` virou `parents[2]`
  ao sair para `scripts/empacotamento/`); wheel que passaria servindo página em branco por faltar o bundle da
  SPA (`conferir_wheel`); `npm audit` com três altas no `front/` (`d62a4e6`).

**Mudanças de propósito que parecem regressão.**

- **Asserções que mudaram de propósito:** os dois testes de faixa do `notion-starter` de `test_pyproject.py`
  viraram o contrato novo (nome `felixo-notion-mcp`, nenhuma dependência de `notion-starter`,
  `notion-workspace-app` ou `notion-automacoes`, e os executáveis apontando para funções que existem);
  em `test_cli_unificada.py`, `pipx upgrade notion-automacoes` virou `pipx upgrade felixo-notion-mcp`,
  `"notion-automacoes[app]"` virou `"felixo-notion-mcp[app]"` e `--version` prende o literal
  `notion-automacoes 0.6.0.dev0`; `test_versao_starter.py` compara `felixo_notion_mcp.__version__` com o
  `pyproject` (o pacote nasce em `0.6.0.dev0`); no launcher, o comando que reabre o menu é
  `-m felixo_notion_mcp.api.launcher` (rodar o arquivo por caminho quebra a biblioteca padrão) e o extra de
  instalação é `.[app]`, já que `[server]` deixou de existir.
- **Logger renomeado** de `notion_starter` para `felixo_notion_mcp` (Ruling 7): é mudança de comportamento
  para quem configurava o logger por nome. Nenhum código ou teste do repositório dependia do nome antigo.
- **Mensagens de execução** que ainda citavam `notion-starter` (instalação do extra de planilha, relatório
  DOCX, serviço ausente da CLI) passaram a citar `felixo-notion-mcp`, porque os textos antigos tratavam de
  uma distribuição que deixou de ser dependência. O serviço ausente agora diz "instalação quebrada" e
  aponta para o `doctor`. Nenhum teste dependia do texto antigo; quatro ganharam asserções que o prendem
  (`test_cli_copiar_corpo`, `test_cli_remover_coluna`, `test_relatorios_docx_import_preguicoso` e o novo
  caso do extra de planilha em `test_fonte_planilha`). As docstrings que citavam `notion_starter.*` como
  módulo atual passaram a citar o módulo real, pelo mapa da migração; as menções históricas deliberadas
  ("herdada do `notion_starter`", "tempo em que a CLI e o `notion-starter` tinham versões separadas")
  ficaram. Os apelidos locais `starter_properties` e `starter_schema` em `notion_tasks.py` e `server.py`
  seguem como estão (nome de variável, não texto).

**Refinamentos sobre a spec.**

- **`scripts/empacotamento/` em vez de `packaging/`** (spec 2.2). Uma pasta `packaging/` na raiz do
  `sys.path` esconderia a biblioteca `packaging`, da qual pip, hatch e pytest dependem. O Dockerfile do modo
  hospedado (etapa 3) fica na raiz, como o guia de deploy no Railway pede.
- **`sync.py` aposentado em vez de movido** (spec 2.3.3 mandava mover). Ele só sincronizava os módulos, que
  deixaram de existir; `criar_tarefas_investigadas_*.py` foi para `scripts/notion/`.
- **Sobras não colidentes mantidas** (spec 2.3.7). Só as pastas ignoradas que colidem com o layout novo
  (`cli/`, `front/`, `server/`, `src/`) são afastadas; `operacional.sqlite3`, `.notion-backups/` e `Arquivos/`
  continuam onde estão, ignoradas pelo git e sem colidir com nada.
- **`api/operations/` não nasce nesta etapa.** O app Django `operations` (modelos `Job` e `Lock`) foi para
  `repositories/operations/` com rótulo e tabelas preservados; o registro único de operações da spec 3.2 é da
  etapa 2.
- **Extra `[server]` virou `[app]`**; o modo hospedado (`[servidor]`) é da etapa 3. `core/origem.py` é novo e
  atende o `doctor` e o Status do menu.
- **A baseline do starter é 678, não 677:** o `IA.md` de 27/09 registrava 677 e a medição de 07/10 deu 678.
- **Itens do menu antigo do hub que saíram.** O `start_app.py` do hub tinha o "Usar" (guia, listar, opções e
  comando livre da CLI) e um editor de variáveis de ambiente (`GITHUB_CONTAS` e parecidas). Não foram
  portados: quem os usava passa a rodar a própria CLI (`felixo-notion-mcp` ou `notion-tasks`, com `guia`,
  `listar`, `opcoes` e `--help`) e a editar o `.env`, que tem o modelo em `.env.example`.
- **Estreitamento da spec 2.3.2 aceito na etapa 1.** A spec pedia "Configurar (perfis/chaves)" e "Status (o
  doctor)". O Configurar do menu define só o token do Notion e o database de tarefas (os perfis são da CLI:
  `felixo-notion-mcp auth` ou `notion-tasks perfis`), e o Status mostra o estado do ambiente e de onde o pacote
  é importado, sem rodar o `doctor` inteiro, que fica na CLI. A documentação (`README.md`, `start_app.py`,
  `docs/QUALIDADE.md`, `AGENTS.md`) descreve o menu assim.

**Limites e o que não mudou.**

- O binário nativo foi **construído e testado só em Linux x64** (Python 3.13, PyInstaller 6). Windows e macOS
  (x64 e arm64) passam pela CI de testes pela primeira vez na tarefa 11, e o build e o smoke nativos nesses
  sistemas ficam para a CI de release da etapa 4. Detalhes do build real na entrada "Empacotamento nativo
  aponta para o pacote único" (commit `0811ea1`), logo acima.
- Os **pacotes publicados no PyPI não mudam** até a etapa 4: `notion-automacoes` `0.5.0`, `notion-starter` e
  `notion-workspace-app` seguem como estão, e os assets dos binários continuam `notion-automacoes-<alvo>`.
  `REPOSITORIO_GITHUB` do atualizador nativo também não mudou.
- Código sem uso até a etapa 2: `_servico_do_starter` e as 8 chamadas (Ruling 8). Dívida herdada, para a
  revisão final: `domain/tasks.py` importa `integrations.notion_client` (domínio dependendo de integração); o
  teste de arquitetura da spec 3.1 é da etapa 2.
- Pendência aberta: `mcp start` no binário nativo usa `sys.executable -m`, padrão herdado do código antigo que
  não funciona em PyInstaller onefile; não foi verificado em build.
- **O nome `felixo-notion-mcp` no PyPI precisa ser reivindicado cedo.** Um *pending publisher* do Trusted
  Publishing **não reserva** o nome: quem registrar `felixo-notion-mcp` antes da etapa 4 passa a ser o dono dele
  (em 07/10/2026 a consulta ao PyPI ainda dava 404). Enquanto isso, nada no código instala a distribuição por
  nome: o launcher só instala em modo editável dentro de um checkout, e as mensagens apontam o extra e o
  checkout (`uv sync --all-extras` ou `pip install -e ".[app]"`). A publicação da `0.6.0` da etapa 4 depende de
  o nome ser do projeto.
- Guias antigos de `docs/` que não estavam no escopo desta tarefa (`CONTRATOS.md`, `PLANO.md`, `AGENTES.md`,
  `INTEGRACOES.md` e parecidos) ainda citam `server/`, `cli/` e `notion_starter` do tempo dos módulos; o
  caminho de hoje está na tabela origem → destino de `docs/ARQUITETURA.md`. Atualizá-los fica para uma
  tarefa própria. Já foram corrigidos `INFRA.md` e `MCP.md`, que mandavam entrar em `modules/`.

**Como validar:** `uv sync --locked --all-extras`, `uv run ruff check .`, `uv run python -m pytest`, e
`uv run felixo-notion-mcp doctor` para ver de onde o pacote está sendo importado.

## [2026-10-10] Validação dos binários nativos em máquina limpa: dois defeitos de distribuição medidos

**Contexto.** A task "validar os 4 binários nativos 0.4.0 em máquinas/VMs limpas sem Python" pedia provar que
os binários da Release rodam fora do runner que os constrói. O smoke da release roda no mesmo runner do build,
que tem Python e a glibc mais nova, e ainda define `PYTHONIOENCODING`; ele não enxerga o que um usuário encontra.

**O que entrou.** `scripts/empacotamento/validar_binario_limpo.sh` (Linux e macOS) e
`validar_binario_limpo.ps1` (Windows) rodam sem instalar nada: conferem o SHA-256 publicado, a ausência de
Python no `PATH` e executam `--version`, `--help`, `tasks --help`, `doctor` e `--json doctor` numa pasta de
usuário descartável. O workflow manual `.github/workflows/validar-binarios.yml` roda os scripts em contêineres
mínimos (seis distribuições Linux, sem rede), em contêineres Server Core 2022 e 2025 e nos runners macOS 14 e 15
(ARM) e 15 (Intel). A tag e o repositório da Release são entradas do workflow.

**O que foi medido** (runs `38102477673` para a `v0.5.0` e `38102479991` para a `v0.4.0`, mesmo resultado):

- macOS Intel e ARM: os cinco comandos saem com código 0. O binário tem assinatura *ad hoc*; com o atributo de
  quarentena, `spctl` responde `rejected`. Pelo terminal ele roda mesmo em quarentena.
- Windows Server 2022 e 2025 sem Python: quatro comandos passam; **`doctor` sai com código 2** e
  `'charmap' codec can't encode character '✓'` quando a saída é capturada. A fachada
  (`api/cli/unificada.py`) não força UTF-8 na saída; só `notion_tasks.py` faz isso. O smoke não pega porque
  define `PYTHONIOENCODING=utf-8`.
- Linux: passa em Ubuntu 24.04, Debian 13 e Fedora 42. **Falha em Ubuntu 22.04, Debian 12 e Rocky 9** com
  `GLIBC_2.38 not found`: o binário é construído em `ubuntu-24.04` e herda a glibc dele.

**Limitações.** Os runners do macOS trazem `/usr/bin/python3`; lá não existe máquina "sem Python", e o que se
mediu foi a execução com `PATH` mínimo e ambiente vazio. O aviso do SmartScreen e a janela do Gatekeeper só
aparecem numa sessão com tela, ao abrir pelo Explorer ou pelo Finder: não foram vistos. Os dois defeitos e a
conferência com tela viraram tasks; nenhum foi corrigido aqui, porque a correção só se prova numa Release nova,
que é da etapa 4.

**Como validar:** `gh workflow run validar-binarios.yml -f tag=v0.5.0` e ler o resumo do run; num Linux local,
`docker run --rm --network none -v "$PWD/bin:/b:ro" -v "$PWD/scripts/empacotamento:/s:ro" debian:12 sh
/s/validar_binario_limpo.sh /b/notion-automacoes-linux-x64 /b/notion-automacoes-linux-x64.sha256`.

## [2026-10-19] Dependências atualizadas e servidor MCP migrado para o SDK `mcp` 2.x

Registrado pelo agente "Atualização da lib" (canvas do Felixo AI Core).

**Contexto.** O pedido teve três partes: (1) migrar o SDK `mcp` de 1.30 para 2.x; (2) atualizar
as demais dependências, Python e `front/`, sem trocar de major; (3) atualizar a cópia da lib que o
Felixo AI Core e a CLI usam. Antes de mexer, o gate estava verde: ruff limpo e 1771 testes
passando, 4 pulados.

**O que entrou**, um commit por lote:

- `e06cf28`: `front/package-lock.json` dentro das faixas (vite 8.3.4, oxlint 1.89.0, tailwindcss
  4.3.3, lucide-react 1.59.0 e outros). `npm audit`: 0 vulnerabilidades. O oxlint 1.89 traz a
  regra `react(set-state-in-effect)`, que aponta 3 avisos em código que já existia; eles não
  bloqueiam (o lint sai com código 0).
- `8f97110`: `uv.lock` dentro das faixas (pydantic 2.14.1, starlette 1.9.0, certifi, filelock,
  platformdirs, pluggy, pycparser). Nenhuma delas é importada direto pelo código.
- `3d9c020`: ruff 0.16.10 → 0.17.1. As quebras da 0.17 (Python padrão 3.11, conjunto padrão de
  regras) não alcançam este projeto, que declara `target-version` e `select` no `pyproject.toml`.
- `53dd522`: `tests/api/mcp/test_mcp_stdio.py`, um teste de contrato que sobe o servidor por
  `stdio` e conversa em JSON-RPC cru, sem o SDK do lado do cliente. Entrou e passou ainda no
  1.30, para servir de rede para a migração.
- `f37db16`: `mcp>=2.3,<3` e lock em 2.3.0. `FastMCP` virou `MCPServer`, as anotações passaram
  para snake_case no Python (no fio continuam camelCase) e o `serverInfo` anuncia a versão do
  pacote. O 1.x anunciava a versão do SDK, e o 2.x anunciaria vazio.
- `b2abb70`: `docs/MCP.md` com o SDK 2.x, as duas eras do protocolo e o teste de stdio.

**Decisão: falha prevista sai como `ToolError`.** O teste de stdio pegou uma regressão que os
testes antigos, que chamam as funções Python direto, não viam. No SDK 2.x só a mensagem de um
`ToolError` chega ao modelo. Qualquer outra exceção vira `Error executing tool <nome>`. Com isso,
o motivo da recusa (`'page_id' e obrigatorio`, `Servidor MCP nao configurado corretamente.`)
tinha sumido. `_executar` agora levanta `EntradaInvalidaError` (`ToolError` + `ValueError`) e
`FalhaDaFerramentaError` (`ToolError` + `RuntimeError`), então quem chama as funções direto
continua vendo os tipos de antes. Erro inesperado continua sendo `RuntimeError`, que o SDK trata
como queda: o traceback fica no log do servidor e o modelo não recebe detalhe interno. Esse
caminho ficou assim de propósito: um `ToolError` registraria o erro sem traceback. Com a correção
desfeita, os 3 testes novos de erro falham.

**Item 3: a cópia que o AI Core usa já é este checkout.** O código do AI Core não chama a lib:
o bloco "Tarefas Notion" fala direto com a API do Notion (`notion-client.cjs`), e o MCP do Notion
ainda é `planned` no catálogo. Os agentes chamam `notion-tasks` pelo `PATH`, e o único
`notion-tasks` desta máquina é o atalho `~/.local/bin/notion-tasks.cmd`. Ele roda
`<checkout>/.venv/Scripts/python.exe -m felixo_notion_mcp.api.cli` com
`PYTHONPATH=<checkout>/src`. Não há cópia em pipx, em `uv tool` nem binário baixado. Atualizar a
cópia é, portanto, manter o `.venv` em dia: `uv sync --locked --all-extras` depois de cada
mudança de lock, como foi feito em cada lote. Depois da atualização, o atalho rodou
`notion-tasks --json listar` (2054 tarefas) e `opcoes` contra o Notion real, só leitura, e
importa `mcp` 2.3.0 do `.venv`. Ninguém sabe quem criou o atalho: nenhum dos dois repositórios
tem script que o escreva.

**Validação.** Suíte inteira com o SDK 2.3: 1782 testes passando, 4 pulados (as 1771 de antes
mais 11 novos). Testes de `tests/api/mcp/` em Python 3.10, 3.11 e 3.13. O cliente oficial do SDK
2.x conectou por `stdio` nas duas eras: `2026-07-28` no modo `auto` e `2025-11-25` no modo
`legacy`, com 18 ferramentas. O teste de stdio cobre `2025-06-18`. O Streamable HTTP respondeu ao
`initialize` em `127.0.0.1:8000/mcp`. O `pip-audit` sobre o lock exportado, inclusive os pins por
plataforma, não acha vulnerabilidade conhecida, e o uv 0.12.13 da CI aceita o lock
(`uv lock --check`).

**Binário nativo Windows.** O build com o SDK 2.3 passa, e o pacote inclui `mcp.server.mcpserver`
e os validadores `mcp_types._v2025_11_25`/`_v2026_07_28`. No `smoke_native.py`, passam
`--version`, `--help` e `tasks --help`, e o `--json doctor` responde `ok: true`. O smoke falha na
conferência do texto `binário nativo`: o binário escreve `·` e `á` fora de UTF-8, mesmo com
`PYTHONIOENCODING=utf-8`, e o texto chega corrompido.
Não ficou provado se a falha já existia antes da migração: um build de comparação a partir de
`3d9c020` (antes do SDK 2.x) foi interrompido no meio, a pedido, para fechar a sessão. A suspeita
é que seja anterior: a conferência não passa pelo SDK, e o binário Windows do pacote único nunca
tinha passado por este smoke (ver a entrada de 2026-10-07). Para fechar a dúvida, rode o mesmo
build e o mesmo smoke em `3d9c020`. A chamada `mcp start` no binário continua sem funcionar
(`sys.executable -m` em onefile, pendência de 2026-10-07).

**Limitações e pendências.**

- Numa das rodadas da suíte, com a CPU disputada pelo `npm update`, um teste falhou perto de 85% e
  a execução estourou o prazo antes de mostrar qual era. Pela posição, era um dos testes de
  `test_services_historico_repositorios.py`, que rodam `git` de verdade. A rodada seguinte, com o
  mesmo lock, passou inteira, e esse arquivo passa isolado. Fica registrado como intermitente sob
  carga, sem teste identificado.
- Ficam para uma atualização própria, por serem major: React e React DOM 19, `@types/react` e
  `@types/react-dom` 19 e framer-motion 14.
- Os 3 avisos de `react(set-state-in-effect)` no `front/` (`use-tarefas.js`, `use-exploracao.js`,
  `tarefa-form.jsx`) pedem revisão dos efeitos com verificação visual. Não foram tocados.
- Confirmado de novo: neste caminho com acento, o `.venv` não importa o pacote sem `PYTHONPATH=src`
  (o `.pth` editável não resolve). Já existe task no Notion para isso. O teste de stdio contorna
  passando ao processo filho a pasta de onde o próprio teste importou o pacote.
- `felixo-notion-mcp doctor` sem `PYTHONUTF8=1` ainda quebra com `charmap` no Windows. É o
  defeito medido em 2026-10-10 e não tem relação com esta atualização.

**Como validar:** `uv sync --locked --all-extras`, `uv run ruff check .`,
`uv run python -m pytest` (no Windows, neste caminho, com `PYTHONPATH=src` para os comandos fora do
pytest) e, só para o contrato do MCP, `uv run python -m pytest tests/api/mcp/test_mcp_stdio.py`.
No `front/`: `npm ci`, `npm run lint`, `npm run build` e `npm audit --audit-level=high`.

## [2026-10-20] Pendência: scripts da biblioteca ainda não são módulos do pacote

Registrado pelo agente "Atualização da lib" (canvas do Felixo AI Core).

**Contexto.** As importações de rapha.land (15 artigos, MIT) e akitaonrails.com (817 posts,
CC BY-NC-SA 4.0) para a database Books produziram ferramentas novas. Parte entrou no pacote; parte
ficou como script solto em `scripts/notion/`.

**Já no pacote:** comando `aparencia` (domain/services/CLI); `garantir-coluna --opcoes`; leitor de
colunas `files` em `domain/readers.py`.

**Ainda fora do pacote (dívida):**

- `scripts/notion/importar_artigos_para_biblioteca.py`: dedup pela URL da fonte, completa sem apagar,
  anexos, aparência, paralelo. Chama a CLI por subprocesso (`python -m felixo_notion_mcp.api.cli`),
  não os serviços.
- `scripts/notion/blog_hugo_para_biblioteca.py` + `scripts/notion/mapas/akitaonrails.json`: posts de
  blog Hugo em PDFs e rascunhos (tags pela taxonomia, categorias, capas).
- `scripts/notion/artigo_para_pdf.py`: Markdown em PDF via Edge/Chrome headless, licença MIT/CC,
  redução de imagens.
- Os dois de PDF dependem de `markdown`, `pyyaml`, `pillow` e `certifi`, declarados só no PEP 723.
- Nenhuma dessas operações nem `aparencia` existe como ferramenta MCP.

**Plano proposto (não executado, a pedido):** caso de uso de importação em `services/` usando o
`NotionClient` direto; geração de PDF em `integrations/` com extra opcional `[biblioteca]`; leitura de
blog Hugo em `services/` com o mapa como configuração; comandos CLI e ferramentas MCP
(`notion.set_page_appearance`, `notion.import_articles`), atualizando o teste de contrato que hoje
espera 18 ferramentas; scripts viram atalhos finos. Por mexer em várias camadas, fazer numa branch
própria.

**Armadilhas aprendidas:** plano gratuito do Notion aceita até 5 MiB por arquivo; `cmd.exe` quebra
argumentos com `"` e `&` (nunca chamar a CLI pelo `.cmd`); o Notion aceita até 100 opções por
requisição de schema; posts do mesmo dia e mesmo título precisam de nome de arquivo único; arquivos
com quebra `\r\n` contaminam caminhos lidos no Git Bash.

## [2026-10-20] Biblioteca vira módulos do pacote (resolve a pendência anterior)

Registrado pelo agente "Atualização da lib". Branch `refactor/biblioteca-em-modulos`.

**O que mudou.** Os scripts de `scripts/notion/` usados nas importações de rapha.land e
akitaonrails.com viraram módulos em camadas, com CLI e MCP:

- `integrations/pdf.py` (Markdown em PDF via Edge/Chrome), `integrations/imagens.py` (reduzir,
  comprimir até caber, gerar capa original com Pillow), `integrations/web.py` (feed, sitemap,
  extração do miolo do artigo) e `GitHubClient.listar_arvore`/`ler_arquivo`;
- `services/downloads.py` (cache, retentativa, limite), `services/coleta.py` (descobrir artigos
  de um site; baixar uma pasta de um repositório), `services/traducao.py` (Markdown em pedaços
  pelo `ProvedorIA`, código intacto), `services/organizacao.py` (taxonomia, tags, mapas de
  categoria), `services/blog_hugo.py` (sem argparse: `OpcoesLote` + `gerar_lote`) e
  `services/biblioteca.py` (gravar sem duplicar usando os serviços, sem subprocesso nem shell);
- `services/aparencia.py` comprime a imagem local que passa do limite de upload;
- CLI: `coletar-artigos`, `artigo-pdf`, `traduzir`, `gerar-capa`, `ajustar-imagem`,
  `blog-para-biblioteca`, `importar-artigos` (em `api/cli/biblioteca.py`);
- MCP: `notion.set_page_appearance`, `discover_articles`, `extract_article`,
  `translate_markdown`, `article_to_pdf`, `generate_cover`, `import_articles` (25 ferramentas).

**Decisão.** A ferramenta não verifica nem bloqueia por licença de conteúdo: quem usa decide e
assume (pedido do dono do projeto). O PDF aceita um aviso de licença opcional no rodapé.

**Dependências.** Extra opcional `[biblioteca]`: markdown, pyyaml, pillow. PDF exige Edge ou
Chrome. Tradução usa a chave do OpenRouter que o projeto já lê do ambiente.

**Removido.** `scripts/notion/importar_artigos_para_biblioteca.py` (agora `importar-artigos`).
## [2026-10-20] Database "Registro diário" na HOME e opções de select no `criar-database`

Registro do agente *Organização* (canvas).

**Estado:** concluído pela API; três passos que só a interface faz ficaram com a pessoa.

- Criado o database inline **Registro diário** (`3ff91f95-497e-81e4-b31d-d7358e13a62b`,
  data source `3ff91f95-497e-8107-8e6c-000b7f1d3744`) na HOME, sob um tópico novo
  `## Registro diário` (divisória + título, como os outros tópicos). Ícone 📔, descrição,
  `unique_id` com prefixo `DIA` e as 10 colunas do pedido, conferidas com `schema`.
- **Feature:** `schema_propriedade` (e, por ela, `criar-database --prop`) aceita opções em
  `select`/`multi_select`: `"Banho=select:Sim,Não"`. Antes, a coluna nascia sem opções e
  a primeira escrita é que as inventava. Testes em `tests/domain/test_properties.py`.
- Manifesto do modelo **Dia padrão** em `scripts/notion/registro_diario/` (validado com
  `modelos preencher --dry-run`).

**Não dá pela API** (versão 2022-06-28 do cliente; já medido antes para modelos): criar
visualização (calendário por `Data`), definir ordenação da view, criar modelo nativo e
marcá-lo como padrão. **Próximo passo, pela interface:** adicionar a view Calendário por
`Data`, ordenar a tabela por `Data` decrescente, clicar em "Novo modelo" sem digitar nada e
rodar `notion-tasks modelos preencher 3ff91f95-497e-81e4-b31d-d7358e13a62b --manifesto
scripts/notion/registro_diario/modelos.json`; depois marcar "Dia padrão" como padrão.

### [2026-10-20] Continuação — ordenação pela Views API; modelo nativo aguardando o cookie

- **Medido (API `2026-03-11`):** `POST /pages` com `is_template` → 400 ("should be not
  present"); `POST /data_sources/{id}/templates` → 400 `invalid_request_url`. O MCP oficial
  do Notion também não tem ferramenta que crie modelo (só lista e aplica). Criar modelo e
  definir o padrão continua possível **só** pela API interna do app web (`/api/v3`,
  cookie `token_v2`). A pessoa escolheu esse caminho, num módulo isolado com o cookie só
  por variável de ambiente (`NOTION_TOKEN_V2`).
- **Feito:** `NotionClient.listar_views/obter_view/atualizar_view` (constante
  `NOTION_VIEWS_VERSION`), serviço `services/views.py` e comando `ordenar-view`, que
  confere por releitura. Aplicado: view "Tabela" (`3ff91f95-497e-816d-bdec-000cf3894482`)
  do Registro diário ordenada por `Data` decrescente. A releitura devolve a propriedade
  **pelo ID** (`PWK]`), não pelo nome, por isso a conferência compara direção e quantidade.
- **Estado: aguardando a pessoa.** O pedido do cookie pelo painel foi dispensado. Sem
  `NOTION_TOKEN_V2` no `.env` não dá para medir o formato da transação interna (em
  especial onde o Notion guarda o modelo padrão), e escrever esse módulo sem medir seria
  adivinhar. Próximo passo, com o cookie: medir com `syncRecordValues` num database que já
  tem modelo padrão (Ideias criativas), escrever `integrations/notion_interno.py` + comando,
  criar o "Dia padrão" e preenchê-lo com `modelos preencher` (manifesto em
  `scripts/notion/registro_diario/`).
- **Decisão (mesmo dia):** a pessoa preferiu não passar o cookie nem configurar o MCP do
  Chrome (não está neste perfil do Claude; `claude mcp list` vazio). Ela cria o modelo em
  branco pela interface e o agente preenche com `modelos preencher`. O módulo de API
  interna fica **fora do escopo** por ora.
- **Defeito corrigido:** `modelos listar` devolvia os exemplos de `inventario`,
  `baixar-corpos` e `buscar-conteudo` dentro do resultado: uma substituição em massa
  (`055317c`) os tirou de `EXEMPLOS_GUIA` e os colou no `return`. Voltaram para o guia, e
  o teste agora trava as chaves do resultado.
- **Retrato da CLI:** `ordenar-view` foi **acrescentado** a `tests/contrato/retrato_cli.json`
  (só inserção; nenhuma linha de comando antiga mudou). O retrato guarda o que não pode
  quebrar, e comando novo é acréscimo, não regressão.
- **Modelo preenchido:** a pessoa criou o modelo em branco e `modelos preencher` o
  transformou em **Dia padrão** (`3ff91f95-497e-800c-b600-ea11a7d596fc`): `Status do dia =
  Aberto`, opcionais vazias, corpo do pedido. Conferido relendo com `conteudo`. O título do
  modelo é o próprio nome ("Dia padrão"), porque no Notion o nome do modelo **é** a coluna
  de título; cada dia novo sobrescreve com `DD-MM-AAAA`.
- **Estado final:** concluído, exceto **marcar "Dia padrão" como modelo padrão**, que fica
  com a pessoa (⋯ do modelo → Definir como padrão). A API não faz isso. Para conferir:
  `notion-tasks --json modelos listar 3ff91f95-497e-81e4-b31d-d7358e13a62b` → `"padrao": true`.
- **Modelo preenchido:** "Dia padrão" (`3ff91f95-497e-800c-b600-ea11a7d596fc`) criado em branco
  pela pessoa e preenchido por `modelos preencher` (a rodada interrompida já tinha gravado; a
  seguinte respondeu `ja_existia`). Relido: nome, `Status do dia = Aberto`, corpo completo.
  **Estado final:** concluído, exceto marcar o modelo como padrão (`is_default` ainda
  `false`), que só a interface faz — aguardando a pessoa.
- **Concluído (2026-10-20):** a pessoa marcou "Dia padrão" como padrão; relido pela API com `is_default: true`.

### [2026-10-20] Registro diário preenchido de 16/10 a 20/10

- **Fontes:** database Relatórios diários (`62971953-ca6e-4aaa-97c7-320e0cfd4ae7`) para 16 e 17/10;
  commits do GitHub da conta (`gh api search/commits`) para 19 e 20/10. O repositório do
  MeuEcoo Mídia não é acessível por esta conta do `gh`; para ele valem só os relatórios.
- **Criados:** 16-10 (DIA-2), 17-10 (DIA-3), 19-10 (DIA-4) como `Encerrado`; 20-10 (DIA-5) como
  `Aberto`, com o resumo em branco para a pessoa fechar o dia. **18/10 não tem linha:** sem
  relatório e sem commit, criar seria inventar. Horas, sono, banho e produtividade ficaram
  vazios: os blocos de trabalho dos relatórios se sobrepõem (agentes em paralelo), então somar
  seria estimar. Só `Projetos pessoais = Sim`, que tem evidência.
- **Classificação (do agente, revisável):** felixo-blog e Felixo-Notion-MCP em Projetos pessoais;
  MeuEcoo Mídia e crm-solar-prototipo em Tarefas de trabalho.
- **Atenção:** este checkout está 35 commits atrás de `origin/main`, que já tem
  `garantir-coluna --opcoes` e ajustes no retrato da CLI (commits de 20/10, 01:55–02:13). As
  mudanças locais desta sessão (opções em `criar-database`, `ordenar-view`, correção de
  `modelos listar`) **não foram commitadas** e precisam ser reconciliadas com esse trabalho antes
  do commit. **Estado:** preenchimento concluído; reconciliação de código aguardando a pessoa.
- **Horas estimadas (pedido da pessoa, mesmo dia):** relatório → união dos blocos por área, sem
  contar duas vezes a sobreposição; só git → sessões de commits (intervalo de mais de 2 h abre
  sessão nova) + 30 min antes do primeiro commit. Gravado: 16/10 5.4 trabalho / 8 pessoal;
  17/10 1.6 / 0.1; 19/10 — / 3.5; 20/10 0.5 / 6.7 (parcial). Cada dia diz nas Anotações que
  as horas são estimadas e como. `Acordei às`, `Sono`, `Banho` e `Produtividade` continuam
  vazios: nenhuma fonte os indica (o primeiro commit não é hora de acordar). **Estado:** concluído.
- **Rotina estimada (pedido da pessoa):** Acordei às = primeira atividade − 1 h (16: 10:00, 17:
  10:20, 19: 13:30); Sono = última atividade da véspera + 30 min até acordar, só quando a véspera
  tem registro e o resultado é plausível (17: 10.5 h; 16 e 19 sem véspera registrada); Produtividade
  por horas no dia (≥ 7 h Alta, 3–7 h Média, < 3 h Baixa): 16 Alta, 17 Baixa, 19 Média, 20 Alta.
  20/10 ficou sem hora de acordar e sem sono: commits desde 00:59 com pausas de ~2 h tornam a
  noite ambígua. Banho vazio (nenhuma fonte). Critérios anotados em cada dia. **Estado:** concluído.
- **20/10:** a pessoa informou que acordou às 08:20; sono estimado em 1.6 h (06:43–08:20, depois dos commits da madrugada até 06:13).
- **19/10:** Banho = Sim (informado pela pessoa). Os outros dias continuam vazios, sem informação.

## [2026-10-20] Scripts da sessão "Registro diário" viram módulos (CLI e MCP)

Agente *Organização* (canvas). **Estado:** concluído.

- **O que eram scripts e virou módulo:** busca de commits no GitHub →
  `GitHubClient.buscar_commits`; união de intervalos, sessões de commits, acordar, sono e
  produtividade → `domain/rotina_diaria.py`; criação do dia sem duplicar, leitura dos
  relatórios, estimativa e aplicação só nos vazios → `services/registro_diario.py`; corpo do
  "Dia padrão" (antes em `scripts/notion/registro_diario/`) → `CORPO_DIA_PADRAO`. Expostos em
  `registro-diario garantir|estimar` na CLI e em `notion.sort_view`,
  `notion.ensure_daily_log_day` e `notion.estimate_daily_log` no MCP.
- **Defeitos que os testes e a validação com dados reais pegaram:**
  1. **A busca de commits do GitHub filtra datas em UTC.** O commit `cce0940`, às 22:06 de
     15/10 (−03:00), aparecia como do dia 16 na listagem por dia feita à mão. Por isso a
     afirmação desta sessão de que "a noite de 15/10 não tinha registro" estava **errada**: o
     sono de 16/10 é estimável (11.9 h). `estimar_periodo` pede um dia a mais e agrupa pelo
     fuso do próprio commit.
  2. **Conta manual errada:** o sono de 17/10 gravado à mão (10.5 h) era 10.9 h
     (23:23 → 10:20).
  3. O aquecimento de 30 min de um commit à 00:00 começa na véspera: atividade que começa no
     dia anterior também é noite estendida, não hora de acordar.
  4. "Meu Ecoo Midia" (relatório) não casava com o termo `MeuEcoo`: a área compara nomes sem
     caixa, espaço, hífen nem sublinhado.
- **Integração com `origin/main`:** o checkout estava 35 commits atrás. O `garantir-coluna
  --opcoes` que chegou montava o schema na camada de API; agora ele e o `criar-database
  --prop "X=select:A,B"` usam a mesma regra do domínio (`schema_propriedade(opcoes=)`). O
  teste do retrato da CLI de `origin/main` já aceita subcomando novo, então a edição local
  no `retrato_cli.json` foi descartada.
- **Beco sem saída registrado:** criar modelo nativo e marcá-lo como padrão não existe na API
  pública (`2026-03-11`: `is_template` → 400; `POST /data_sources/{id}/templates` →
  `invalid_request_url`) nem no MCP oficial do Notion. Só a API interna do app web (cookie
  `token_v2`), que a pessoa preferiu não usar.

### [2026-10-20] Toggle pelo Markdown e organização do dia por repositório

- **Pedido da pessoa:** no Registro diário, um título (`###`) por repositório; assuntos do
  mesmo repositório ficam em toggles (`>`), não em subtítulos repetidos ("MeuEcoo Mídia —
  Cobrança", "MeuEcoo Mídia — Afiliados"…), que deixavam a página confusa.
- **Feature:** `markdown_para_blocos` transforma `> título` **seguido de linhas recuadas** em
  toggle com essas linhas dentro (o mesmo `>` que cria toggle na interface). `> texto` sem
  linhas recuadas continua citação, então nenhum Markdown antigo muda de significado. A
  leitura devolve o toggle como `> texto` com os filhos recuados, e a reescrita refaz o
  toggle. Profundidade: toggle → tarefa → passo cabe nos 2 níveis por requisição da API.
- **Aplicado:** página de 20-10-2026 com as 18 tarefas do dia; MeuEcoo Mídia em 6 toggles
  (Cobrança, Afiliados, Login e acesso, Zernio e redes sociais, Produto, Comunicação).
  **Estado:** concluído; aguardando a pessoa confirmar o repositório "WhatsApp Agents".
- **Defeito pego no uso (mesmo dia):** ao mover o WhatsApp Agents para Tarefas de trabalho
  (é repositório privado do trabalho, como o MeuEcoo; por isso não aparecia no `gh`), o
  `escrever --substituir` **preservou** os 6 toggles antigos e duplicou a seção no topo,
  porque `toggle` ainda estava em `TIPOS_NAO_RECRIAVEIS`, de quando o Markdown não o
  recriava. Os 6 duplicados foram apagados (arquivados, restauráveis) e toggle entrou em
  `TIPOS_RECRIAVEIS`: toggle só de texto sai e volta na reescrita; com imagem, database ou
  outro não recriável dentro, a regra de contêiner preserva o toggle inteiro. **Estado:**
  concluído.

### [2026-10-21] Pendências do dia anterior viram o comando `registro-diario pendencias`

- **Pedido da pessoa:** criar a página de 21-10-2026 no Registro diário (acordou 07:40, sem
  banho, dormiu 02:00, começando o trabalho) e passar para ela tudo o que ficou pendente em
  20-10-2026, no mesmo padrão (título por repositório, toggles por assunto).
- **Decisão: cópia bloco a bloco, não Markdown.** A escrita por Markdown grava no máximo
  2 níveis por requisição e achata o resto (`MAX_NIVEIS_ANINHADOS`), e o dia tem 4: toggle →
  tarefa → passo → nota. O gravador do `copiar_corpo` já anexava os filhos fundos depois, no
  bloco criado; o miolo virou `copiar_blocos` para gravar uma árvore já filtrada.
- **Regra** (`domain/pendencias_do_dia.py`): tarefa sem check vai inteira, com os passos
  feitos e as notas, porque dizem onde ela parou; toggle vai só com as pendentes e some sem
  nenhuma; título de repositório só entra com pendência embaixo; as três seções de tarefas
  ficam sempre; anotações e resumo ficam na origem.
- **Serviço** (`levar_pendencias`): sem origem, usa o último dia antes (maior `Data`
  anterior); nunca duplica o dia; recusa origem fora do modelo antes de criar; se a escrita
  falha no meio, manda a linha nova para a lixeira, para a repetição funcionar. Bordas:
  `registro-diario pendencias` na CLI e `notion.carry_over_daily_log` no MCP.
- **Aplicado e validado:** a página de 21-10-2026 foi criada primeiro por um script
  descartável, conferido linha a linha com o dia 20 (só saíram CRM Solar e Felixo Notion
  MCP, todas concluídas; 19 tarefas levadas; corrigido "opçãoer" → "opção"). Depois do
  comando pronto, um `--dry-run` real para 22/10 achou o dia 21 sozinho e a prévia bateu com
  a seção de tarefas da página (201 linhas idênticas).
- **Ambiente (não corrigido):** o `.venv` está em Python 3.11, que lê o `.pth` do pacote
  editável na codificação do Windows; com o caminho acentuado (`Programação\…\Repositórios`),
  o `src` some do `sys.path` e `uv run notion-tasks` dá `ModuleNotFoundError`. O pytest não
  sente (`pythonpath = ["src"]`). Contorno usado: `PYTHONPATH=src`. Correção: recriar o
  `.venv` com Python 3.13 ou mais novo, que lê `.pth` em UTF-8.
- **Estado:** concluído. Em aberto com a pessoa: se tarefa sem check com todos os passos
  marcados (as duas da Zernio em 21/10) deve passar adiante.

### [2026-10-21] Scripts que viram módulo: o mapa do workspace

- **Pedido da pessoa:** verificar quais scripts do repositório podem virar módulo. Levantamento:
  `examples/coletar_mapa.py` + `gerar_arvore_html.py` (mapa do workspace) e
  `scripts/notion/criar_tarefas_de_rascunhos.py` + `verificar_…` (tarefas a partir de
  rascunhos). Ficam como script: os lotes únicos com dados no código (`scripts/notion/`
  datados e do monólito), `scripts/migracao/` (migração concluída), `scripts/empacotamento/`
  (build e CI), os demais `examples/` (documentação da biblioteca) e o `start_app.py`.
- **Defeito encontrado (pela leitura do código):** a opção "Mapear workspace" do menu rodava
  os dois exemplos por `subprocess`, mas o wheel não leva `examples/` (só o sdist). Instalado,
  `REPO_RAIZ` é o `site-packages`, então a opção chamava um arquivo inexistente.
- **Feito:** `services/mapa_workspace.py` (`coletar_mapa`, `montar_mapa`, `gerar_html`,
  `gravar_mapa`), movido sem mudar comportamento: mesma contagem por `consultar_database`
  (falha vira `-1`) e o mesmo HTML. O `mapear` ganhou `--saida` e `--html` (flags opcionais,
  reaproveitam a busca do resumo); o menu chama o serviço e grava na pasta atual. Os dois
  exemplos saíram.
- **Validação:** suíte inteira verde; `mapear --saida --html` no workspace real: 5.730 itens,
  118 databases todos contados, HTML de 1,35 MB, 143 s.
- **Observado e não mexido:** a opção "Rodar exemplo" do menu também roda `examples/` e tem o
  mesmo problema fora do checkout; como o propósito dela é demonstrar exemplos, ficou.
- **Estado:** concluído. Próximo: `criar_tarefas_de_rascunhos.py` vira `importar-tarefas`.

### [2026-10-21] Scripts que viram módulo: rascunhos de tarefas viram `importar-tarefas`

- **Pedido da pessoa:** a segunda conversão do levantamento. Decisões dela: formato
  **genérico** (`propriedades` conferidas pelo schema, `lote.json` com as comuns) e cabeçalho
  de sessão **no `.md`** (o módulo não inventa texto). O formato antigo (etapa, esforço,
  prioridade, tipo, repositório fixos) deixou de ser aceito.
- **Feito:** `domain/schema.problemas_de_valores` (extraída da biblioteca, que passou a usá-la),
  `domain/rascunhos_de_tarefas.py` (validar, `chave:x` vira link, arestas, rodadas, seção),
  `services/importacao_tarefas.py` (carregar, importar em etapas, conferir; chama os serviços
  do pacote em vez da CLI por `subprocess`), comando `importar-tarefas` e `notion.import_tasks`.
  `LoteIncompletoError`: etapa que falha em parte para o lote ali; rodar de novo completa.
  Os scripts `criar_`/`verificar_tarefas_de_rascunhos.py` e o teste deles saíram.
- **Defeito pego antes de usar:** a primeira versão tratava toda relação de mão única do
  próprio database como simétrica. O schema real do To Do List da HOME tem `Subtarefas` e
  `Tarefa principal`, do mesmo tipo de `Subtarefas relacionadas`; o `relacionar` grava a volta
  na mesma coluna, então ligar por `Subtarefas` faria A subtarefa de B e B de A. Correção: a
  de mão única só entra se o `lote.json` a declarar em `simetricas`; a de mão dupla segue
  livre; a de outro database vai em `propriedades`.
- **Validação:** suíte inteira verde; duas mutações conferidas (uma sobreviveu e o teste de
  conferência foi reforçado). `--dry-run` real no To Do List (2.056 linhas, 14 s): link de
  tarefa existente aceito e lido, a simétrica A↔B virou uma ligação, aviso de `chave:sumida`;
  e a recusa de `Subtarefas` com a mensagem que explica o caminho. Nada foi gravado no
  workspace: a escrita está coberta pelos testes com o workspace em memória.
- **Fora do repositório:** a skill "Anotações cruas viram tarefas" do Felixo AI Core ainda
  manda escrever um script na etapa 5; o caminho agora é o `importar-tarefas`.
- **Estado:** concluído.

### [2026-10-21] Python 3.10 sai do suporte

- **Contexto:** ao subir o trabalho do dia, a CI da `main` já estava vermelha desde 20/10 só no
  job `pacote`: o `pip-audit` acusava o `certifi 2026.10.18`. Atualizado o `certifi` (lock
  regenerado com o `uv 0.12.13` da CI, não com o `0.13.0` local, que mudaria o formato do
  lock), o passo seguinte, que antes nem rodava, acusou 8 CVEs no `pillow 12.3.0` do Python
  3.10. O `pillow 13.0.0`, que as corrige, exige Python 3.11: no 3.10 não havia correção.
- **Decisão da pessoa:** encerrar o 3.10 (fim do suporte oficial em outubro de 2026), em vez
  de tirar as imagens do 3.10 ou ignorar as CVEs.
- **Feito:** `requires-python >=3.11`, sem `typing_extensions` nem os ramos `tomli`;
  `PYTHON_MINIMO` em `core/constants.py` é o que o `doctor` e o Status do menu conferem, preso
  ao pyproject por teste; ruff mira `py311` (`datetime.UTC`); CI em 3.11–3.13, com o
  `pip-audit` do menor Python no 3.11 (ainda há `django 5.2` só abaixo do 3.12). O lock só
  perdeu as variantes do 3.10. Documentos datados (planos, specs, releases antigos) ficaram.
- **Estado:** concluído; a CI do push confirma.

### [2026-10-21] Subtarefas virou hierarquia de verdade (par de mão dupla)

- **Pedido da pessoa:** corrigir o `relacionar` com a coluna `Subtarefas`.
- **Correção do que eu tinha registrado:** a entrada do `importar-tarefas` dizia que o
  `relacionar` criava o ciclo ao gravar a volta na mesma coluna. **Errado no mecanismo.**
  Experimento controlado (2 tarefas temporárias, já na lixeira): gravar só
  `A.Subtarefas = [B]`, sem o `relacionar`, fez `B.Subtarefas` trazer A na hora; `Tarefa
  principal` ficou vazia. Quem espelha na mesma coluna é o **Notion**, para toda relação de
  mão única do próprio database (como já se vira em `Subtarefas relacionadas` em 17/08). O
  `relacionar` relê a outra ponta, encontra a volta e não grava nada — não tinha defeito.
- **Causa real:** `Subtarefas`/`Tarefa principal` (vindas do recurso de subitens e renomeadas
  pela normalização) eram duas `single_property` soltas, então nunca guardaram direção: 440
  de 441 e 904 de 904 ligações estavam nos dois sentidos da mesma coluna.
- **Feito:** o aviso do `schema` diz agora que a auto-referente de mão única é simétrica e não
  serve para hierarquia. `scripts/notion/migrar_hierarquia_subtarefas.py` renomeou as colunas
  para `(antiga)`, criou `Subtarefas` ↔ `Tarefa principal` de mão dupla e ligou as estrelas
  (o pai é o de grau maior): **523 subtarefas em 74 pais**. **51 pares ambíguos** (isolados ou
  em corrente) não foram migrados e seguem nas colunas antigas. Conferido por releitura: 523
  de 523 nos dois lados, 0 ciclos; rodar de novo não grava nada.
- **Tropeço na aplicação:** a releitura do schema logo depois de mudá-lo vinha atrasada (o
  `GET /databases` clássico levou mais de 30 s para mostrar a coluna criada pelo data source);
  a primeira execução renomeou as colunas e parou sem criar o par, com 0 pares e 0 escritas.
  O script passou a ler pelo data source e a esperar cada mudança aparecer.
- **Estado:** concluído. Pendente com a pessoa: decidir os 51 ambíguos e, depois de conferir,
  remover as colunas `(antiga)`.

### [2026-10-21] Pendências do dia: passos todos feitos contam como tarefa concluída

- **Decisão da pessoa** (o `TODO(human)` que ficou na cópia de trabalho): tarefa sem check, mas
  com todos os passos (`to_do` filhos) marcados, fica no dia de origem — era o caso das duas
  tarefas da Zernio em 21/10, que passaram adiante só porque a caixa ficou sem marca.
- **Armadilha coberta por teste:** tarefa sem nenhum passo (só "Dependência") continua
  dependendo só da caixa; `all([])` daria concluída a qualquer uma delas.
- **Estado:** concluído.

## [2026-10-21] Auto-update e rollback dos binários validados em sistema real: três defeitos do Windows

**Contexto.** A task "validar auto-update/rollback assinado nos 4 SOs e no caminho de arquivo em uso"
pedia provar o ciclo de update e rollback em macOS Intel, macOS Apple Silicon, Linux x64 e Windows,
incluindo o caminho do executável em uso e o relançamento do comando original. O critério literal
("binários assinados") não pôde ser cumprido: o certificado ainda não existe (task em `Entrada`). A
pessoa decidiu validar tudo o que dá sem assinatura, usar as VMs do GitHub como "máquina limpa" do
macOS e do Linux e corrigir antes o bug do `KeyError`.

**O que entrou.**

- `scripts/empacotamento/validar_atualizacao_nativa.py` e o workflow manual
  `validar-atualizacao-nativa.yml`: o ciclo que uma pessoa faz com as Releases públicas (dry-run,
  auto-update por um comando normal, troca, `.previous`, relançamento do comando original, rollback
  pelo `.previous` e pela Release anterior), com perfis, cache e `PATH` isolados, e de novo com outro
  processo do binário vivo. `--de-binario` atualiza um build deste checkout.
- Três correções no produto, com teste que falha antes: `_imprimir` de `update` sem `--json` (o
  resultado da troca agendada do Windows tem `comando` e entrava no ramo da receita: `KeyError`);
  relançamento do helper do Windows como instância independente; troca do executável que repete
  enquanto o Windows nega o acesso.

**O que foi medido (Windows 11 desta máquina e runners do GitHub).**

1. **O comando original se perdia no Windows.** O helper é um onefile do PyInstaller e relançava o
   executável novo sem `PYINSTALLER_RESET_ENVIRONMENT`; o filho herdava `_PYI_APPLICATION_HOME_DIR`
   (despejo do ambiente do relançamento: `_PYI_APPLICATION_HOME_DIR=...\_MEI00001d942`,
   `_PYI_PARENT_PROCESS_LEVEL=1`) e vivia 0,8 s, sem erro. Perdeu em 4 de 4 ciclos locais com as
   Releases publicadas e em 1 de 6 nos runners (uma corrida). Com um build do checkout o comando
   concluiu e gravou o perfil. Meu primeiro teste de hipótese (a variável no ambiente do disparo) não
   podia funcionar: o bootloader consome a variável no processo que a recebe e não a repassa.
2. **A troca podia nem acontecer.** Renomear o executável com outro processo do mesmo binário vivo
   falhou com `PermissionError` WinError 32 em 3 de 6 renomeações isoladas (17 MB aos 1 s; 50 MB aos
   1 s e aos 20 s), sem padrão de tempo. `trocar_arquivo` tentava uma vez, restaurava o original e o
   helper (sem console) saía sem aviso, deixando o `.download` de 17 MB; o cache de 24 h impedia nova
   tentativa no dia. Natural A/B no runner Windows Server 2025: as Releases publicadas não aplicaram a
   troca numa execução, o build do checkout com a repetição passou. Hipótese descartada: antivírus
   trancando o `.download` (40 de 40 renomeações de um executável recém-gravado, de 0 a 4 s).
3. **macOS e Linux.** Nas Releases publicadas o update é aplicado, o `.previous` bate com o SHA-256 e
   os dois rollbacks funcionam, mas o comando que disparou o update sai com `Error -3 while
   decompressing data` (defeito já conhecido, corrigido em `73ffcd9` e sem Release). Com um build do
   checkout o comando conclui no Linux x64, macOS Intel (15.7) e Apple Silicon (14.8).
4. **Arquivo em uso.** Com outro processo do binário vivo a troca é aplicada em todos os sistemas e o
   processo continua vivo. Uma segunda atualização com o `.previous` ainda em uso por ele não foi
   aplicada no Windows em parte das execuções (Server 2022 e 2025), sem aviso; o executável ficou íntegro.

**Tropeços do próprio trabalho (para quem repetir).**

- O meu "processo em uso" inicial, `tasks escrever <id> -`, não lia o stdin antes da rede nas
  Releases publicadas e morria sozinho em ~15 s: o primeiro ciclo "em uso" não provava nada. O
  processo em uso passou a ser a entrada interna da troca agendada apontada para o PID do validador
  (espera até 120 s, sem rede, e sem temporário a instalar não troca nada).
- No runner windows-2022 o SHA-256 do validador leu o executável enquanto o helper o trocava e levantou
  `PermissionError`, derrubando um relatório inteiro que estava todo aprovado: toda leitura passa por
  `sha_ou_none`.
- A API anônima de Releases limita 60 consultas por hora e por IP e os runners compartilham IPs: o
  macOS 15 caiu em `403` em três execuções. A consulta do validador usa `GITHUB_TOKEN`/`GH_TOKEN`
  (só para `api.github.com`); o binário em teste continua anônimo e, no macOS 15, não validou o build
  do checkout.
- Publicar a `main` levou junto o `.python-version` (3.13) de um commit local antigo, e o CI quebrou
  nas matrizes 3.11 e 3.12 (`uv run` recriava o ambiente em 3.13 sem os extras: `Failed to spawn:
  ruff`). Corrigido com `UV_PYTHON` no job.
- O build final local com as duas correções juntas foi interrompido pelo sistema por falta de memória
  e não foi refeito; as duas correções juntas foram provadas pelos builds dos runners do Windows.

**Limitações.** Nada foi validado com binário assinado, nem o SmartScreen/Gatekeeper com tela (tasks
próprias). Os runners trazem Python: o que se provou é a execução com `PATH` mínimo e ambiente vazio,
não uma máquina sem Python. As Releases publicadas não contêm nenhuma das correções.

**Como validar:** `uv run python -m scripts.empacotamento.validar_atualizacao_nativa` (Releases
publicadas) e, com um build local, `--de-binario <exe> --de-versao v0.4.9`; no GitHub,
`gh workflow run validar-atualizacao-nativa.yml -f de=v0.4.1 -f construir=true`.

## [2026-10-26] MCP: `edit_block` e `append_content` deixam de tirar o recuo inicial do Markdown

**Contexto.** A task "Automações do Notion/App — MCP edit_block e append_content removem o recuo
inicial do Markdown" (aberta em 26/09 no repositório antigo `notion-workspace-app`; a pendência está
em `docs/ia-archive/IA-notion-workspace-app.md`) ficou para trás quando a CLI parou de fazer
`strip()` do Markdown (`a701a56`). O servidor MCP, hoje em `src/felixo_notion_mcp/api/mcp/server.py`,
seguia cortando o texto em `_texto_obrigatorio`.

**O que entrou (`37b817a`).**

- `_markdown_obrigatorio`: devolve o Markdown como veio, recusa só o que é em branco e troca CRLF por
  LF, como a CLI. `append_content` e `edit_block` passam a usá-lo no campo `markdown`; o resto da
  borda continua com `_texto_obrigatorio`, porque ID e nome não têm recuo a preservar.
- `edit_block` passa `conferir_atual=True` ao serviço, como o `editar-bloco` da CLI.

**Decisão e motivo.** Tirar o `strip` não bastava para o critério da task ("`edit_block` num bloco de
código com recuo inicial grava o recuo intacto"). Sem `conferir_atual` o serviço não sabe que o alvo
é um bloco de código: `markdown_para_blocos("    return valor")` devolve um `paragraph` com
`return valor` (medido), e um texto de várias linhas era recusado como "gerou 2 blocos" (visto no
teste vermelho). O tipo de erro da API para `paragraph` num bloco `code` (`Block type mismatch`, como
diz a docstring de `editar_bloco`) não foi reproduzido por mim. Com `conferir_atual` o texto inteiro
de um bloco de código é o código. O custo é uma leitura a mais por edição e um comportamento mais
estrito: a edição que perderia menção, equação, sublinhado ou cor agora é recusada antes do `PATCH`
(antes gravava e perdia em silêncio). O MCP ainda não tem como aceitar essa perda nem trocar só um
trecho (`trocar_trecho`): task própria.

**O que foi medido.**

- `append_content` com `"  - a\n  - b"`: antes, `b` virava filho de `a` (só a primeira linha perdia
  o recuo); agora são dois itens de topo.
- API real, numa subpágina-sandbox arquivada ao fim: o bloco de código voltou como
  `"    return valor\n\nfim"`; com CRLF na entrada voltou `"    x = 1\ny = 2"`, sem `\r`; um heading
  editado com texto puro continuou `heading_2`; `append_content` de `"  - a\n  - b"` criou dois
  `bulleted_list_item` com `has_children` falso.
- Efeito colateral visto na mesma execução, **anterior** a esta mudança: `append_content` devolve em
  `blocos_anexados` o objeto `ResultadoEscrita` inteiro (`anexados`, `limpeza`, `criados`), e não a
  contagem que a docstring promete. O teste existente passa porque `ResultadoEscrita.__eq__` aceita
  um `int`. Task própria; não mexi.

**Validação.** Três testes novos falham antes da correção e passam depois (código com recuo, CRLF e
lista recuada por igual); dois guardam que texto só com espaços continua recusado em
`append_content` e `edit_block`. `test_edit_block_atualiza` ganhou o `GET` do bloco, que a
ferramenta agora faz. `ruff check .` limpo; suíte inteira: 1998 passaram e 4 falharam, todas em
`tests/api/cli/test_atualizacao_nativa.py` (testes vermelhos de outra frente, a cache de 24 h do
auto-update, ainda sem implementação e não commitados). `docs/MCP.md` atualizado em `44d3f45`.

**Limitações.** Só as duas ferramentas pelas funções Python, não pelo transporte MCP (stdio/HTTP)
com um cliente de verdade. `notion.translate_markdown` tem o mesmo defeito (`_texto_obrigatorio(texto,
"texto")` corta o recuo do Markdown a traduzir) e ficou de fora, por não estar na task: é o único
outro campo Markdown da borda MCP.

## [2026-10-26] Auditoria contra o padrão de qualidade (Felixo System Design) e o que mudou

**Contexto.** Pedido: colocar o repositório no padrão de qualidade. A fonte é o repositório
Felixo-System-Design (HEAD `cc4aae7`, de 2026-07-29); a cópia local, ignorada pelo git, estava
idêntica ao remoto nos sete documentos normativos comparados. Auditei contra o Guia Mínimo (os
13 padrões e o checklist), os design systems de backend, de README e de frontend (baselines de
acessibilidade e de segurança), o guia do `start_app.py`, o template do `IA.md` e a política de git.

**O que já estava em conformidade (medido).** Só a branch `main`, local e remota; 148 dos 150
últimos commits em Conventional Commits (os outros dois são merges); `LICENSE`, `CONTRIBUTING.md` e
`.env.example` sem valores; nenhum token, caminho local ou e-mail nos arquivos versionados
(`git grep`); `uv.lock` e `front/package-lock.json` commitados e `npm audit` com 0 vulnerabilidades;
`start_app.py` com menu `questionary` + `rich` (Iniciar, Instalar, Configurar, Status); README na
ordem do design system; `AGENTS.md`, `IA.md` com Estado atual e archive.

**O que não estava, e foi corrigido (um tema por commit).**

- `a099962` `setuptools` 84.0.0 → 84.2.1 no `uv.lock`: o job `pacote` da CI estava vermelho no
  `pip-audit` por `GHSA-xmj3-9gf7-h52w` (aviso de 2026-10-23, severidade baixa; o último `pacote` verde
  era de 2026-10-22). Lock gerado com o `uv` 0.12.13 que a CI fixa: o 0.13 local reescreve o cabeçalho
  (`revision = 3` → `5`). Os três passos do `pip-audit` da CI, rodados à mão, saíram limpos.
- `7b9bfbe` CSRF no servidor local: as rotas `POST` e `PATCH` são `csrf_exempt` (não há cookie de
  sessão) e `_corpo_json` lia o corpo de qualquer tipo. Agora exigem `application/json`, que o
  navegador só envia de outro site depois de um preflight, e o servidor não o responde. Doze combinações
  (3 rotas × 4 tipos) recusadas sem tocar no Notion; `docs/CONTRATOS.md` descreve a exigência.
- `a07fb1c` DNS rebinding: o menu sobe o app com `DJANGO_DEBUG=1` e o `ALLOWED_HOSTS` virava `["*"]`.
  Medido antes da correção: `/api/health` respondeu 200 para `Host: atacante.exemplo.org`. O padrão é
  `localhost`, `127.0.0.1` e `[::1]` nos dois modos; `DJANGO_ALLOWED_HOSTS` continua mandando. Quem
  digitar `0.0.0.0` no menu abre o app em `localhost` normalmente, mas acessá-lo por outro IP da rede
  passa a exigir declarar o host de propósito.
- `7ba79e0` e `2b413a1` front: `rel="noopener noreferrer"` nos dois links externos (eram só
  `noreferrer`) e `prefers-reduced-motion` (`MotionConfig reducedMotion="user"` mais uma regra de CSS),
  pois o app usa `framer-motion`. A API existe na versão instalada (12.43.0).
- `52306fd`, `d24cf95`, `2d4b72b`, `342c12a` links internos: seis âncoras quebradas (cinco títulos com
  emoji, que o GitHub grava com o U+FE0F, e um índice que ainda falava em "cinco camadas"). Para não
  voltar, `scripts/qualidade/verificar_links.py` (14 testes; por mutação confirmei que pegam o defeito)
  roda no job `python` da CI.
- `f596c9a` feed Atom: `find(...) or find(...)` ignorava o `<link rel="alternate"/>` (elemento sem
  filhos é "falso" em Python) e devolvia o primeiro link do item, por exemplo o de comentários. Era
  também um `DeprecationWarning` da suíte. Dois testes novos falhavam antes.
- `5776b0d` e `f549851` fecharam a frente do cache de 24 h do auto-update (task `817d`): o prazo agora
  depende do resultado gravado. `ea91457` e `342c12a` atualizam README e `docs/QUALIDADE.md`.

**Decisões.**

- CSRF por tipo de conteúdo e não por `CsrfViewMiddleware`: sem cookie de sessão não há o que o token
  proteger. Rate limiting e login não se aplicam a um app de uma pessoa na própria máquina; fica dito
  no README (Segurança) em vez de implementado.
- O verificador de links deixa de fora `docs/ia-archive/` (histórico com caminhos de repositórios que não
  existem mais, preservado como foi escrito) e as skills dos agentes em `.agents/` e `.claude/`.

**O que ficou de fora (tasks no Notion).** Compactar este arquivo (137 KB, 1900 linhas) movendo as
entradas mais antigas para `docs/ia-archive/`: não fiz por haver agentes editando o `IA.md` em
paralelo, e mover blocos grandes geraria conflito. O `ruff format` não faz parte do padrão e 113
arquivos hoje divergem dele.

**Validação.** `ruff check .` limpo; suíte inteira, com `DeprecationWarning` como erro: 2036 passaram, 4 ignorados; `verificar_links`: 0
problemas em 33 arquivos; front: `npm run lint` (3 avisos antigos, nenhum novo) e `npm run build`.

**Limitações.** `prefers-reduced-motion` e o `rel` dos links não foram vistos num navegador (conferi o
bundle gerado). O acesso por IP da rede não foi exercitado depois da restrição de hosts. O andamento
das etapas 2 a 4 da spec não foi reconferido.

## [2026-10-26] `editar-bloco`: "5. texto" num título passa a ser texto, e a dica do erro ensina o prefixo certo

**Contexto.** A task "Automações do Notion/CLI — editar-bloco num título que começa com número
('5. ...') falha e a dica do erro não resolve" (aberta em 26/09 no repositório antigo) descrevia
`editar-bloco <título> "5. texto"` recusado como troca de tipo, com uma dica que mandava repetir o
texto que tinha falhado. O código vive hoje em `src/felixo_notion_mcp/services/conteudo.py`.

**O que foi medido.**

- Reprodução (teste vermelho antes de mexer): `markdown_para_blocos("5. x")` devolve
  `numbered_list_item`; com `conferir_atual`, um `heading_3` recebia `TrocaDeTipoError` (10 casos de
  tipo × prefixo falhavam, entre eles o da task). O mesmo vale para `notion.edit_block`, que desde
  `37b817a` usa o mesmo caminho.
- API real, numa subpágina-sandbox arquivada ao fim, com o executável `notion-tasks` deste checkout:
  o título ficou `heading_3 '5. Desligar a atualização automática'`; num parágrafo, `- texto...`;
  numa lista com marcador, `5. texto...`; numa lista numerada, `> texto...`. O caso que continua
  recusado (`## x` num `heading_3`) mostra a dica nova.
- **O `notion-tasks` do PATH desta máquina ainda tem o defeito.** `notion-tasks.exe` (Python314,
  usuário) importa `cli`, `core`, `services` e `notion_starter` de `E:\Programação\Github\` (o
  clone legado do `notion-tasks-cli`, 0.5.0, 8 commits atrás do `origin/main`, com alteração local
  nele) e devolveu `troca_de_tipo` com a dica antiga para o mesmo caso. Ou seja, a correção está no
  código-fonte do monólito, mas só chega aos agentes quando o PATH for reapontado para este checkout.

**Decisão e motivo.** A API do Notion não troca o tipo de um bloco, então `5. `, `- ` e `> ` que não
são do tipo do bloco só podem ser o começo do texto: `editar_bloco` grava o texto inteiro, com a
formatação inline, no tipo atual (sem tocar no `checked` de um `to_do`). Vale para qualquer bloco de
texto, e não só para título e parágrafo como a task descrevia, porque o argumento é o mesmo. Os demais
prefixos de outro tipo (`#`, `- [ ]`, `---`) são estrutura explícita e continuam recusados. Para esses,
a dica de `TrocaDeTipoError` passou a ensinar a saída que serve quando o texto precisa começar com o
símbolo: repetir o prefixo do tipo atual antes dele (ex.: `### # texto`). Era o segundo item da task;
fiz os dois porque a dica continua sendo a única saída para o que ainda é recusado.

**Validação.** Dez testes novos falhavam antes (prefixo × tipo, formatação inline) e cinco da dica; a
suíte inteira, com `DeprecationWarning` como erro: 2062 passaram, 4 ignorados; `ruff` limpo.
`docs/MCP.md` descreve o novo comportamento da ferramenta.

**Limitações.** Na API real só foram exercitados título, parágrafo e os dois tipos de lista; `quote`,
`to_do`, `callout` e `toggle` estão cobertos só por teste com cliente falso. A dica para texto que
começa com `#` foi seguida num teste (`### # 5 itens` grava `# 5 itens`), não na API real.

## [2026-10-26] Ida e volta do Markdown com marcador na borda do trecho: escape por barra, faixas e itálico com `_`

**Contexto.** A task "Automações do Notion/Starter — escape com barra para a ida e volta de trechos
com o marcador na borda" (aberta em 26/09 no repositório antigo, filha da que trouxe o algoritmo de
ênfase do CommonMark na `notion-starter` 0.4.1) pedia: a leitura escapar com barra o que a releitura
tomaria por marcador, a escrita tratar a barra do CommonMark, a busca `contendo` continuar achando o
texto, e os 34 parágrafos de um diferencial sintético voltarem iguais, sem regressão no corpus real
nem no desempenho. O conversor vive em `src/felixo_notion_mcp/domain/content.py`.

**O que foi medido.**

- **O diferencial original não está no repositório**, então reconstruí um (gerador de semente fixa
  em `tests/domain/test_content_ida_e_volta.py`): 3.000 parágrafos de até cinco trechos com
  negrito, itálico e tachado e marcadores soltos. Contra o `content.py` do `HEAD`, **1.117 não
  voltavam iguais**; agora, **3**. Os 34 casos nominais da task não puderam ser conferidos um a um.
- Três famílias nas falhas: **A** (conteúdo de trecho formatado que começa ou termina com o próprio
  marcador, `**x*`), **P** (marcador solto em texto simples: `a*b e c*d`, `__init__.py`) e **B**
  (trechos seguidos: dois tachados deixam `~~~~`, e a escrita só toma por marcador uma corrida de
  exatamente dois `~`).
- **Exaustivo**, para não depender de sorteio: todos os 168 pares ordenados de trechos colados (8
  formatações, três conteúdos, com e sem letra em volta) voltam iguais; os 1.176 trios sem letra em
  volta também. Sobram 4 trios por conteúdo (de 392) quando há letra colada dos dois lados.
- **Corpus real**: 8.509 linhas dos `.md` versionados deste repositório, ida e volta de cada uma:
  8.435 fiéis antes e depois, nenhuma pior. O Markdown lido muda em 20 linhas (um `**` solto, de negrito
  que atravessa a quebra de linha do arquivo, e underscores repetidos).
- **API real**, numa subpágina-sandbox arquivada ao fim, com o `notion-tasks` do checkout: 8 casos
  (marcador solto, negrito com `*` na borda, tachado com `~`, itálico com `**`, dois tachados colados,
  negrito e itálico colados, itálico e negrito-itálico, barras) foram criados via API, lidos com
  `conteudo`, gravados com `escrever` em outra página e relidos: os 8 iguais.
- **Desempenho**: linear. 3.000 trechos alternando negrito e itálico: 0,03 s para ler e 0,06 s para reler.

**Decisões.**

1. **Escape mínimo**, não escape geral. Um `*`, `_` ou `~` do conteúdo só ganha barra quando a corrida a
   que pertence poderia abrir ou fechar ênfase pela regra da própria escrita (`_corrida`) **e** há
   outra corrida do mesmo caractere na linha, ou quando encosta num marcador que o leitor escreveu. Por
   isso `snake_case_name`, `2 * 3 * 4`, `~/.config` e um `x**2` sozinho ficam como estão. Uma barra do
   conteúdo é escapada quando o caractere seguinte, no Markdown pronto, é pontuação.
2. **A escrita lê a barra do CommonMark** (`\*` antes de pontuação ASCII é o caractere), em qualquer
   lugar fora de código inline. É mudança de comportamento para Markdown escrito à mão com `\` antes de
   pontuação, e é o que a task pedia.
3. **Faixas de ênfase.** Tachado e itálico comuns a trechos vizinhos ficam sob um marcador só
   (`~~a**b**~~`, `_a**b**_`), em dois níveis: tachado por fora, itálico por dentro (um tachado sozinho
   não entra numa faixa de itálico: `**~~**` se lê como fecho ou abertura pelas regras simplificadas de
   flanqueamento, que a 0.4.1 manteve de propósito).
4. **Itálico com `_` quando encosta em outra ênfase ou é uma faixa** e o `_` pode abrir e fechar (sem letra
   ou dígito logo antes da abertura nem logo depois do fechamento): `**a**_b_` em vez de `**a***b*`. É a
   convenção dos serializadores de Markdown, porque `_` e `*` não se misturam numa mesma corrida e a regra
   do 3 do CommonMark erra quando os tamanhos se misturam. Itálico solto no meio do texto e
   negrito-itálico de um trecho só (`***x***`) não mudam.
5. **`blocos_para_markdown(escapar=True)`**: quem relê e regrava usa o padrão; a busca `contendo` e a
   exportação DOCX pedem `escapar=False`. A busca compara com o texto que a pessoa vê, e o conversor
   de DOCX é um regex próprio que não entende barra nem `_` (as duas já recebiam o Markdown sem escape).
6. **Não reescrever o conversor.** Uma primeira tentativa na `notion-starter` (+1.228 linhas) foi
   descartada por não convergir. Esta é incremental: cerca de 300 linhas alteradas em `content.py`, com os dois lados
   (leitura e escrita) cobertos pelo mesmo diferencial.

**Limite do formato (travado num `xfail` estrito).** Três trechos seguidos de negrito e itálico (por
exemplo negrito, itálico, negrito-itálico), com letra colada dos dois lados da cadeia, não têm leitura
única em Markdown: o `_` não pode abrir nem fechar junto de letra, e o `**` entre letras abre e fecha ao
mesmo tempo. Aparece em 3 dos 3.000 parágrafos sintéticos. O diferencial falha se aparecer qualquer falha
fora desse caso, ou mais de cinco no total.

**Validação.** `ruff check .` limpo; suíte inteira com `DeprecationWarning` como erro: 2196 passaram, 4
ignorados e o 1 `xfail` do limite. Cinco mutações do conversor (escrita sem barra, sem faixa, sem `_`,
sem escape, escape de corrida única) foram pegas pelos testes novos.

**Limitações.** (a) O limite acima. (b) O escape cobre `*`, `_`, `~` e `\`; crase, `[`, `]`, `<`, `&` e o
**começo de parágrafo** com `- `, `# `, `> ` ou `1. ` (que a escrita lê como bloco) continuam fora, a mesma
classe de problema para outro dia. (c) A correção está no monólito: o `notion-tasks` do PATH desta máquina
ainda importa o clone legado de `E:` (task de decisão `40591f95…81b5`), então ainda não chegou aos agentes.
(d) Os 34 parágrafos originais do diferencial não foram conferidos nominalmente.

## [2026-10-26] Relação acima de 25 ligações: `relacionar` já estava corrigido; o mesmo defeito vivia na clonagem

**Contexto.** A task "notion-starter/Relações — fazer o relacionar ler a relação inteira (hoje corta em
25 itens e apaga o resto ao gravar)" (aberta em 27/09 por uma sessão do MeuEcoo, que mediu a perda ao
ligar 13 tasks numa guarda-chuva com 33 relações) pedia: ler a relação inteira pelo endpoint paginado,
recusar mais de 100 ligações, teste com 30 relações e `has_more`, e conferir se outro comando que regrava
relação tem o mesmo defeito. O critério: `relacionar` e `relacionar --desfazer` preservam as outras
ligações **nas duas pontas**.

**O que foi medido.**

- **A correção do `relacionar` já existia**: `c00296b` (2026-09-26, no `notion-starter`, migrado para o
  monólito), um dia **antes** da abertura da task. O relator usava a CLI `0.1.3` do pipx, anterior a ele.
  O registro histórico dizia que a relação acima de 25 foi "validada só com *fake*".
- **API real**, numa subpágina-sandbox com um database de relação auto-referente `single_property`
  (como a coluna das tasks) e uma guarda-chuva com 30 ligações: `GET /pages` e a consulta do database
  devolvem **25 itens com `has_more=true`**; o endpoint da propriedade devolve os 30. `relacionar` pela
  CLI do checkout **e** pela do PATH: ligar uma nova (31 ligadas, nenhuma original perdida, volta
  gravada), desfazer a 30ª (além da 25ª) e desfazer a 1ª (dentro das 25) preservam todas as outras. O
  `notion_starter` de `E:`, que o PATH importa, já traz a correção. O bug da task não reproduz.
- **Lacuna real**: os testes cobriam a página grande só como primeiro argumento de uma relação
  `dual_property`. O cenário da task é a guarda-chuva como **alvo** de uma `single_property`
  auto-referente (as duas pontas gravadas). Quatro testes novos (`c7ce815`); sem a leitura completa
  da relação, 9 testes falham (os 4 novos e os 5 antigos), conferido por mutação.
- **Item 4 da task (outros comandos que regravam relação):**
  - `editar-linha --set` e `criar` **substituem** a lista que a pessoa passa; não leem e regravam.
  - `editar-linha --append` lê e regrava, mas só vale em `title` e `rich_text`; medido na API real,
    uma coluna de texto com 60 trechos volta inteira em `GET /pages` e o append deu 61. Sem defeito.
  - `importar-tarefas` liga com `relacionar`: coberto.
  - **`clonar-database --com-linhas` tinha o defeito**: copiava o valor da relação como veio da
    consulta, cortado em 25. Medido: uma linha com 30 ligações virava uma de 25 no clone. Corrigido
    (`7fc20c6`) com o mesmo leitor do `relacionar` (`ids_da_relacao_completa`, agora público); a mesma
    medição deu 30 de 30.

**Decisões.** Reaproveitar o leitor completo em vez de duplicar a leitura de *property items*. Manter o
limite de 100 ligações por página (o máximo do PATCH). Não mexer em quem só **lê** relações.

**Validação.** `ruff` limpo e suíte inteira com `DeprecationWarning` como erro: 2202 passaram, 4 ignorados
e o 1 `xfail` do limite do Markdown. Real: as três medições acima, numa subpágina-sandbox arquivada ao fim.

**Limitações.** (a) **As leituras mostram só 25**: `readers.ler_relation` ignora o `has_more`, então
`conteudo` e `linhas` listam as 25 primeiras ligações de uma relação longa sem avisar. Não perde dado,
mas engana quem confere o resultado de um `relacionar` olhando a página (task própria). (b) A
clonagem de uma relação auto-referente (`auto-novo`) com linhas copia IDs da origem para uma coluna que
aponta para o clone; isso é anterior e não foi examinado aqui. (c) Só foi medida a relação; `people` e
`rollup` também são paginados pela API e não foram examinados.

**Complemento (26/10, depois de medir a limitação b).** `clonar-database --com-linhas` num database com
relação **auto-referente** perde as ligações entre as linhas: numa subpágina-sandbox, `A` ligada a `B` na
origem virou `A -> []` no clone (2 linhas copiadas, nenhum erro). A cópia leva os IDs da origem para uma
coluna que aponta para o clone, e a API os descarta em silêncio. Corrigir pede duas passadas (criar as
linhas, mapear ID antigo para ID novo e só então gravar a relação), e por isso virou task própria em
vez de entrar neste commit.

## [2026-10-26] O `notion-tasks` do PATH passa a rodar um clone fixo do monólito, num venv próprio

**Contexto.** Duas tasks pediam a mesma coisa por ângulos diferentes: "Automações/Instalação — o
`notion-tasks` do PATH está rodando um clone temporário de outra sessão (0.4.1); reinstalar a partir do E:"
(aberta em 28/09, receita já obsoleta) e a de decisão "Instalação — decidir para onde apontar o
`notion-tasks` do PATH" (aberta nesta madrugada). Perguntei ao mantenedor (3 perguntas) e ele respondeu:
**clone fixo só para o PATH**, **executar agora** e, para os três clones de `E:`, "sobe tudo pro GitHub e apaga".

**O que foi medido.**

- **Antes**: o pip do Python 3.14 do usuário tinha 4 registros editáveis (`notion-automacoes` 0.4.1, de um
  scratchpad de outra sessão; `notion-tasks-cli` 0.1.3; `notion-starter` 0.3.0; `notion-starter-boilerplate`),
  dois deles por *junctions* em `modules/` que levavam a clones de `E:`. `find_spec` resolvia `cli`, `core`,
  `services` e `notion_starter` para esses clones, e `felixo_notion_mcp` para o clone do hub antigo (407 commits
  atrás). O `E:` estava com 0 GB livres.
- **Os clones de `E:` não tinham trabalho não commitado de verdade.** Pareciam ter 16, 22 e 36 arquivos alterados,
  mas, comparando a árvore com o GitHub **pelo hash do conteúdo**, os únicos arquivos que não existiam em nenhum
  commit tinham **0 bytes** (5 e 10, nos dois módulos): é o resíduo do `git pull --ff-only` que o disco cheio
  interrompeu em 28/09. O resto, 226 arquivos no clone do hub, já existia no histórico.
- **A única coisa fora do GitHub**: o branch local `backup/pre-reescrita-remota-2026-09-27` (`d5d6fe8`, 150 commits
  fora da `main`), o espelho que se guardou antes do `git filter-repo` com force-push que tirou do histórico
  público dois JSON pessoais do workspace (entrada de 2026-09-27). **Não foi subido**, apesar do "sobe tudo pro
  GitHub": o repositório é público e o branch reexporia esses arquivos. Foi guardado num `git bundle` privado
  em outro disco (`H:`), junto com `.notion-backups` (dois JSON de 28/07, a data dos arquivos retirados do
  histórico; não comparei o conteúdo), `exports/` (dois `.docx` regeneráveis) e `.claude/settings.local.json`;
  as cópias foram conferidas por hash.
- **Os `.env`** dos dois clones que tinham um: o `NOTION_TOKEN` é igual ao do perfil ativo (comparado por hash,
  sem imprimir); sobraram só IDs de database antigos.
- **Instalar no Python global traria um efeito colateral**: `pip install --dry-run` mostrou o `mcp` subindo de
  1.28.1 para 2.3.0 (o monólito exige `mcp>=2.3,<3`), pacote compartilhado do Python do usuário.
- **O atalho `~/.local/bin/notion-tasks.cmd`** da entrada de 2026-10-19 não existe mais nesta máquina, e
  `.local/bin` não está no PATH: só havia o `notion-tasks.exe` do Python 3.14.

**Decisões.**

1. Clone fixo do `main` em `%LOCALAPPDATA%\felixo-notion-mcp\clone-do-path` (disco com folga) e venv próprio ao
   lado, com `pip install -e "<clone>[app,planilha]"`. Os executáveis `notion-tasks`, `notion-automacoes` e
   `felixo-notion-mcp` foram **copiados** do venv para a pasta `Scripts` do PATH (o launcher do pip guarda o
   caminho absoluto do Python do venv, então a cópia funciona). O venv, em vez do Python do usuário, evita trocar
   o `mcp` das outras ferramentas.
2. Os 4 registros antigos saíram do pip (só o registro; nenhum arquivo foi tocado). Atualizar a ferramenta passa
   a ser `git -C <clone> pull --ff-only`, sem reinstalar.
3. Os três clones de `E:` foram apagados **depois** do backup e de conferir que nada mudou neles; os *junctions* de
   `modules/` foram removidos antes (só o atalho), e o clone de `notion-workspace-app`, que o hub apontava mas que
   não estava no pedido, ficou como estava. O `E:` ganhou ~68 MB e segue praticamente cheio.

**Validação.** `which notion-tasks` e `Get-Command -All` mostram um único executável (o novo). O Python global
não resolve mais `cli`, `core`, `services`, `notion_starter` nem `felixo_notion_mcp`. `felixo-notion-mcp doctor`
mostra o pacote vindo do clone fixo, `checkout editável`. O caso da task de `editar-bloco`, pelo executável do
PATH (sem `uv run`): trocar um título por `5. Desligar a atualização automática` gravou, o bloco continuou
`heading_2`, e a subpágina de teste foi arquivada. `perfis listar` enxerga os dois perfis. Suíte inteira:
2202 passaram, 4 ignorados, 1 `xfail`.

**Limitações.** (a) Não há atualização automática: o clone só avança quando alguém roda o `pull`, e o que está no
`main` com a CI vermelha também chega. (b) Os executáveis do PATH são cópias: se o venv for recriado, é preciso
copiar de novo. (c) Só esta máquina foi examinada. (d) Não medi o que o Felixo AI Core executa de fato ao lançar
a CLI além de procurar o caminho nas configurações dele (só há histórico e cache). (e) O `doctor` mostra
"nenhum token carregado" porque olha só o ambiente, embora o perfil ativo funcione, e acusa a porta 8000 ocupada
por outro processo; nenhum dos dois foi investigado. Para voltar atrás: `python -m pip install
"notion-automacoes[app]==0.5.0"` (publicado) e apagar os três `.exe` copiados da pasta `Scripts`.

## [2026-11-04] Anexo hospedado volta como `file`, não `external`, ao acrescentar outro; limite real de upload é 5 MB

**Contexto.** Organizando a pasta `J:\Livros` na database Books ("Minha biblioteca virtual"), o segundo PDF de
uma linha (o original em inglês de *Tampa*, ao lado da tradução) não entrava: `anexar_arquivo` no modo padrão
(preservar) reenviava o PDF já hospedado como `type: external` com a URL temporária do S3, e a API respondia
HTTP 400 "A file with type `external` cannot contain a Notion hosted file url. Use type `file`." O teste
`test_preserva_anexos_existentes_por_padrao` fixava justamente esse formato.

**Decisão.** `services/anexos._anexos_existentes` reenvia o hospedado como
`{"type": "file", "name", "file": {"url": <url vigente>}}` (commit `454b72c`). Vale para `anexar-arquivo` e para
o `importar-artigos`, que usa o mesmo serviço.

**Medido.** Na API real, reenviar o anexo existente nesse formato é aceito e o arquivo continua na linha; depois
da correção, o segundo PDF entrou ao lado do primeiro. O bot do perfil `felipe` informa
`workspace_limits.max_file_upload_size_in_bytes = 5242880` (`GET /users/me`): o workspace aceita **5 MB** por
arquivo, não os 20 MB de `NOTION_UPLOAD_MAX_BYTES`. Arquivo maior ficou no Google Drive, com o link na coluna
`files` como `external`. Suíte: 2202 passaram, 4 ignorados, 1 `xfail`.

**Limitações.** (a) `NOTION_UPLOAD_MAX_BYTES` continua 20 MB: um arquivo entre 5 e 20 MB passa na guarda local e
só falha na API. Ler o limite do `/users/me` antes do upload fica para outra mudança. (b) A URL do hospedado
expira em uma hora: o reenvio precisa usar a URL lida logo antes, como o serviço já faz (`obter_pagina` na hora).

## [2026-12-15] Sinopses da biblioteca viram comandos do pacote; auditoria do que o pipeline gravou

**Contexto.** O agente "Sinópses de livros" gravou a seção `## Sinopse` (o que é a obra, de quando é, quem é o
autor) no corpo das 898 linhas do Books (818 posts do blog do Akita e 80 outras obras) com scripts que viviam fora
do repositório, sem testes. Esta sessão ("Organização da biblioteca") conferiu o que ficou gravado, auditou as
sinopses e promoveu o pipeline a código do pacote.

**Decisão.**
1. `domain/sinopse.py` (formatos, limites, leitura da seção) e `services/sinopses.py` (`montar_pendentes`,
   `validar_pasta`, `gravar_pasta`), expostos em `api/cli/biblioteca.py` como `sinopses-pendentes`,
   `sinopses-validar` e `sinopses-gravar` (commits `ae91bf5` e `c945121`; guia e briefing em
   `docs/SINOPSES.md`). Nenhuma etapa chama modelo: a redação segue sendo de um agente, entre a primeira e a
   segunda etapa. Formato A entra no início do corpo; formato B (só Quando/Autor/Contexto) entra depois da
   `Sinopse` curta que a página já tem. Nada é apagado; a página é relida ao vivo antes e depois de escrever; um
   log retoma o lote; falha parcial vira `LoteIncompletoError` e o resto fica gravado.
2. O que mudou em relação aos scripts: a seção é o título de nível 2 igual a "Sinopse" (o script testava a
   substring `## Sinopse` no Markdown, que aceitaria `## Sinopse da edição`); as colunas de URL, data e autor são
   opções (padrão: as do Books); os formatos A e B têm dossiês e pastas separados.
3. Não foi promovido: `corrigir_sinopses.py` (lista de correções pontuais já aplicadas), `montar_dossies_40.py`
   (rodada específica), o agrupamento de dossiês por afinidade de autor (nomes fixos do Books; o lote agora é por
   data) e `baixar_corpos_books.py` (o pacote já tem `baixar-corpos`; `sinopses-pendentes` lê ao vivo).

**Medido.** Releitura ao vivo das 898 páginas: todas com exatamente uma `## Sinopse`, com Quando e Autor, nenhum
erro de leitura. Não deu para provar que o texto antigo das páginas foi preservado (não havia cópia de antes).
Auditoria das 40 páginas da rodada 2 contra a web e o corpo das páginas: 5 afirmações sem apoio corrigidas
(*Santo Guerreiro: Império do Leste*, *As Confissões de Santo Agostinho*, *Filhos do Éden: Universo Expandido*,
*A Batalha do Apocalipse*, *Meus Problemas com as Mulheres*). Triagem automática das 818 sinopses do Akita contra o
texto dos posts: as datas de Quando bateram com a do post em todos os casos; 303 afirmações numéricas de tempo, 65 datas
citadas e 97 relações sem número foram conferidos contra o calendário do blog, e as continuações entre posts e
episódios, contra os textos. Seis páginas tiveram 7 trechos corrigidos por falta de apoio (*Majorana 2*, *LLM
Benchmarks - Grok 4.3*, *Servindo IA na Nuvem*, *Primeira Vez em São Paulo*, *The Fountainhead*,
*Metaprogramação em Ruby*). Tudo por `editar-bloco --arquivo`, relido depois. Testes novos: 35, com mutação
conferida (gravar no fim, perder a idempotência, ignorar a linha Quando e deixar o validador passar derrubam testes
específicos).

**Limitações.** (a) A auditoria dos 762 posts do Akita foi por triagem e por conferência das afirmações de tempo e
de relação; não leu cada parágrafo de Contexto contra o texto inteiro. A primeira auditoria (56 posts lidos por
inteiro) achou extrapolações em cerca de 16%, então erros sutis podem restar. (b) A coluna `Data de lançamento` de
algumas linhas contradiz a própria página (ex.: *Santo Guerreiro*) e não foi alterada: é da tarefa de metadados.
(c) As cópias de auditoria do pipeline (`sinopses-final`) divergem do Notion nas páginas corrigidas; são só cópias.
(d) `sinopses-pendentes` lê cada página ao vivo (~3 req/s) e não tem cache. (e) A suíte inteira tem 5 falhas e 28
erros que já existiam na `main` (`test_git_historico`, `test_mover_para_camadas`, `test_verificar_links`,
`test_services_historico_repositorios`; `git init` e identidade do git no ambiente); não foram investigados e não
mudam com esta entrada.
## [2026-12-22] `NOTION_SEM_PERFIL=1`: a credencial do ambiente vale mesmo com perfil ativo

**Contexto.** No Felixo AI Core, a pessoa envia uma task a um agente usando uma conexão do app, que chega ao
terminal como `NOTION_TOKEN`. Com um perfil ativo salvo, a CLI trocava esse token pelo do perfil sem avisar: o
agente podia ler e gravar no workspace errado, e `escolher-database` gravava o database no perfil da pessoa.

**Decisão.** Variável nova, `NOTION_SEM_PERFIL=1`: só um `--perfil` explícito vale; perfil ativo e
`NOTION_PROFILE` são ignorados. A regra fica em `resolver_perfil`, que cobre os dois casos. `perfis listar`
devolve `ativo` vazio com ela ligada, e é assim que o app descobre se a CLI instalada já a respeita. Sem a
variável nada muda. Descartado resolver só no app: isolar a pasta de configuração do terminal desloga o `gh` e
muda onde o npm e o Python procuram.

**Junto.** A docstring do servidor MCP dizia que o Felixo AI Core o sobe sozinho e pede a confirmação; nenhum dos
dois é verdade, e o texto foi corrigido.

**Limitações.** Quem tem a versão publicada no PyPI (0.5.0) continua com o comportamento antigo até a próxima.

## [2026-12-28] `mcp start` funciona no binário nativo (fecha a pendência de 2026-10-07)

**Contexto.** `_iniciar_mcp` abria um filho com `sys.executable -m felixo_notion_mcp.api.mcp.server`. No onefile
do PyInstaller, `sys.executable` é o próprio binário, que não entende `-m`. A etapa 4 depende disto: o AI Core
embute o binário e inicia o MCP por ele.

**Decisão.** O servidor roda no mesmo processo em **qualquer** instalação, não só no binário: um caminho só, que o
teste de contrato por stdio cobre nos três sistemas. O motivo antigo do processo separado (dois pacotes `core`
homônimos) acabou com o pacote único. Descartado um desvio só para o binário: a CI comum não o exercitaria.

**Medido** (run `52387490037`, binários construídos do checkout): `initialize` e `tools/list` respondem com 30
ferramentas em Linux x64, macOS 15 Intel e Apple Silicon e Windows Server 2025.

**Limitações.** (a) No Windows o smoke ainda para no `doctor` (saída fora de UTF-8, task própria); por isso o passo do
workflow tem `continue-on-error` só lá. (b) O ciclo de auto-update do mesmo run reprovou em Linux e macOS ARM com
"rede lenta" na consulta ao GitHub, também com as Releases publicadas, que não têm esta mudança; passou no macOS
Intel e no Windows 2025. (c) O runner `macos-14` não existe mais no GitHub: o job dele é cancelado. (d) `app start`
usa o mesmo `sys.executable` com um caminho de arquivo (`api/launcher.py`) e deve falhar no binário pelo mesmo
motivo; não foi testado.

**Junto.** `sqlparse` 0.6.1 no lock (CVE-2026-112307), que deixava a CI vermelha.

## [2026-12-28] Suíte hermética: a guarda do `.env` chega aos subprocessos (fecha a pendência da etapa 1)

**Contexto.** O `conftest.py` trocava `carregar_env_file` por uma versão que pulava o `.env` do checkout
(`e3e9b53`). A troca só valia no processo do pytest: um filho aberto por um teste lia o `.env` real. Além disso,
os testes do `doctor` conectavam em `api.notion.com`, sondavam as portas 8000 e 5173 e liam os perfis da máquina,
e a coleta quebrava sem o extra `app`.

**Decisão.** `NOTION_SEM_ENV_FILE=1` faz `carregar_env_file` pular o `.env` da raiz; o `conftest.py` a liga e os
filhos herdam. Substitui a troca da função, que evitava de propósito um interruptor em produção: sem ele não havia
como alcançar os filhos. Caminho explícito diferente do padrão continua carregando, e sem a variável nada muda. O
menu (`launcher`) lê o `.env` por conta própria e não olha a variável.

**Medido** (run `52392506944`): com um `.env` ilegível no checkout, a suíte passa nos três sistemas com Python 3.11
a 3.13; no Ubuntu com Python 3.13, sem rede e com só o extra `dev`, 2136 passam e 8 são pulados. As duas condições
ficaram na CI.

## [2026-12-28] CI endurecida: actions por SHA, cache, cancelamento e wheel mais estrito (fecha a pendência da etapa 1)

**Decisão.**

- As actions dos três workflows são fixadas pelo SHA do commit, com a versão em comentário e sem trocar de versão
  maior. O `pip-audit` do `uvx` usa a versão do `uv.lock` (2.10.1).
- Na matriz, `astral-sh/setup-uv` substitui o `pip install uv` (o uv continua 0.12.13) e guarda os pacotes, um cache
  por sistema e versão do Python: sem o `cache-suffix`, 3.11 e 3.12 dividiam a mesma chave no Ubuntu. O job `pacote`
  passou a usar o cache do npm.
- Num PR, um push novo cancela a execução anterior. No `main` nada é cancelado, para cada commit ter o seu resultado.
- `conferir_wheel` reprova `index.html` que não cita nenhum asset da SPA, arquivo que um chunk importa ou pré-carrega e
  não está no wheel e, sem traceback, diretório ou sdist.
- A varredura de receitas de instalação dos testes vê `+`, `.format`, atributo, `uv add` e `pipx run`.

**Medido** (três execuções do `main` antes, três do PR depois): total de 203 a 205 s antes e de 194 a 201 s depois;
instalar o uv e sincronizar no Windows caiu de 16 a 35 s para 7 a 16 s. O ganho veio da `setup-uv`: com o cache cheio
o tempo foi praticamente o mesmo do cache vazio. O total é dominado pelo `pytest` no Windows (116 a 165 s), que varia
mais do que o ganho.

**Limitações.** (a) Action fixada por SHA não recebe correção sozinha; `docs/QUALIDADE.md` diz como atualizar. (b) Os
workflows manuais mudaram só nas linhas `uses:` e não foram executados depois disso. (c) O front não usa `import()`
hoje: a conferência dos chunks segue o formato do Vite 8.4.5 e é coberta por teste, não por um build real.

## [2026-12-28] Guias de `docs/` com os caminhos de hoje (fecha a pendência da etapa 1)

**Contexto.** A etapa 1 reescreveu os documentos principais, mas `CONTRATOS.md`, `PLANO.md`, `INTEGRACOES.md`,
`IA-CAMADA.md` e outros guias ainda citavam `server/`, `cli/`, `notion_starter` e links para os repositórios antigos.

**Decisão.** Guia em uso foi atualizado para `src/felixo_notion_mcp/`, conferido no código. `AGENTES.md` (playbook de
junho) não foi reescrito: ganhou um aviso de documento histórico. No `PLANO.md`, a visão, o diagrama e o "Estado atual"
foram atualizados; as fases entregues ficaram com os caminhos da época e um aviso no topo.

**Corrigido junto, por estar errado no texto.** `CONTRATOS.md` não tinha quatro rotas que existem (`health`,
`databases`, `databases/{id}` e `github/atualizar`); a tabela do `MCP.md` omitia 6 das 18 ferramentas de tarefas e
conteúdo; o `INFRA.md` mandava servir `config.wsgi` a partir de `server/`, que não existe; e o `.env.example` dizia
que o modo debug aceita qualquer host.

**Limitações.** (a) O checklist de deploy do `INFRA.md` foi escrito lendo o código; ninguém subiu o servidor com
`gunicorn` ou `uvicorn` para conferir. (b) A API REST não tem login: o checklist agora avisa, mas o código não mudou.
(c) O copiloto de `services/ia.py` só é acessível por Python; nenhuma borda o expõe.

## [2026-12-28] Launcher: um teste de checkout só e pergunta antes do `npm install` (fecha a pendência da etapa 1)

**Contexto.** O predicado já tinha saído para `core.instalacao`, mas `core.config` e `core.origem` faziam contas
próprias, e um `pyproject.toml` perdido em `site-packages` ainda punha o menu em modo checkout.

**Decisão.**

- `raiz_e_checkout` é a única resposta e exige `pyproject.toml` **e** `src/felixo_notion_mcp` na raiz. Ficou em
  `core.instalacao`, e não em `core.config` como a tarefa sugeria: a CLI já a usava dali.
- O Iniciar tudo pergunta antes do `npm install`. Sem terminal (CI, pipe) não pergunta nem instala: diz como instalar
  e termina. O Instalar/Setup não pergunta, porque escolhê-lo já é o pedido.
- O aviso do `.venv` recusado traz a última linha do erro da sonda e diz em que Python o Instalar/Setup vai instalar.
  Ele continua instalando no Python que roda o menu, e não no `.venv` recusado.
- O menu sobe o Django e o MCP por `python -m`, com a raiz como pasta atual. A docstring do `manage.py` estava certa;
  quem a contrariava era o launcher.

**Limitação.** As perguntas mais antigas do menu (extra `app`, SDK MCP, database, dependências do próprio menu) seguem
sem a guarda de terminal; só a do front, que é nova, a tem.

## [2026-12-28] `editar-linha` só com `Projeto`: a relação é gravada mesmo sem outra coluna

**Contexto.** O preflight tira `Projeto` dos valores, porque a relação vai por `relacionar`. Quando `Projeto` era a
única coluna pedida, sobrava um pedido vazio e `editar_linha` respondia "Informe ao menos uma propriedade". O lote
(`--arquivo`) tinha o mesmo defeito; `criar`, individual e em lote, já testava se havia coluna antes de editar.

**Decisão.** `_gravar_edicao_linha` (CLI) é a gravação das duas edições. `editar_linha` continua recusando chamada
vazia, e `editar-linha <id> --strict` sem coluna nenhuma continua sendo erro. Se só `Projeto` foi pedido e a URL não
está na GITHUB, a resposta é erro com esse motivo: nada seria gravado, e um sucesso esconderia isso.

**Limitação.** Sem `--strict`, quando a linha tem URL de referência catalogada, vale o projeto dessa URL, com aviso:
`--set "Projeto="` ou outro ID não limpa nem troca a relação. Já era assim quando havia outra coluna no pedido.

## [2026-12-28] Saída em UTF-8 em todas as entradas da CLI (fecha a pendência de 2026-10-10)

**Contexto.** No Windows, com a saída capturada, `doctor` saía com código 2 e `'charmap' codec can't encode character
'✓'`; `--json doctor` e `--help` saíam com os acentos em cp1252. Só `notion_tasks.main` forçava UTF-8.

**Decisão.** A função virou `core.utils.garantir_saida_utf8`, chamada no começo de `unificada.main` (a fachada, que é
também a entrada do binário), `notion_tasks.main` e `launcher.main`. No binário, `PYTHONIOENCODING` e `PYTHONUTF8` não
têm efeito: a correção tem de estar no código. O `notion-automacoes-mcp` ficou de fora, porque o SDK já escreve UTF-8.

**Teste.** `tests/api/cli/test_saida_utf8.py` roda as entradas num processo com cp1252 à força, então o defeito aparece
nos três sistemas. O smoke do binário também roda o `doctor` em texto, e o passo dele no workflow
`validar-atualizacao-nativa.yml` não tem mais `continue-on-error` no Windows.

**Limitação.** Os binários e pacotes já publicados continuam com o defeito até a próxima versão.

## [2026-12-28] Binário Linux construído contra a glibc 2.28 (fecha a pendência de 2026-10-10)

**Contexto.** Construído no `ubuntu-24.04`, o binário exigia a glibc 2.38 e não abria em Ubuntu 22.04, Debian 12 e
RHEL 9. A culpa era do Python do `setup-python`, compilado naquele Ubuntu, e das bibliotecas do sistema que vêm junto.

**Decisão.** No Linux, `validar-atualizacao-nativa.yml` constrói dentro do contêiner `manylinux_2_28`, com o `uv` do
runner e o Python que ele baixa. A 2.28 (RHEL 8) cobre os três sistemas com folga. A imagem oficial abaixo dela
(`manylinux2014`, glibc 2.17) não serve: o Pillow do lock só tem roda a partir da 2.27. Descartado só trocar o Python
e seguir no Ubuntu 24.04: o `uv` poderia escolher rodas mais novas e o PyInstaller copiaria bibliotecas daquele sistema.

**Medido** (runs `52408651649` e, em ramo descartável, `52409284389` e `52410013623`):

- O binário passa em Rocky 8 e 9, Ubuntu 22.04 e Debian 12, sem Python e sem rede, e no smoke com o servidor MCP e no
  ciclo de auto-update em Ubuntu 24.04. Das 65 bibliotecas embutidas, a que mais exige pede a 2.28.
- Ganho junto: o atualizador agora valida o HTTPS em Rocky 8, Rocky 9 e Fedora 42. A `v0.5.0` publicada falha no
  Fedora com `CERTIFICATE_VERIFY_FAILED`; a causa provável é o OpenSSL do Ubuntu, que procura os certificados em
  `/usr/lib/ssl`, pasta que o Fedora não tem.

**Limitações.** (a) Os binários publicados continuam com o defeito até uma Release nova. O `native-release.yml` do
`notion-tasks-cli`, que os constrói, não mudou: a Release-ponte `v0.5.1` sairia com a mesma glibc 2.38 se ele não
receber o mesmo contêiner. (b) Só x64; não há alvo Linux ARM. Alpine (musl) continua fora.

## [2026-12-28] `criar --arquivo`: cada linha pode trazer o corpo em Markdown

**Contexto.** A criação individual já aceitava `--conteudo`. No lote, `conteudo` no JSON era ignorado sem aviso, e no
CSV virava uma propriedade inexistente. O `importar-tarefas` grava corpos, mas pede uma pasta de rascunhos com relações.

**Decisão.** `conteudo` é um campo da linha, no JSON e no CSV, escrito depois das propriedades pela mesma função da
criação individual. No `--dry-run`, `conteudo_planejado` diz quais linhas terão corpo. Se uma linha com corpo falha
depois de criada, ela fica `pendente`, com o código `criacao_incompleta` e o conselho de completá-la pelo ID: o erro
cru dizia "repita o comando", e repetir o lote duplicaria as linhas.

**Limitações.** (a) No CSV de criação, `conteudo` (sem acento, em qualquer caixa) passa a ser reservado: um database com
uma coluna de mesmo nome precisa do JSON, em `propriedades`. `Conteúdo`, com acento, e o CSV do `editar-linha` não
mudam. (b) Rodar o mesmo arquivo duas vezes continua criando as linhas duas vezes; quem precisa pular títulos
existentes usa o `importar-tarefas`. (c) O corpo vem no próprio arquivo: não há `arquivo_md` por linha.

## [2026-12-28] Windows: a troca que falha é avisada e o `.previous` em uso não a impede (fecha a pendência de 2026-10-21)

**Contexto.** Em 21/10 ficaram dois defeitos. O helper que troca o executável roda sem console, e o erro dele se perdia:
o cache já previa o status `troca_falhou`, mas nada o gravava. E uma segunda atualização com o `.previous` ainda em uso
não era aplicada, porque o Windows não deixa sobrescrever um executável que roda.

**Decisão.**

- O helper grava `troca_falhou` com a versão e o motivo no cache da verificação. Todo comando do binário mostra isso no
  stderr até a próxima tentativa ou até a versão mudar. O aviso se repete de propósito: mostrado uma vez só, poderia
  sair num processo sem tela, como o servidor MCP.
- `trocar_arquivo` renomeia o `.previous` antigo para `.previous.em-uso-<número>` antes da troca, o que o Windows permite.
  Ele volta ao lugar se a troca falha e é apagado depois dela ou, se ainda em uso, na seguinte.
- Se nem a restauração funciona, o erro diz onde está o programa anterior. O `.download` não instalado é apagado.
- Descartado relançar o comando original no executável antigo depois da falha: com `update`, ele agendaria outra troca
  sem parar. O aviso pede para repetir o comando.

**Medido** (run `52414422398`, binário deste checkout com a versão 0.4.9 atualizado para a `v0.5.0`): no Windows Server
2022 e 2025, a segunda atualização com o `.previous` em uso foi aplicada; no mesmo run, a `v0.4.1` publicada não a
aplicou em nenhum dos dois. O aviso apareceu em todos os sistemas que rodaram. O validador agora exige os dois pontos no
binário do checkout.

**Limitações.** (a) Os binários publicados continuam com os dois defeitos até uma Release nova. (b) A falha do teste é
provocada (falta o arquivo a instalar), não um bloqueio real do Windows. (c) O runner `macos-14` do workflow não existe
mais no GitHub, e o job dele aparece como cancelado. (d) O job do `macos-15` reprovou nas duas tentativas porque a
consulta ao GitHub falhou, na segunda também com a `v0.4.1` publicada; a causa provável é a cota da API por IP, como em
21/10. Na primeira, o ciclo com o binário parado passou inteiro.

## [2026-12-28] `clonar-database --com-linhas` preserva as ligações entre as linhas (fecha a pendência de 2026-10-26)

**Contexto.** Numa relação do database consigo mesmo, a cópia levava os IDs da origem para uma coluna que aponta para o
clone, e a API os descartava em silêncio: `A` ligada a `B` virava `A -> []` (medido em 26/10).

**Decisão.**

- Duas passadas: criar todas as linhas, trocar cada ID da origem pelo da cópia e só então gravar as ligações. Assim a
  ordem das linhas não importa.
- Uma coluna dupla da origem consigo mesma continua dupla no clone. Antes virava duas colunas simples e independentes;
  como uma simples pode espelhar em si mesma (medido em 17/08), "Bloqueia" ganharia ligações ao contrário. O Notion cria
  o espelho com nome genérico, e a clonagem o renomeia. Só um lado é gravado: o de listas mais curtas, para que uma
  linha com mais de 100 ligações entre pelo outro lado.
- As linhas são lidas antes de criar o clone. Mais de 100 ligações numa coluna simples é recusa sem nada criado.
- Falha depois de o clone existir: ele vai para a lixeira e o erro (`criacao_incompleta`) diz isso, então repetir não
  deixa dois. Se nem isso funcionar, o erro traz o ID e o comando para apagar. Descartado continuar o clone pela metade:
  sem um lugar para guardar o par origem/cópia de cada linha, casar por título erraria com títulos repetidos.

**Limitações.** (a) **Não medido na API real**: os testes usam um Notion falso com os comportamentos já medidos
(descarte silencioso, espelho com nome genérico). (b) Interromper com Ctrl+C, ou perder a resposta da própria criação do
database, ainda deixa o que já foi criado. (c) Ligação para página que não foi copiada, como uma linha na lixeira, fica
de fora. (d) Uma coluna dupla com outro database continua virando simples no clone, para não criar coluna no outro.

## [2026-12-28] As leituras mostram a relação inteira, e não só 25 ligações (fecha a limitação (a) de 2026-10-26)

**Contexto.** A API corta cada relação em 25 referências e avisa por `has_more`. `relacionar` e `clonar-database` já liam o
resto; `conteudo` e `linhas --completo` mostravam só as 25, sem avisar. A revisão dos outros leitores achou o mesmo corte
em mais quatro lugares:

- `TaskList` (áreas): o formulário do front carrega a lista e a regrava ao salvar, o que apagaria as áreas além da 25ª.
- `importar-tarefas --conferir`: acusava como ausente uma ligação que existe depois da 25ª.
- `mover-pagina`: a previsão das ligações perdidas, único registro delas depois do movimento, vinha cortada.
- Preflight de `editar-linha`: um projeto errado além da 25ª ligação não era desligado.

**Decisão.** Um ponto só, `completar_relacoes(cliente, pagina, colunas)`, ao lado do `NotionClient`, usado por todos eles e
também por `relacionar` e pela clonagem, no lugar de `ids_da_relacao_completa`. Descartado completar dentro de
`obter_pagina` e das consultas: quem só quer o título pagaria a leitura.

- **Custo:** só a coluna que vem com `has_more` gera requisição, uma a cada 100 ligações. Quem usa uma coluna só completa
  só ela. `linhas` sem `--completo` não gasta nada.
- Se a leitura do resto falha, o comando falha. Antes, `conteudo` engoliria o erro e devolveria a página sem propriedades.
- A tela de exploração do front só conta as ligações: mostra `25+ vínculo(s)`, sem leitura extra.
- `migrar_hierarquia_subtarefas.py` perdeu o contorno próprio, que leria a mesma relação duas vezes.

**Limitações.** (a) O inventário do workspace continua com 25 ligações por coluna, de propósito e escrito na documentação do
campo: ele é uma busca só, e completar custaria uma leitura por relação longa do workspace. (b) Os testes usam um Notion
falso com o corte medido em 26/10; nada foi lido nem gravado no Notion real desta vez. (c) `people` e `rollup` também são
paginados pela API e seguem sem exame.

## [2026-12-28] `doctor` avisa o clone atrasado e diz de onde vem a credencial (fecha parte das limitações de 2026-10-26)

**Contexto.** O clone do PATH só avança com `pull` manual e chegou a ficar 8 commits atrás sem aviso. E o `doctor` olhava só
`NOTION_TOKEN`: dizia "nenhum token carregado" com um perfil ativo funcionando, ou "token disponível no ambiente" quando
era o perfil que valia.

**Decisão.**

- Item `Clone`, só quando o pacote roda de um checkout: faz `git fetch` da `main` e conta `HEAD..origin/main`. Só a
  referência `origin/main` muda. Atraso é aviso, nunca erro. `ls-remote` foi descartado: sem os commits não há o que contar.
- Cada chamada ao git tem teto de 10 s, não pede senha e não usa pipe no `fetch` (no Windows, matar o git deixa o processo
  de rede segurando o pipe). Sem resposta, vale a última consulta, e o texto diz isso.
- Item `Credencial`: perfil, `NOTION_TOKEN` do ambiente ou `.env`, com o caminho do arquivo e nunca o token. O `.env` passa a
  ser lido como nos comandos. Com perfil ativo, a linha diz também o que `app` e `mcp` usam, porque eles só aplicam perfil
  com `--perfil`.
- `.env` ilegível e `NOTION_PROFILE` inexistente viram erro no `doctor`: com qualquer um dos dois, `notion-tasks` não roda.

**Medido** no Windows, neste checkout: 1,6 s com rede; com um servidor que aceita a conexão e não responde, parou no teto;
sem git no PATH, só avisa.

**Limitações.** (a) `--perfil` continua sem efeito no `doctor`. (b) O Status do menu não mostra o atraso. (c) A comparação é
sempre com a `main`: quem trabalha numa branch também vê o aviso quando a `main` avança.

## [2026-12-28] A troca do `notion-tasks` do PATH vira um script que se pode repetir

**Contexto.** A instalação de 2026-10-26 (clone fixo, venv próprio, comandos copiados) foi feita à mão numa máquina. Repetir nas
outras pedia seguir a receita do `AGENTS.md` passo a passo.

**Decisão.** `scripts/instalar_notion_tasks.py`, um arquivo só com a biblioteca padrão, igual nos três sistemas.

- **O que é da pessoa não muda.** Clone sujo ou fora da `main`, comando de outra origem: o script para. Desinstalar o legado
  continua manual. O comando é reconhecido como nosso pelo caminho do venv, que o pip grava dentro do executável.
- **O PATH não é editado.** No Windows os comandos vão para `%LOCALAPPDATA%\Microsoft\WindowsApps`, que já está no PATH da conta.
  Gravar no registro foi descartado: um erro ali estragaria o PATH da pessoa. Nos outros sistemas, `~/.local/bin`.
- **Cópia, e não atalho.** Um `.cmd` estragaria argumentos com `%` e `&`, e link simbólico no Windows pede permissão.
- **Dois casos do Windows param antes de começar:** Python da Microsoft Store (grava em área isolada) e caminho com acento em
  Python anterior ao 3.13 (o `.pth` do pacote editável não é lido; entrada de 2026-10-21).

**Validação.** A CI roda o script de verdade, duas vezes seguidas, em Ubuntu, Windows e macOS; as recusas têm teste sem rede.

**Limitações.** (a) A instalação de 2026-10-26 usa outro venv: o script a trata como alheia, e os três executáveis copiados à
mão precisam sair antes. (b) Nenhuma máquina da equipe foi trocada ainda. (c) Os dois casos do Windows foram testados só por
simulação.

## [2026-12-28] O anexo acima do limite do workspace é recusado antes do upload (fecha a limitação (a) de 2026-11-04)

**Contexto.** A guarda local era de 20 MB fixos. Num workspace gratuito, que aceita 5 MB por arquivo, um arquivo entre 5 e
20 MB passava por ela e só falhava na API.

**Decisão.** A checagem fica em `NotionClient.enviar_arquivo`, por onde passam a CLI, o MCP, a biblioteca, o ícone e a capa.

- Até 5 MB nada muda: é o menor limite entre os planos, segundo a documentação oficial, e não há consulta extra.
- Acima disso, lê `bot.workspace_limits.max_file_upload_size_in_bytes` em `GET /users/me` e recusa com `ValueError` antes de
  criar o upload. O teto de 20 MB (parte única) continua valendo.
- A leitura vai com `Notion-Version: 2026-03-11`: a documentação atual só descreve essa versão e a `2026-12-01`, e nelas o
  campo é obrigatório. As outras chamadas seguem na versão padrão.
- Sem o campo na resposta (`bot` vazio), vale só o teto de 20 MB, e a API decide. Erro na própria leitura sobe como os outros.
- O limite não fica em cache: é uma leitura curta por arquivo grande, e o servidor MCP, que vive muito, não guarda o limite de
  um plano que mudou.

**Limitações.** (a) Testado com HTTP simulado; nada foi lido nem enviado no Notion real desta vez. (b) O envio em várias partes,
para arquivos acima de 20 MB em plano pago, continua fora. (c) Ícone e capa seguem reduzidos a 5 MB em qualquer plano.

## [2026-12-28] "Tarefas relacionadas" traz o motivo mesmo quando o corpo já cita a tarefa

**Contexto.** O `importar-tarefas` pulava a ligação cujo link aparecia em qualquer lugar da página. Um rascunho que citava
`chave:b` no contexto ficava sem a linha de B na seção, e o motivo da relação se perdia. O `--conferir` usava a mesma regra e
não acusava.

**Decisão.** Só conta a linha própria dentro da seção "Tarefas relacionadas": a tarefa da linha é a do primeiro link dela.
`itens_sem_linha` (`domain/rascunhos_de_tarefas.py`) decide isso para a gravação e para a conferência.

- Link no motivo de outra ligação também não conta.
- Rodar de novo um lote antigo acrescenta, uma vez, as linhas que faltaram. Nada do corpo é reescrito.

**Limitações.** (a) Duas relações diferentes entre as mesmas tarefas: se a segunda entra numa importação posterior, a linha da
primeira já basta e o motivo novo não é escrito (já era assim). (b) Testado com o workspace em memória e com a ida e volta
pelos blocos; nada foi gravado no Notion real.

## [2026-12-28] Texto cortado por um atalho `.cmd` é recusado, em vez de gravado pela metade

**Contexto.** Chamado por um `.cmd` (o de 2026-10-19 ainda existe em pelo menos uma máquina), o `notion-tasks` recebia só o
que vinha antes da primeira quebra de linha: o cmd.exe descarta o resto, inclusive as opções seguintes, como `--dry-run`.
`--append "Resumo=\n\nnota"` virava `Resumo=` e o comando gravava um acréscimo vazio dizendo que deu certo.

**Decisão.** O remédio é o executável que o `scripts/instalar_notion_tasks.py` já põe no PATH, que não passa pelo cmd.exe. O
que faltava era o atalho antigo falhar em voz alta:

- **A CLI recusa a aspa aberta** (`_recusar_argumento_cortado`, só no Windows), antes de falar com o Notion. O corte deixa a
  linha de comando sem a aspa final, e quem decide isso é o leitor de argumentos do próprio Windows. Vale também para
  `notion-automacoes tasks`.
- **`--append "Coluna="` é recusado** em qualquer sistema: acrescentar nada nunca é a intenção. `--set "Coluna="` continua
  limpando a coluna.
- **O instalador trata `.cmd` e `.bat` como alheios**, mesmo que chamem o venv dele (antes, gravaria um `.exe` com nome de
  `.cmd`), e a recusa diz para apagar o atalho.

**Validação.** Na CI do Windows, processos de verdade: o `.exe` entrega texto de várias linhas com `"`, `&`, `%`, `^` e acento;
o `.cmd` com quebra de linha é recusado e, sem quebra, segue valendo. O job do instalador confere o comando instalado.

**Limitações.** (a) Pelo `.cmd`, dois cortes podem não deixar aspa aberta e passar: texto sem nenhum espaço, que quem chama não põe
entre aspas, e texto com aspas dentro vindo do PowerShell 5.1, que não as protege. (b) `%` e `&` continuam estragados pelo
`.cmd`. (c) Os comandos `app` e `mcp` não têm a checagem: não recebem texto. (d) Nenhuma máquina foi trocada.

## [2026-12-28] Extrator de artigos devolve Markdown só com o miolo, imagens no lugar e citações inteiras

**Contexto.** Ao pôr um artigo avulso de revista na biblioteca, o `extrair_artigo` trouxe anúncios e newsletter junto do texto,
deixou as imagens só numa lista, sem posição, e o PDF exigiu um script escrito à mão. A revista ainda abre `<blockquote>` dentro
de um `<p>`, com o texto da citação solto, e um conversor comum perde esse texto.

**Decisão.** `integrations/html_markdown.py` monta uma árvore com a biblioteca padrão, escolhe o contêiner do artigo, poda e
escreve o Markdown já com os metadados do `artigo-pdf`.

- O resultado vai no campo novo `markdown` do `ArtigoExtraido`. O `texto` não mudou: quem o consome segue igual.
- Comando novo `artigo-markdown <url> <saida.md>`. O encadeamento completo (traduzir, PDF, capa, rascunho) ficou de fora:
  cada passo já tem o seu comando.
- As regras são genéricas (tag, nome de classe, "leia também" só com links da casa). Caixa de nome suspeito que guarda metade do
  texto ou mais fica, porque há sites com `has-sidebar` na caixa do artigo inteiro.
- O `<p>` é só uma quebra, sem filhos: é isso que faz o texto solto sobreviver ao HTML fechado fora de ordem.

**Validação.** Na página que originou a tarefa: 8 imagens, nenhum anúncio, citações completas. Em outros sete sites, o texto que
ficou fora do Markdown era patrocínio, chamada de outro post ou título repetido. Nenhum artigo foi copiado para o repositório.

**Limitações.** (a) Célula de tabela vira parágrafo solto. (b) Página montada por JavaScript ou atrás de login não traz o texto.
(c) Sem data na página, `data` sai vazia e o `artigo-pdf` pede para preencher. (d) Site sem `<article>`, `<main>` nem classe
conhecida pode trazer sobras do menu.

## [2026-12-28] `traduzir` aceita o Codex CLI como provedor e preserva os metadados do Markdown

**Contexto.** Em 2026-11-16 um artigo precisou de tradução numa máquina sem `OPENROUTER_API_KEY`, e o comando só sabia usar o
OpenRouter: saiu por um script avulso que ligava o Codex CLI, já logado, ao `traduzir_markdown`. O comando também mandava o bloco
de metadados para a IA, que podia traduzir as chaves que o `artigo-pdf` lê.

**Decisão.**

- `integrations/codex_cli.py` implementa o `ProvedorIA` com um `codex exec` por trecho. O comando é o que o script avulso
  mediu (cerca de 30 s por trecho), mais `--disable shell_tool`: o texto vem da web e não deve poder ler arquivos da máquina.
- `traduzir --provedor codex` é sempre um pedido explícito. Sem chave, o comando **não** troca para o Codex sozinho: isso
  gastaria a cota da conta do ChatGPT sem a pessoa pedir.
- `traduzir_artigo` traduz só o corpo, com qualquer provedor. `--titulo` troca o `titulo` e guarda o de origem em
  `titulo_original`. Sem ele, a saída avisa: o `artigo-pdf` entende título igual ao original como texto não traduzido.
- No tempo limite (5 min por trecho), morre a árvore de processos: o `codex` do PATH costuma ser um atalho, e matar só ele
  deixaria o Codex rodando.

**Validação.** Testes com um `codex` de mentira no PATH, com processos de verdade nos três sistemas da CI: prompt em UTF-8, falta
de login, cota esgotada, resposta vazia e tempo limite. Nenhum teste chama o Codex real.

**Limitações.** (a) O `--disable shell_tool` foi conferido no `codex features list` da versão 0.163.0, não numa tradução real.
(b) A `descricao` dos metadados fica no idioma de origem. (c) Não há conferência de imagens e links depois da tradução. (d) A
ferramenta MCP `notion.translate_markdown` segue só com o OpenRouter e sem tratar metadados.

## [2026-12-29] `relacionar` relê a relação depois de gravar e falha se ela não ficou

**Contexto.** A leitura inteira (mais de 25 ligações) e o limite de 100 já estavam no comando. Faltava a conferência: ligar
é ler a lista, somar e regravar tudo, então duas sessões na mesma guarda-chuva podem apagar a ligação uma da outra, e o
comando dizia "ligada" do mesmo jeito.

**Decisão.** Depois de cada PATCH, a ponta é relida pela mesma função da primeira leitura. Se falta um ID gravado, ou se o ID
desfeito continua lá, sai `RelacaoNaoConfirmadaError` (código `erro_operacao`) com os IDs. No lote, só aquele par falha.
A resposta do PATCH não serve de prova: ela mostra a própria gravação, e não a que veio por cima.

**Limitações.** (a) Cada ponta gravada custa uma leitura a mais, e outra a cada 100 ligações quando passa de 25. (b) Só vê a
perda que acontece até a releitura; quem grava por cima depois disso não é detectado. (c) A corrida foi provada com cliente
falso, não no Notion real.

## [2026-12-29] `criar --pular-existentes`: repetir a criação sem duplicar a linha

**Contexto.** Rodar o mesmo lote duas vezes duplicava tudo, e cada agente escrevia o próprio script para pular títulos já
criados. O `importar-tarefas` já pula, mas compara o título letra por letra e pede uma pasta de rascunhos.

**Decisão.**

- A regra fica em `services/tarefas.py` (`LinhasExistentes`), e a CLI só a usa, na criação individual e no `--arquivo`.
- O título é comparado sem diferenciar maiúsculas, acentos, espaços repetidos e tipo de traço (`—` ou `-`). O resto do texto conta.
- No lote, `chave` é opcional e vale no lugar do título. Ela é gravada na coluna de texto `Origem`, a mesma que o
  `importar-planilha` usa. Sem essa coluna, o comando recusa antes de criar qualquer linha.
- Linha de mesmo título e `Origem` vazia também conta como existente: a chave é gravada depois da criação, e uma falha entre
  as duas deixaria uma linha que a próxima rodada duplicaria.
- A linha pulada volta com o estado `existente` e o `page_id`, sem ser alterada nem passar pelo preflight. A repetida dentro
  do próprio arquivo também é pulada.
- O database é lido inteiro uma vez por chamada, com `consultar_database`: ele falha quando não consegue ler, e o
  `listar_linhas` devolveria uma lista vazia, que faria criar tudo de novo.

**Limitações.** (a) Sem a opção, nada muda: `criar` continua sem conferir, e `chave` no CSV continua sendo uma coluna do
database. (b) Duas sessões criando a mesma linha ao mesmo tempo ainda duplicam. (c) Uma linha que ficou `pendente` é pulada na
repetição: complete-a pelo `page_id`. (d) Provado com cliente falso, não no Notion real.

## [2026-12-29] `atualizar-github` com um token por conta traz os privados de cada uma

**Contexto.** Com um `GITHUB_TOKEN` só, os privados das outras contas nunca entravam no database GITHUB, e as tarefas sobre
eles nasciam sem `Projeto`.

**Decisão.**

- O token de cada conta vem de `GITHUB_TOKEN_<LOGIN>` (maiúsculas, `_` no lugar de `-`), no ambiente ou no `.env`. Não há flag
  para isso: o token não passa pelo comando, e a CLI, a API local, o MCP e o menu usam a mesma regra (`GitHubClient.da_conta`).
- Conta sem token próprio, ou com o token de outro login, segue só com os públicos e entra em `avisos`, campo novo do resumo.
- README de repositório privado lido com o token próprio da conta não é copiado: viraria subpágina visível no workspace. O
  README privado da conta do `GITHUB_TOKEN` continua sendo copiado, como antes.
- `--sem-readme` aceita contas (`--sem-readme conta-dois`); sozinho, continua valendo para todas. Conta que não está em
  `--contas` é recusada, porque um erro de digitação copiaria o README.
- Token com caractere inválido dá um erro que não o cita (a mensagem do `requests` trazia o cabeçalho inteiro).

**Limitações.** (a) Privados de organização continuam fora: o token é sempre de uma pessoa. (b) A descrição do repositório
privado vai para o Notion, com as outras propriedades. (c) Provado com a API do GitHub falsa, sem token real de outra conta.

## [2026-12-29] MCP: `replace_text`, contagem no `append_content` e recuo no `translate_markdown`; falha ao ler o README não apaga a cópia

**Contexto.** Três pendências da entrada de 26/10/2026 sobre o MCP, e uma perda achada na leitura do `atualizar-github`.

**Decisão.**

- `notion.replace_text(block_id, antigo, novo, todas=False)` é o `trocar_trecho` da CLI no MCP: o caminho para o bloco com
  menção, equação, sublinhado ou cor, que o `edit_block` recusa. Ficou de fora um `aceitar_perda_de_formatacao` no
  `edit_block`, porque liberaria apagar menção. A anotação é `idempotentHint=False`: repetir pode trocar de novo.
- `append_content` devolve `blocos_anexados` como inteiro (saía o `ResultadoEscrita`, que o teste não pegava porque se compara
  com `int`) e ganha `blocos_criados`, como o `escrever` da CLI.
- `translate_markdown` usa `_markdown_obrigatorio`. O `strip()` do serviço também tirava o recuo, da resposta de cada trecho:
  agora só as linhas vazias do começo e o espaço do fim saem. Vale para o `traduzir` da CLI.
- `atualizar-github`: uma falha em `detalhar_repo` virava "README vazio", que apagava a subpágina e zerava o hash. Agora a
  subpágina e o hash ficam, e `Atualizado em` não avança, para o `--apenas-mudancas` tentar de novo.

**Limitações.** (a) `replace_text` foi provado com a API do Notion falsa, não com uma menção real. (b) O modelo pode devolver a
tradução sem o recuo, mesmo recebendo o texto com ele. (c) Se o README for lido e a **escrita** da cópia nova falhar no Notion,
a antiga já saiu e o hash novo já foi gravado: a cópia só volta quando o README mudar.
