# 🏗️ INFRA — Servidor, configuração e deploy

> **Onde está o código:** o servidor vive em `src/felixo_notion_mcp/`: o projeto Django e as
> rotas REST em `api/http/`, o estado operacional em `repositories/operations/` e a
> configuração em `core/config.py`. `front/` fica na raiz do repositório. Para uso sem
> checkout, instale [`notion-automacoes[app]`](DISTRIBUICAO.md).

> **O que é**: como o servidor deste projeto roda **local** e como é **hospedado**.
> Cobre a estrutura de pastas do servidor, a configuração por ambiente, o estado
> operacional em SQLite e notas de deploy. A visão geral está no [PLANO.md](PLANO.md).

---

## 🧱 Stack

- **Django** (5+; testado no 6.x) como backend, conforme a decisão fixada no
  [PLANO.md](PLANO.md) (*Decisões fixadas → Stack do servidor*).
- **SQLite** apenas para **estado operacional** (jobs, locks). O **conteúdo**
  (tarefas, páginas) continua no **Notion**, a fonte da verdade.
- O servidor não pede nada além do Django (extra `app`): a leitura de `.env` e da config é
  própria (sem `python-dotenv`).

---

## 📁 Estrutura do servidor

As partes de `src/felixo_notion_mcp/` que o servidor usa (o mapa completo está em
[ARQUITETURA.md](ARQUITETURA.md)):

```text
src/felixo_notion_mcp/
├── api/http/                 # borda HTTP
│   ├── manage.py             # utilitário do Django; rode como módulo, não pelo caminho
│   ├── config/               # projeto Django: settings, urls, wsgi, asgi
│   ├── rest/                 # rotas REST sob /api/ (contrato em CONTRATOS.md)
│   │   ├── urls.py
│   │   └── views.py          # views finas: parse, validação, delegação
│   ├── templates/            # front legado (tarefas.html), servido em / no checkout
│   └── static/               # estáticos; frontend/ é o build da SPA (fora do git)
├── services/                 # casos de uso (regra de negócio)
├── integrations/notion.py    # fábrica fina do NotionClient e da TaskList
├── repositories/operations/  # estado operacional em SQLite (jobs/locks) + migrações
└── core/config.py            # carrega .env + resolve Config (SECRET_KEY, DEBUG, token…)
```

**Fronteira de camadas**: `api/` não tem regra de negócio; `services/` não conhece HTTP; o
mundo externo fica isolado em `integrations/`; `core/` não depende de nenhuma outra camada.

---

## ⚙️ Configuração por ambiente

Nenhum segredo no repositório. Tudo vem de variáveis de ambiente (ou de um `.env`
local, ignorado pelo git). Lidas por `core/config.py`:

| Variável | Para quê | Padrão |
|---|---|---|
| `NOTION_TOKEN` | Token da integração do Notion | — (obrigatório para falar com o Notion) |
| `NOTION_DATABASE_ID` | Database de tarefas padrão | — (opcional; pode vir por chamada) |
| `DJANGO_SECRET_KEY` | Chave secreta do Django | chave de **dev** se `DEBUG`; **exigida** se `DEBUG=0` |
| `DJANGO_DEBUG` | Liga o modo debug (`1`/`true`) | `0` (produção por padrão) |
| `DJANGO_ALLOWED_HOSTS` | Hosts permitidos (separados por vírgula) | `localhost,127.0.0.1,[::1]`, com ou sem debug (`*` em debug deixava um site qualquer falar com a API por DNS rebinding) |
| `OPERATIONAL_DB_PATH` | Caminho do SQLite operacional | `operacional.sqlite3` na raiz do checkout; no pacote instalado, no `site-packages` |

> **Guarda de produção**: com `DJANGO_DEBUG=0` e sem `DJANGO_SECRET_KEY`, o servidor
> **recusa subir** (em vez de usar uma chave insegura). Defina a chave no deploy.

---

## ▶️ Rodar local

Pelo menu (porta de entrada única):

```bash
python start_app.py     # → "🚀 Iniciar tudo"
```

A opção principal usa `127.0.0.1:8000` para a API Django e `127.0.0.1:5173`
para a SPA React/Vite. Ela pergunta antes de instalar o extra `app` (o Django)
quando falta, e só instala num checkout; valida o Node do front (Vite exige
Node 20.19+ ou 22.12+), pergunta antes de rodar o `npm install` quando falta
`front/node_modules`, aplica as migrações e abre o navegador no front React
automaticamente. Sem terminal (CI, pipe), o `npm install` não é perguntado nem
executado: a ação termina ali e indica o Instalar/Setup (que instala sem
perguntar, porque escolhê-lo já é o pedido) ou o `npm install` em `front/`.
O menu principal permanece disponível; `Ctrl+C` encerra somente o app no
terminal dedicado. A opção “Subir API Django” permanece para quem quiser
subir só a API ou escolher outro `host:porta`.

Manualmente:

```bash
uv sync --locked --all-extras
DJANGO_DEBUG=1 uv run python -m felixo_notion_mcp.api.http.manage migrate
DJANGO_DEBUG=1 uv run python -m felixo_notion_mcp.api.http.manage runserver 127.0.0.1:8000

cd front
npm ci
npm run dev -- --host 127.0.0.1 --port 5173
```

Smoke test: `GET http://127.0.0.1:8000/api/health` → `{"status": "ok", ...}`.

---

## 🚀 Deploy / hospedagem

Decisão de alcance: **uso pessoal, porém hospedado** (ver [ESCALA.md](ESCALA.md) e
[SAAS.md](SAAS.md)). Sem fixar provedor à força; o servidor é um Django WSGI/ASGI comum.

Checklist mínimo de produção:

- [ ] `DJANGO_SECRET_KEY` definido (longo e aleatório), fora do repo.
- [ ] `DJANGO_DEBUG=0` e `DJANGO_ALLOWED_HOSTS` com o domínio real.
- [ ] `NOTION_TOKEN` (e `NOTION_DATABASE_ID`, se usado) no ambiente do servidor.
- [ ] Acesso restrito no proxy (login, VPN ou lista de IPs): **a API não tem login**, então
      quem alcança o endereço lê e escreve no Notion com o token do servidor.
- [ ] Servir o WSGI `felixo_notion_mcp.api.http.config.wsgi:application` (com `gunicorn`, por
      exemplo) ou o ASGI `felixo_notion_mcp.api.http.config.asgi:application` (com `uvicorn`),
      atrás de um proxy reverso (TLS). O `uvicorn` já vem com o pacote, como dependência do SDK
      `mcp`; o `gunicorn` se instala à parte.
- [ ] `python -m felixo_notion_mcp.api.http.manage migrate` no deploy.
- [ ] Front: `npm run build` em `front/` escreve a SPA em
      `src/felixo_notion_mcp/api/http/static/frontend/`, e o wheel a leva embutida. O Django
      entrega o `index.html` dela em `/` só quando roda do pacote instalado; num checkout, que
      tem a pasta `front/`, `/` mostra o front legado.
- [ ] Estáticos: o Django só serve `/static/` no `runserver` em modo debug. Rode
      `python -m felixo_notion_mcp.api.http.manage collectstatic` e aponte `/static/` do proxy
      para `api/http/staticfiles/`, dentro do pacote.
- [ ] `OPERATIONAL_DB_PATH` apontando para um volume persistente (o SQLite não some
      a cada deploy).

> Quando a concorrência crescer, a evolução natural (fila de jobs, workers, Postgres)
> está descrita em [ESCALA.md](ESCALA.md). O SQLite operacional aqui é o ponto de
> partida deliberado para uso pessoal/baixa concorrência.
