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
> entrada "Etapa 1 do monolito", no fim deste arquivo. (Desde 2026-12-29 essa entrada está
> em [`docs/ia-archive/IA-ARCHIVE-2026-07-a-10.md`](docs/ia-archive/IA-ARCHIVE-2026-07-a-10.md).)

---

## 📊 ESTADO ATUAL (RESUMO VIVO)

<!--
  EXCEÇÃO à regra append-only: esta seção é um RESUMO reescrevível.
  Ela responde "onde o projeto está AGORA" em poucas linhas. Reescreva-a
  livremente a cada mudança de estado — o histórico detalhado continua
  protegido nas seções datadas abaixo e nos archives.
-->

Última atualização: [2026-12-29] — gate, histórico, e as decisões e pendências das entradas
arquivadas. O resto é de 2026-10-26 ou antes e não foi reconferido: o que mudou em novembro e
dezembro está nas entradas datadas abaixo.

- **Fase**: etapa 1 do monolito concluída e no `main` (PR #4, mesclado em 2026-10-08). O hub e
  os três módulos (`notion-starter`, `notion-tasks-cli`,
  `notion-workspace-app`) viraram um pacote só, `felixo-notion-mcp` `0.6.0.dev0`, em
  camadas `domain`, `services`, `repositories`, `integrations`, `api` e `core`. Não há
  mais `modules/`: o código vive em `src/felixo_notion_mcp/`. As etapas 2 a 4 (paridade
  MCP, modo hospedado, migração dos consumidores e distribuição) seguem a spec de
  `docs/superpowers/specs/2026-10-07-monolito-felixo-notion-mcp-design.md` (o andamento
  delas não foi reconferido em 2026-10-26).
- **Gate**: `uv sync --locked --all-extras`, `uv run ruff check .` e
  `uv run python -m pytest` (2746 passed, 4 skipped no Windows, CI de 2026-12-29), mais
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
  [`docs/ia-archive/IA-ARCHIVE-2026-06.md`](docs/ia-archive/IA-ARCHIVE-2026-06.md); os de
  **2026-07-06 a 2026-10-21** em [`docs/ia-archive/IA-ARCHIVE-2026-07-a-10.md`](docs/ia-archive/IA-ARCHIVE-2026-07-a-10.md),
  e é lá que está toda entrada desse período citada neste arquivo; os
  `IA.md` dos três módulos, na íntegra, em
  [`docs/ia-archive/`](docs/ia-archive/) (`IA-notion-starter.md`,
  `IA-notion-tasks-cli.md`, `IA-notion-workspace-app.md`).
- **Estado legal**: o pacote e o repositório identificam `Felipe Alcantara` como
  titular; colaboradores não alteram essa titularidade.
- **Decisões vigentes que estão no archive** (a data leva à entrada):
  - regra de operação importante vira comportamento da ferramenta, não só texto; escrita em
    lote começa com `--dry-run`, pode ser interrompida e repetida, espera em 429/409/5xx e
    termina relendo uma amostra (2026-08-17);
  - a credencial segue a ordem `--perfil`, perfil ativo, ambiente (2026-08-23); a exceção é
    `NOTION_SEM_PERFIL=1` (2026-12-22);
  - backup de conteúdo do Notion nunca fica dentro do repositório (2026-09-26);
  - script ou decisão nova para editar workspaces vira feature do pacote, com teste (2026-09-27);
  - pacote único em camadas; até a etapa 4, a interface mantém a marca "Automações do Notion"
    e nada instala `felixo-notion-mcp` por nome, só pelo checkout (2026-10-07);
  - no MCP, falha prevista sai como `ToolError` com o motivo, e erro inesperado não leva
    detalhe interno ao modelo (2026-10-19);
  - a biblioteca não verifica nem bloqueia por licença de conteúdo; modelo nativo do Notion só
    se cria pela interface, porque a API pública não tem como (2026-10-20).
- **Pendências abertas que estão no archive**:
  - etapa 4: garantir o nome `felixo-notion-mcp` no PyPI antes de publicar (2026-10-07); binário
    assinado e avisos do SmartScreen e do Gatekeeper vistos numa tela (2026-10-10 e 2026-10-21);
  - os 3 avisos do lint do `front/` sobre efeitos do React (2026-10-19) e um teste intermitente
    sob carga, não identificado (2026-10-19);
  - "Rodar exemplo" do menu usa `examples/`, que só existe no checkout (2026-10-21);
  - a CLI só grava a descrição de um database ao criá-lo (2026-08-10);
  - com o mantenedor: os 51 pares de subtarefas ambíguos e as colunas `(antiga)` (2026-10-21) e
    as refs dos PRs #2 e #3, que dependem do Suporte do GitHub (2026-09-26).
- **Próximos passos** (2026-12-30): a etapa 2 está completa
  ([plano](docs/superpowers/plans/2026-12-29-etapa-2-nucleo.md)). A etapa 3, o servidor por URL, está
  no código e não foi publicada: publicar, a integração no Notion, o DNS e os textos jurídicos são do
  mantenedor ([guia](docs/HOSPEDADO.md)). Depois, a etapa 4. As demais pendências pontuais estão como
  tasks no Notion, inclusive o que a auditoria de 2026-10-26 deixou de fora. Melhorias de
  produto continuam abertas à comunidade.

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

[2026-12-29] Registros de 2026-07-06 a 2026-10-21 movidos na íntegra para
[`docs/ia-archive/IA-ARCHIVE-2026-07-a-10.md`](docs/ia-archive/IA-ARCHIVE-2026-07-a-10.md).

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

## [2026-12-29] `IA.md` compactado: julho a 21/10 vão para o archive

**Contexto.** O arquivo tinha 2.752 linhas e 203 KB. A task de 26/10/2026, aberta com cerca de 1.900
linhas, pedia arquivar agosto e setembro; dois meses depois, isso ainda deixaria mais de 2.200.

**Decisão.** O corte ficou em 26/10: entre as entradas anteriores, quase toda pendência técnica já foi fechada pelas de
dezembro. O que continua valendo ou em aberto foi resumido no Estado atual, com a data da entrada.
`scripts/qualidade/arquivar_ia.py` faz a mudança e se recusa a sobrescrever um archive ou a deixar entrada antiga para trás.

**Limitações.** (a) O script não decide o que é vigente: esse resumo é manual. (b) Não foram
reconferidos o nome no PyPI, o Suporte do GitHub, o teste intermitente, a assinatura dos binários e a contagem dos pares de
subtarefas; as outras pendências foram, no código, na CI ou no schema do Notion.

## [2026-12-29] Ida e volta do Markdown: começo de bloco, crase, colchetes, HTML e entidades também saem com barra

**Contexto.** Fecha a limitação (b) da entrada de 26/10 sobre a ida e volta. Um parágrafo com o texto literal `1. passo`,
`- item`, `---`, `` `a` ``, `[x](y)`, `<b>` ou `&amp;`, lido por `conteudo` e regravado por `escrever`, virava lista, divisória,
código, link, ou perdia a tag.

**Decisão.**

- A leitura escapa em três passos, cada um sobre o Markdown já com as barras do anterior: ênfase, crase, HTML e entidade;
  depois link e imagem; por fim o começo de cada linha. O critério é o de 26/10, só quando a releitura erraria: `[ ] caixa`,
  `a < b`, `<versão>`, `R&D` e uma crase sozinha ficam sem barra.
- O começo de bloco vale para o parágrafo e o callout, e para as linhas seguintes de qualquer bloco com quebra de linha. Num
  item de lista, só o `[ ] ` inicial, que viraria tarefa.
- **A escrita mudou em dois pontos**, porque a barra sozinha não bastava: a limpeza de HTML rodava antes de alguém ler a barra
  (`\<b>` perdia a tag), e o rótulo do link acabava no primeiro `]`, mesmo escapado ou dentro de crases. Markdown escrito à mão
  sem barra é lido como antes, menos o link cujo texto é código com `]` (`a[0]`, por exemplo), que não era reconhecido e agora é.

**O que foi medido.** Num sorteio de 3.914 blocos com todos esses sinais, 2.989 não voltavam iguais; agora, nenhum (o sorteio
está na suíte). Corpus: 10.945 linhas dos `.md` do repositório, nenhuma pior, e uma lida de outro jeito, a do link com `]` em
código. Ler e reler linhas de 5 a 40 mil sinais seguidos continua abaixo de 1 s.

**Limitações.** (a) Não foi conferido na API real, só com os blocos em memória. (b) Continuam sem ida e volta: crase **dentro**
de código inline, `](` dentro do código de um link, entidade na URL de um link, `|` numa célula de tabela. (c) Um parágrafo com
quebra de linha volta com o mesmo texto, mas em um parágrafo por linha, como já era.

## [2026-12-29] `importar-artigos` aceita a sinopse da linha nova e diz quais ficaram sem

**Contexto.** Fecha o que faltava da task aberta com a entrada de 15/12 sobre sinopses: o pipeline virou comando, mas a linha
criada pela importação continuava nascendo sem `## Sinopse`, sem aviso.

**Decisão.**

- A sinopse vem num arquivo à parte, `<chave>.sinopse.md`, e não dentro do `<chave>.md`, porque o `blog-para-biblioteca`
  reescreve o `.md` a cada rodada. O rascunho com sinopse fora do formato A é recusado antes de gravar, como os outros
  problemas do lote.
- O resultado ganhou `sem_sinopse`, também no `--dry-run`: dá para redigir antes de importar. A falta não impede a importação.
- Página que já tem corpo continua intocada; para ela existe o `sinopses-gravar`.
- Nenhum comando chama modelo, como em 15/12: a redação segue sendo de quem opera.
- O portão reprovava autor que é comitê (`ISO/IEC JTC1/SC22/WG14 ... working group`), porque procurava "group" como sobrenome.
  Agora basta uma das siglas, com maiúsculas e palavra inteira.

**Limitações.** (a) Não foi rodado contra o Notion real, só com o database em memória. (b) O rascunho do `blog-para-biblioteca`
não traz `Data de lançamento`, então o portão não confere o ano nele. (c) O dossiê (`sinopses-pendentes`) só existe para linha
já criada; antes da importação, a fonte do redator é o rascunho e o PDF.

## [2026-12-29] Etapa 2 do monolito, partes 1 a 4: contratos, camadas, cliente explícito e registro de operações

**Contexto.** A spec (seção 3) pede cada operação declarada uma vez e a credencial vindo de quem chama. O plano da etapa,
em 11 partes, está em `docs/superpowers/plans/2026-12-29-etapa-2-nucleo.md`.

**Decisão.**

- **Contratos primeiro.** Antes de mexer, a suíte passou a prender a função de cada subcomando da CLI, a lista de ferramentas
  MCP como o cliente a recebe e as rotas REST. Comandos, saídas, ferramentas e rotas não mudaram.
- **`tests/test_arquitetura.py`** lê os imports e falha se uma camada importar outra acima dela, ou se `domain/` e `services/`
  lerem o ambiente, falarem com a rede ou criarem o cliente do Notion.
- **O cliente do Notion é obrigatório nos serviços.** Antes, 22 deles montavam um com a credencial da máquina quando ninguém
  passava, o que num servidor com várias pessoas usaria a conta errada sem aviso.
- **`api/operations/`** declara cada operação uma vez, e o servidor MCP registra uma ferramenta por operação.
- **O `Contexto` para na operação**, que entrega `cliente=`/`tasklist=` ao serviço. A spec dizia "todo caso de uso recebe um
  `Contexto`"; o que impedia o multiusuário era o cliente global, e tirá-lo não exigia trocar a assinatura de todos.
- **O modelo de entrada é a assinatura da função**, de onde o SDK já gera o pydantic e o JSON Schema. A spec previa modelos
  escritos à mão, que repetiriam os mesmos campos.

**Impacto para quem usa por Python.** Serviço chamado sem `cliente=`/`tasklist=` dá `TypeError`; `ingerir` e `sincronizar` não
leem mais `NOTION_DATABASE_ID` nem `NOTION_PROJECTS_DATABASE_ID`. A segunda variável não era usada por nenhum comando e saiu
da documentação.

**Limitações.** (a) A suíte rodou só na CI, e nada foi conferido no workspace real. (b) GitHub e OpenRouter ainda leem a própria
chave do ambiente dentro das operações: o modo hospedado precisa resolver isso antes de oferecê-las. (c) A CLI e o REST ainda não
saem do registro, e 37 comandos da CLI não têm ferramenta MCP (lista em `tests/contrato/test_paridade.py`).

**Com o mantenedor.** A data da troca dos nomes `notion.*` por nomes sem ponto, que quebra quem já os configurou, e a medição da
API `2025-09-03` no workspace real antes de torná-la padrão.

## [2026-12-29] Etapa 2, parte 5: as rotas REST chamam as operações do registro

**Contexto.** O MCP já saía de `api/operations/`; o REST ainda falava direto com os serviços e repetia os campos da tarefa e o
resumo do GitHub.

**Decisão.**

- **Cada rota chama uma operação**, e o corpo do JSON é lido pela assinatura dela: campo novo na operação passa a ser aceito
  na rota sem outra lista de campos. `test_rest_so_chega_aos_servicos_pelas_operacoes` impede o atalho de volta.
- **Operação pode não ter ferramenta MCP (`mcp=None`).** Listar e criar com os oito campos, editar, opções, database atual,
  databases e explorar entraram assim. Dar nome a elas no MCP depende da troca dos nomes `notion.*`, que é do mantenedor.
- **`notion.list_tasks` e `notion.create_task` continuam com cinco campos**, como recorte das completas. Ampliá-las mudaria o
  que o cliente MCP recebe.
- As mensagens de erro e os campos exatos do REST foram presos em `tests/contrato/test_contrato_rest.py` antes da mudança, e
  passaram na CI sobre o código antigo.

**Limitações.** (a) A suíte rodou só na CI, e o front não foi aberto contra o Notion real. (b) `api/http/rest/serializers.py`
saiu: quem importava `tarefa_para_dict` usa `tarefa_completa_dict`, em `api/operations/tarefas.py`.

## [2026-12-29] Etapa 2, parte 6: tarefas em qualquer database, com as colunas detectadas

**Contexto.** `listar`, `criar`, `mover` e `concluir` só funcionavam num database com `Tarefa`, `Etapa` e `Prazo`. O Felixo AI
Core já reconhecia as colunas pelo tipo e pelo nome.

**Decisão.**

- **`domain/colunas_de_tarefa.py`** decide pela mesma ordem do AI Core (`pickStatusPropertyName`), olhando só nome e tipo, que
  são iguais no schema e na página: a coluna lida é sempre a gravada.
- **Mais conservador que o AI Core, porque aqui o resultado também é gravado.** Um `select` sem nome de status nunca serve, uma
  data sem nome de prazo também não, e duas colunas `status` sem nome de status deixam o campo sem coluna.
- **Quem usa as colunas padrão não paga requisição a mais.** O pedido vai com elas; só um 400 do Notion, que não grava nada, faz
  ler o schema e repetir com as detectadas. Se o pedido corrigido for igual, o erro original volta como veio.
- **Checkbox de concluída vira um status de dois valores** (`Concluída` e `Não concluída`), e os comandos passam a servir sem
  caso especial nas bordas.
- **Opção que não existe não é criada.** Num `select` o Notion criaria a opção ao gravar: editar recusa e lista as que existem;
  criar segue ignorando o status que não cabe, como já fazia em database genérico.

**Muda para quem cria linha em database genérico:** o status e o prazo passados, antes ignorados em silêncio, agora entram se a
coluna for reconhecida.

**Limitações.** (a) Provado com cliente falso que recusa como a API, não no Notion real. (b) `duracao` e `areas` seguem só pelos
nomes padrão. (c) Num database com coluna de status **e** checkbox de concluída, só o status é gravado.

## [2026-12-29] Etapa 2, parte 7: funções do blog e um conversor de Markdown só

**Contexto.** O Felixo Editor importava artigos do Notion e gravava de volta a URL e o status, com um conversor próprio. A spec
(3.3) traz as duas funções para cá e pede um conversor único.

**Decisão.**

- **Um conversor, com `artigo=True`** para o Markdown que vai ser publicado: listas sem linha em branco, numeração real, callout
  com emoji, texto alternativo em toda imagem e comentário HTML no bloco sem equivalente. O padrão não mudou, porque é a saída de
  `conteudo` na CLI e de `notion.read_page_content` no MCP.
- **Os casos do editor viraram testes** (`tests/domain/test_content_artigo.py`). Duas saídas diferem de propósito: itálico com
  `*`, e tabela convertida em vez de comentário. O conteúdo aninhado, que lá sumia, aqui aparece.
- **`services/publicacao.py`** tem `importar_artigo` (baixa as imagens ou avisa que as URLs expiram) e `registrar_publicacao`.
- **`registrar_publicacao` erra menos que o original.** Ele casava qualquer "public" na opção e gravaria "A publicar" ou "Não
  publicado"; agora a opção tem de começar por "publicado". E um link que já existe só é trocado na coluna da publicação.
- **Sem comando nem ferramenta por enquanto.** O nome no MCP depende da troca dos nomes `notion.*`, e o teste de paridade recusa
  comando da CLI sem ferramenta. As funções só são chamadas por Python até lá.

**Limitações.** (a) Provado com cliente falso, não no Notion real nem no editor. (b) O `felixo-blog` segue com o código dele: a
troca é da etapa 4. (c) O Markdown de artigo é para publicar; regravá-lo no Notion perderia o callout.

## [2026-12-29] Etapa 2, parte 8: 11 comandos da CLI saem do registro de operações, e por que parou aí

**Contexto.** O MCP e o REST já saíam de `api/operations/`; a CLI ainda falava direto com os serviços e repetia os campos da
tarefa e a montagem das colunas de `criar-database`.

**Decisão.**

- **Contrato antes da troca.** `tests/contrato/test_saida_cli.py` prende o que cada comando pede ao Notion, a resposta e as
  recusas. Ele passou na CI sobre o código antigo, num commit só de testes, antes de qualquer comando mudar.
- **A função `cmd_*` continua**, como as views do REST: lê os argumentos, aceita link no lugar do ID e chama a operação. Gerar o
  parser das operações mudaria nomes, ajuda e mensagens, que são contrato.
- **Só entrou o que era igual:** `listar`, `ler`, `criar`, `editar`, `opcoes`, `criar-database`, `clonar-database`,
  `mover-database`, `buscar`, `anexar-arquivo` e `aparencia`.
- **O resto espera a parte 10.** Nos outros comandos com operação, a da ferramenta MCP tem menos opções ou responde diferente.
  Completá-la muda o contrato do MCP. O motivo de cada um está no plano da etapa.

**Limitações.** (a) A suíte rodou só na CI, e nada foi conferido no Notion real. (b) Achado e não corrigido: em
`notion.ensure_daily_log_day` e `notion.carry_over_daily_log`, o Markdown do corpo perde o recuo da primeira linha, o defeito que
`append_content` e `edit_block` tinham até 2026-10-26.

## [2026-12-30] Etapa 2, parte 10: ferramentas MCP sem ponto e em português, com os nomes antigos ainda aceitos

**Contexto.** A API do Claude só aceita `[a-zA-Z0-9_-]` em nome de ferramenta, e as 31 se chamavam `notion.<inglês>`. O
mantenedor liberou a troca em 30/12. As partes 8 e 9 dependiam dela.

**Decisão.**

- **O nome da ferramenta é o da função da operação**, igual ao comando da CLI com `_`. A única exceção é `trocar_trecho`, que na
  CLI é `editar-bloco --trocar`.
- **`tools/list` mostra só os novos; `tools/call` aceita os dois** até a 0.7.0. Listar os dois dobraria o contexto do modelo.
  `tests/contrato/nomes_antigos_mcp.json` guarda os argumentos de cada antigo, e o teste falha se uma chamada que valia deixar
  de valer.
- **`apagar_bloco` só executa com `confirmar=true`.** O AI Core pergunta antes de ferramentas com `delete` no nome, e o nome
  novo não casa com essa regra. Pelo nome antigo, nada muda.
- **`listar`, `criar`, `mover` e `concluir` devolvem os oito campos** no MCP, na CLI e no REST. As versões de cinco campos saíram.
- **O corpo do Registro diário guarda o recuo da primeira linha** (`markdown_opcional`), o achado da parte 8.

**Limitações.** (a) Regra de permissão do cliente escrita com o nome antigo não vale para o novo, nem para bloquear: está em
`docs/MCP.md`. (b) Conferido em 30/12: nem `~/.claude.json`, nem `~/.codex/config.toml`, nem um processo em execução usavam este
servidor nesta máquina. A lista de servidores do AI Core não foi aberta, porque guarda segredos.

## [2026-12-30] Etapa 2, parte 8 (fim): a operação tem as opções da CLI, e o MCP devolve o envelope de erro dela

**Contexto.** Em 29/12, 20 comandos ficaram fora do registro porque a operação deles tinha menos opções ou respondia diferente,
e completá-la mudava o MCP. Com os nomes decididos, dava para completar.

**Decisão.**

- **Contrato antes da troca:** `tests/contrato/test_delegacao_cli.py` prende o que cada comando entrega ao serviço e o que
  responde. Passou sobre o código antigo num commit só de testes.
- **`escrever --substituir` é a operação `substituir_conteudo`**, destrutiva e com `confirmar`. `escrever` só acrescenta.
- **`apagar_bloco` lê o alvo antes** e recusa subpágina e database sem `forcar_tipos_arriscados`; **`mover_pagina` prevê** as
  colunas que se perderiam. Vale também pelos nomes antigos.
- **`aceitar_perda_de_formatacao` entrou no MCP**, revendo a decisão de 29/12: recusar continua sendo o padrão.
- **`Contexto` leva o GitHub e o progresso.** `criar_github` tira do ambiente a decisão de qual token usar, metade da limitação (b)
  de 29/12; o OpenRouter ainda lê a chave dele do ambiente.
- **Erro do MCP = envelope da CLI**, sem "notion-tasks" nos comandos citados e sem o perfil ativo no 404. `EscritaAbaixoDeDatabaseError`,
  por exemplo, chegava ao modelo como "Error executing tool", sem motivo.

**Muda na CLI.** Link sem ID em `ordenar-view`, `importar-tarefas` e nas opções `--origem` e `--relatorios` do `registro-diario` sai
com o código `id_invalido`, como nos outros comandos (era `validacao`). A mensagem e o código de saída são os mesmos.

**Limitações.** (a) Provado com duplos, não no Notion real. (b) `criar` e `editar-linha` ainda têm regra na borda (preflight de
`Projeto`, corpo da linha nova): vai com a parte 9.

## [2026-12-30] Etapa 2, parte 9: todo comando da CLI tem ferramenta MCP, com conjunto essencial e orçamento de contexto

**Contexto.** 37 comandos só existiam na CLI. A spec (3.2) pede paridade, dois conjuntos e um teto medido em teste.

**Decisão.**

- **Os 37 viraram operações**, e a CLI passou a chamá-las. O contrato deles foi preso antes, sobre o código antigo.
- **`services/linhas.py`** recebeu a regra que morava em `notion_tasks.py`: preflight de `Projeto`, corpo da linha nova e o erro que
  leva o ID (`CriacaoIncompletaError`). Com isso o `criar` do MCP serve a qualquer database, com colunas e corpo numa chamada.
- **`importar_artigo` e `registrar_publicacao`** entraram com ferramenta e comando.
- **`essencial=True`** marca 16 operações. `mcp start --conjunto essencial` anuncia só elas; o padrão é `completo`, como na spec.
- **O teto é em caracteres** (`tests/contrato/test_orcamento_mcp.py`): 56 mil no completo, 13 mil no essencial. Para caber, o aviso
  de confirmação saiu das descrições e o servidor o acrescenta pelo efeito, e o `title` que o pydantic repete em cada campo sai do
  schema.
- **Arquivo local que não existe** vira erro de validação com o caminho; antes, o modelo só via "Error executing tool".

**Muda para quem usa hoje.** O cliente MCP que carrega tudo passa de 26,6 mil para 53,8 mil caracteres de definições. Quem não quiser,
`--conjunto essencial`. A CLI ganhou `importar-artigo` e `registrar-publicacao`; nada saiu.

**Limitações.** (a) Provado com duplos, não no Notion real. (b) O tamanho em tokens é estimado. (c) Lote por arquivo segue só na
CLI. (d) As ferramentas de disco ainda não têm `disponibilidade = local`: é da etapa 3.

## [2026-12-30] Etapa 2, parte 11: API do Notion `2025-09-03` como padrão, medida antes no workspace real

**Contexto.** O cliente mandava `2022-06-28` e usava a versão nova só em algumas rotas. A spec (3.4) pede a nova como padrão,
medida no workspace real antes da troca. O mantenedor liberou em 30/12, só para leitura.

**Decisão.**

- **A adaptação mora no `NotionClient`.** Na versão nova, colunas e linhas são do *data source*. Quem chama segue com `database_id`
  e recebe o formato de antes: `get_database` traz `properties`, `buscar` devolve databases e o pai de uma linha é o database.
  Nenhum serviço mudou.
- **`criar_database` manda as colunas em `initial_data_source`, `atualizar_database` as manda para a fonte, e a relação aponta para
  a fonte do database alvo**, como a API exige.
- **Database com zero ou várias fontes é recusado** (`FonteDeDadosIndefinidaError`), com a lista delas.
- **O ID da fonte fica em cache** pelo tempo do schema.
- `NOTION_DATA_SOURCE_VERSION` saiu: é a versão padrão. A Views API continua na `2026-03-11`.

**O que foi medido (30/12, perfil `felipe`, escrita barrada no script).** 118 databases com os mesmos campos e a mesma ordem nas duas
versões; 73 respostas da CLI comparadas, sem diferença que venha do código, fora o `data_source_id` a mais em `pai_atual`
(`mover-pagina --dry-run`); 621 requisições no lugar de 590. O detalhe está no plano da etapa.

**Achado na medição.** Database sem título vem como "New database" no `GET /databases` da versão nova, e só a fonte vem com o título
vazio. O cliente usa a fonte para saber, e o título continua vazio.

**Limitações.** (a) Nenhuma escrita foi feita no Notion real. Criar linha e mexer em coluna já usavam essas rotas em produção; criar
database, não. (b) Num database com várias fontes, a busca mostra o nome da primeira.

## [2026-12-30] Etapa 2: o que a revisão dos PRs achou, e a prova de escrita na API nova

**Contexto.** Uma revisão independente dos PRs #42 a #46 achou dez defeitos. Todos se confirmaram no código; dois já estavam na main.

**Decisão.**

- **Argumento que a ferramenta não tem é recusado**, com a lista dos que existem. O SDK o descartava calado: `criar` com `dry_run`
  criava a linha. `criar` ganhou `dry_run` e `estrito`, e um teste cobra `dry_run` de toda ferramenta cujo comando o tenha.
- **`tests/contrato/test_seguranca_mcp.py` prova a confirmação pelo efeito**: sem `confirmar`, nenhuma escrita sai; com ele, sai.
  Vale para toda operação `DESTRUTIVA`, inclusive as futuras. Conferido por mutação: tirar a trava de cada uma reprova o teste.
- **Mudar coluna usa a fonte única** (`resolver_data_source`) e recusa o database com várias. A escolha da primeira também estava no
  hash do README e no alvo de uma relação nova. O caminho "database sem data source" saiu: a API nova não o tem.
- **`criar` recusa o campo que não cabe**, na `TaskList`, para toda borda, revendo a decisão de 29/12 de ignorá-lo. Na CLI, isso
  passa a valer para `--prazo`, `--duracao` e `--area`; no REST, status que não existe é 400 com as opções.
- **`version` anterior a `2025-09-03` é recusada ao criar o cliente.** Antes, a mensagem mandava compartilhar o database.
- **`core/avisos.py`**: consulta cortada em 10 mil resultados (`request_status`) chega à resposta do MCP e da CLI, e não só ao log.
- **Clonar sem destino acha a página pai** em `database_parent`, subindo pelos blocos quando o database está numa coluna. O teste
  antigo simulava um pai que a API não devolve.
- **As imagens de um artigo levam o fim do ID da página no nome** (`notion-<página>-01.png`).

**Muda na CLI.** `registro-diario pendencias`, `registro-diario estimar` e `importar-tarefas` devolvem o código próprio da recusa (por
exemplo `conteudo_invalido`, com `detalhes.problemas`), como `registro-diario garantir` já fazia; era sempre `validacao`. A mensagem e o
código de saída são os mesmos.

**Prova de escrita (30/12, API real).** Dentro de uma subpágina de teste: criar, renomear e clonar database, criar e editar linha,
renomear e remover coluna. A fonte herda o título ao criar e ao renomear. A subpágina foi para a lixeira, e a página que a continha ficou
com o mesmo corpo; só a data de última edição mudou.

**Limitações.** (a) O aviso de consulta cortada foi provado com a rede simulada: nenhum database real passa de 10 mil linhas. (b) Quem
decide pelo que já existe (`--pular-existentes`, importações, relatório do dia) segue adiante com a lista cortada, só com o aviso.

## [2026-12-30] Etapa 3: o servidor MCP hospedado, pronto e ainda não publicado

**Contexto.** Seção 4 da spec: o mesmo MCP por URL, para qualquer pessoa, com OAuth, chave pessoal e repasse. Entrou em seis PRs
empilhados (#49 a #54). O [plano](docs/superpowers/plans/2026-12-30-etapa-3-servidor-hospedado.md) traz os 17 riscos, com o teste de
cada um; o [guia](docs/HOSPEDADO.md), a publicação e a operação.

**Decisões.**

- **A conta nasce só do OAuth do Notion.** A spec previa identificar também pela chave colada, mas `GET /v1/users/me` de uma integração
  interna devolve o workspace como dono: duas pessoas com a mesma chave cairiam na mesma conta. A chave é uma conexão de quem já entrou, e
  quem só tem a chave usa o repasse.
- **A lista de convidados vale a cada acesso**, e não só ao criar a conta. Tirar o e-mail corta tudo.
- **`disponibilidade = local` em 23 operações**: as de disco, as que buscam link informado por quem chama (SSRF) e as que usam credencial da
  máquina. A lista das 49 hospedadas é presa em `tests/api/operations/test_disponibilidade.py`: operação nova não entra sozinha.
- **Cliente do DCR é sempre público**, com PKCE e refresh rotativo. Assim não há segredo de cliente guardado.
- **Sessão no cookie assinado, e não no banco**, para que uma cópia do banco não abra a conta de ninguém.
- **Limites em memória**, porque é uma réplica só.
- **`/revoke` próprio**: o do SDK `mcp` 2.3 exige `client_secret` até de cliente público.
- **Sem `railway.json`**: o Railway o aposentou, e ele para de ser lido em 01/01/2027. O `Dockerfile` da raiz basta.
- **SPA e REST ficam fora do servidor**: o REST local não tem login e usa a credencial da máquina.

**Como se testa.** `tests/hospedado` roda num processo próprio, porque o Django aceita um `settings` por processo; `tests/api/test_hospedado.py`
a chama na suíte normal. A CI a repete em Postgres e sobe a imagem sem root e sem disco para escrever. O cliente oficial do SDK faz o caminho
inteiro por HTTP.

**Limitações.** (a) Nada foi provado no claude.ai, no celular nem com o OAuth de verdade do Notion: precisa do servidor no ar. (b) A
especificação MCP pede que o servidor só aceite tokens emitidos por ele; o repasse da `ntn_` é a exceção prevista na spec, a pessoa manda a
própria chave, e ela vem desligada (veja a revisão, abaixo). (c) Os rascunhos de privacidade e termos esperam o mantenedor.

## [2026-12-30] Etapa 3: o que a revisão de segurança achou

**Contexto.** Uma revisão independente atacou o servidor com Notion simulado. Isolamento, PKCE, uso único, logs, cookies e host
passaram. Quatro achados se confirmaram, e a correção achou mais dois. A tabela está no
[plano](docs/superpowers/plans/2026-12-30-etapa-3-servidor-hospedado.md).

**Decisões.**

- **O `limit_concurrency` do uvicorn saiu.** Ele conta conexão parada e responde 503 até ao healthcheck. No lugar, `protocolo.py` dá prazo à
  conexão que não pede nada, e `portao.py` dá vagas por IP antes de ler o corpo. `/saude` fica fora de tudo.
- **O teto por IP conta requisições, não conexões TCP**: atrás da borda do Railway, o endereço da conexão é o da borda.
- **O `/mcp` só aceita `POST`.** O servidor não manda avisos, e cada `GET` era uma conexão aberta sem fim.
- **O repasse da `ntn_` vem desligado.** Aberto, o servidor é um retransmissor anônimo e um conferidor de tokens.
- **O parser de Markdown é linear** (`domain/varredura.py`, PR #55, direto da `main`). Regra para o próximo que mexer nele: "onde está o
  próximo X" se pergunta a `Posicoes`, nunca a um `find` ou a uma regex dentro do laço. As regex antigas são o gabarito dos testes.
- **Texto longo conta como várias chamadas**, e uma chamada lê no máximo 16 MB do Notion.

**Limitação.** O servidor aguenta um IP abusando dele, não muitos. O que só a borda resolve está no [guia](docs/HOSPEDADO.md).
