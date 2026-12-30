# 🌐 Servidor MCP hospedado

> O mesmo MCP do modo local, atendendo por URL: cada pessoa liga o próprio Notion e o usa no Claude
> (web, desktop e celular), no Claude Code ou em qualquer cliente MCP. Este guia é de quem publica e
> opera o servidor. O desenho está na [spec](superpowers/specs/2026-10-07-monolito-felixo-notion-mcp-design.md),
> seção 4; os riscos e as decisões, no [plano da etapa 3](superpowers/plans/2026-12-30-etapa-3-servidor-hospedado.md).
>
> **Estado em 2026-12-30:** pronto para publicar, ainda não publicado.

---

## 📋 Índice

- [Como se usa](#como-se-usa)
- [O que o servidor é](#o-que-o-servidor-é)
- [Variáveis](#variáveis)
- [Publicar](#publicar)
- [Provar com o servidor no ar](#provar-com-o-servidor-no-ar)
- [Operar](#operar)
- [Desenvolver e testar](#desenvolver-e-testar)

---

## Como se usa

| Caminho | Para quem | Como |
| --- | --- | --- |
| **OAuth** | claude.ai, desktop, celular, Claude Code | adicionar `https://<domínio>/mcp` como conector e entrar com o Notion |
| **Chave pessoal** (`fxn_…`) | Claude Code, Cursor, scripts, claude.ai com chave | criar em `/chaves` e mandar em `Authorization: Bearer fxn_…` |
| **Repasse** (`ntn_…`), desligado por padrão | quem tem uma chave de integração e não quer conta | mandar a chave do Notion no mesmo cabeçalho; nada é gravado |

As ferramentas são as do [MCP local](MCP.md), menos as que mexem em arquivo, buscam um link informado
por quem chama ou usam credencial da máquina: 49 das 72. As de tarefas (`listar`, `editar`, `mover`,
`concluir`, `opcoes`) usam o database escolhido em `/conexoes`. No repasse não há esse database: use
`linhas`, `schema`, `criar` e `editar_linha` com o ID.

## O que o servidor é

Um processo, uma réplica e um Postgres. O processo atende:

| Rota | O que faz |
| --- | --- |
| `/mcp` | MCP por Streamable HTTP, sem sessão |
| `/register`, `/authorize`, `/token`, `/revoke` e `/.well-known/…` | servidor de autorização |
| `/`, `/consentimento`, `/conexoes`, `/chaves` | telas |
| `/notion/retorno` | volta do OAuth do Notion |
| `/privacidade`, `/termos` | textos, **em rascunho** até o mantenedor aprovar |
| `/saude` | healthcheck |

O código está em `src/felixo_notion_mcp/api/hospedado/` (borda) e em `repositories/hospedado/` (banco).

## Variáveis

O modelo comentado é [`.env.hospedado.example`](../.env.hospedado.example).

| Variável | Obrigatória | Valor |
| --- | --- | --- |
| `HOSPEDADO_URL` | sim | endereço público, com `https://` e sem barra no fim |
| `DATABASE_URL` | sim | no Railway, `${{Postgres.DATABASE_URL}}` |
| `DJANGO_SECRET_KEY` | sim | aleatória, 50 caracteres ou mais |
| `HOSPEDADO_CHAVE_CIFRAGEM` | sim | chave Fernet, com cópia fora do Railway |
| `NOTION_OAUTH_CLIENT_ID` e `NOTION_OAUTH_CLIENT_SECRET` | para haver contas | da integração pública |
| `HOSPEDADO_CONVIDADOS` | para haver contas | e-mails do Notion, com vírgula |
| `HOSPEDADO_SO_CONVIDADOS` | não | ligada; `0` abre a qualquer pessoa |
| `HOSPEDADO_REPASSE` | não | desligada; `1` aceita a `ntn_` no cabeçalho (veja [Repasse](#repasse)) |
| `HOSPEDADO_REDIRECTS` | não | outros destinos do OAuth, além do Claude e de `localhost` |

O servidor não sobe com valor ausente ou fraco, e a mensagem traz só o nome da variável.

## Publicar

### 1. Integração pública no Notion

Em <https://app.notion.com/developers/connections>, aba **Developer connections**, **New connection**:

| Campo | Valor |
| --- | --- |
| Connection name | `Felixo Notion MCP` |
| Authentication method | OAuth |
| Redirect URIs | `https://mcp.felixo.com.br/notion/retorno` |
| Installable in | Any workspace (não muda depois) |

Na aba **Configuration**, marque ler, atualizar e inserir conteúdo e **User information with email
addresses**. Sem o e-mail, o servidor não tem como conferir o convite e recusa a pessoa. Copie dali o
**OAuth client ID** e o **OAuth client secret**, direto para o Railway. A revisão do Notion só é
exigida para aparecer no Marketplace.

O ambiente de teste (staging) pede outra integração, com o redirect dele.

### 2. Projeto no Railway

O `Dockerfile` da raiz é detectado sozinho. O repositório **não tem `railway.json`** de propósito: o
Railway o aposentou, serviço novo não o lê, e ele para de valer em
[01/01/2027](https://docs.railway.com/config-as-code).

1. Novo projeto, **só para isto**, com um **PostgreSQL** e um serviço a partir deste repositório
   (branch `main`). Não ponha outro serviço no mesmo projeto: a rede privada do Railway liga todos
   entre si sem passar pela borda, e um deles poderia forjar o `X-Real-IP`, que é por onde se limita
   cada pessoa.
2. No serviço, **Variables**: as da tabela acima.
3. **Settings**: Healthcheck Path `/saude`, uma réplica, Serverless desligado. Os contadores de limite
   ficam na memória do processo, e com mais de uma réplica cada uma contaria os seus.
4. Em **Usage**, um aviso por e-mail e um teto de gasto. O menor teto aceito é de US$ 10, e atingi-lo
   tira o serviço do ar.
5. No Postgres, aba **Backups**: ligue a cópia diária. No plano Hobby ela vem desligada.

As migrações rodam na subida. O push na `main` publica; as Actions só testam.

### 3. Domínio

No serviço, **Settings**, **Public Networking**, **Custom Domain**: `mcp.felixo.com.br`. O Railway
mostra dois registros, e **os dois são obrigatórios**: sem o TXT, o domínio responde 404. O DNS de
`felixo.com.br` é o do próprio Registro.br (conferido em 30/12/2026):

1. <https://registro.br>, domínio `felixo.com.br`, **DNS**, **Editar zona**.
2. **CNAME**, nome `mcp`, com o destino que o Railway mostrar (termina em `.up.railway.app`).
3. **TXT**, com o nome e o valor que o Railway mostrar.
4. Espere o sinal verde no Railway. O certificado sai em até uma hora depois do DNS.

### 4. Textos

Revise `privacidade.html` e `termos.html` em `src/felixo_notion_mcp/api/hospedado/templates/`: preencha
os `[colchetes]`, tire o aviso de rascunho e ajuste o teste que o cobra
(`test_textos_juridicos_saem_marcados_como_rascunho`). Faça isso **antes de convidar a primeira
pessoa** além de você.

### Quanto custa

Preços do [Railway](https://docs.railway.com/pricing/plans) em 30/12/2026: US$ 10 por GB de memória por
mês, US$ 20 por vCPU, US$ 0,05 por GB de saída e US$ 0,15 por GB de disco. O plano Hobby custa US$ 5 por
mês e já inclui US$ 5 de uso.

| Item | Uso estimado | Por mês |
| --- | --- | --- |
| Servidor | 0,10 a 0,15 GB (86 MB parado, medido na CI) e 0,02 vCPU | US$ 1,40 a 1,90 |
| Postgres | 0,10 a 0,20 GB (28 MB parado, medido na CI), 0,01 vCPU e 1 GB de disco | US$ 1,35 a 2,35 |
| Saída | até 2 GB | US$ 0,10 |
| **Um ambiente** | | **US$ 2,85 a 4,35** |

Um ambiente cabe nos **US$ 5** do Hobby. Com staging ligado o mês inteiro, de **US$ 6 a 9**. É estimativa
para poucos convidados, sem imposto nem câmbio, e nada foi medido no Railway ainda.

## Provar com o servidor no ar

Isto não dá para provar antes de publicar:

1. `curl -i https://mcp.felixo.com.br/saude` responde 200 com certificado válido.
2. `curl -i -X POST https://mcp.felixo.com.br/mcp` responde 401 com `resource_metadata` no
   `WWW-Authenticate`.
3. **claude.ai por OAuth:** em <https://claude.ai/customize/connectors>, **Add**, **Add custom
   connector**, com `https://mcp.felixo.com.br/mcp`. Entre com o Notion, escolha o workspace, autorize e
   peça algo ao Notion num chat.
4. **claude.ai por chave:** outro conector, com **API key**, a chave de `/chaves` e **Send as**
   `Authorization: Bearer`.
5. **Celular:** os conectores da conta aparecem no aplicativo. Ligue-os num chat e repita o pedido.
6. **Claude Code:** `claude mcp add --transport http notion https://mcp.felixo.com.br/mcp`, e depois
   `/mcp` para entrar. Com chave, acrescente `--header "Authorization: Bearer fxn_…"`.
7. **Duas pessoas:** uma conta convidada não vê nada da outra, e um e-mail fora da lista é recusado.
8. **Uma hora depois**, o conector do passo 3 ainda responde: o Claude renovou o token.

## Operar

- **Convidar e tirar:** mude `HOSPEDADO_CONVIDADOS`. Tirar corta o acesso na hora, por qualquer
  caminho, mas não apaga os dados da pessoa.
- **Abrir a qualquer pessoa:** `HOSPEDADO_SO_CONVIDADOS=0`, com os textos jurídicos já aprovados e o
  teto de gasto ligado. Antes, leia [O que só a borda resolve](#o-que-só-a-borda-resolve).
- **Log:** uma linha por chamada, com ferramenta, conta, desfecho e duração. Não há argumento,
  conteúdo nem token. Exceção sai com o tipo e as linhas do código, sem a mensagem.
- **Chave de cifragem vazou, ou alguém leu o banco e a chave:** apague as conexões, troque
  `HOSPEDADO_CHAVE_CIFRAGEM` e `DJANGO_SECRET_KEY`, troque o segredo da integração no Notion e avise as
  pessoas. Cifrar de novo não basta: o que vazou é o acesso ao Notion delas.
- **Chave de cifragem perdida ou errada na variável:** as ferramentas pedem para reconectar, e o log mostra
  `credencial_ilegivel`. Devolver a chave certa resolve sem ninguém reconectar.
- **Trocar a chave de cifragem sem incidente:** ponha a nova na frente, com vírgula. O que já estava
  cifrado continua abrindo com a antiga e passa para a nova quando a conexão se renova.
- **Só o banco vazou:** os tokens do Notion estão cifrados e os nossos são hash. E-mail, nome e nome do
  workspace estão legíveis.

### Limites

| O quê | Quanto | Onde |
| --- | --- | --- |
| Chamadas de ferramenta, por pessoa | 120 por minuto (8 mil caracteres de texto contam como uma a mais), 4 ao mesmo tempo | `ferramentas.py` |
| Chamadas ao mesmo tempo, ao todo | 24, das quais até 12 do repasse | `ferramentas.py` |
| Uma chamada | 270 s e 16 MB lidos do Notion | `credenciais.py` |
| Requisições por IP e por minuto | `/mcp` 1.200, repasse 60, OAuth 240, telas 120, registro de cliente 30 | `portao.py` |
| Requisições por IP ao mesmo tempo | `/mcp` 60, repasse 6, OAuth e telas 20, registro 10 | `portao.py` |
| Corpo | 256 KB no `/mcp`, 64 KB no resto, e 10 s para chegar inteiro | `portao.py` |
| Conexão que não pede nada | 10 s; com mais de 500 esperando, a mais antiga cai | `protocolo.py` |

`/saude` fica fora de todos: um ataque às outras rotas não faz o Railway reiniciar o serviço.

### Repasse

Desligado por padrão. Ligado, o servidor aceita a chave `ntn_` de quem não tem conta, e com isso:

- vira um **retransmissor anônimo**: o Notion vê os pedidos saindo daqui, e não de quem os fez;
- serve para **conferir se uma chave achada funciona**, sem expor quem confere.

Por isso o limite é por IP (60 por minuto, 6 ao mesmo tempo) e no total (300 por minuto, 24 ao mesmo
tempo), e não só por chave, que se troca à vontade. O Claude sai de poucos IPs para muita gente: com o
repasse ligado, quem o usa pelo claude.ai divide esses limites.

### O que só a borda resolve

O servidor aguenta um endereço abusando dele. Contra muitos ao mesmo tempo, não:

- **Ataque distribuído.** Os tetos por IP param um IP. Com 5 endereços já se ocupam as 100 vagas das
  telas, e quem chega depois recebe 429 até elas vencerem. O `/saude` continua respondendo.
- **Volume de rede e de conexões** acima do que um processo aceita. Isso se filtra antes de chegar aqui.
- **CPU.** É um processo e um núcleo. Os limites por pessoa impedem que uma só o ocupe, mas muitas
  contas juntas o deixam lento para todos.

O que há na borda do Railway, conferido em 30/12/2026:

- [Ataque de rede](https://docs.railway.com/networking/public-networking/specs-and-limits) (camada 4 e
  abaixo) ele diz absorver. Para o de aplicação, a documentação avisa que os limites dele "podem não bastar".
- O [Under Attack Mode](https://docs.railway.com/networking/waf) **não serve com o conector ligado**: ele
  recusa tudo que não é navegador, sem exceção por caminho nem por IP. O Claude pararia de falar com o
  servidor. É só para um ataque em que perder o conector por umas horas seja aceitável.

O que resolve de verdade é um serviço com proteção contra DDoS e limite de requisições na frente do
domínio. Se fizer isso, libere no filtro os
[IPs de saída da Anthropic](https://platform.claude.com/docs/en/api/ip-addresses), senão o conector
para, e reveja `ip_de` em `portao.py`: o `X-Real-IP` passaria a ser o do novo intermediário.

## Desenvolver e testar

```bash
uv sync --locked --all-extras
uv run python -m pytest tests/hospedado          # SQLite temporário, sem rede
```

A suíte normal já a chama, num processo à parte: o Django aceita um `settings` por processo. Na CI ela
roda também em Postgres, e a imagem sobe de verdade.

Para subir na própria máquina, com `HOSPEDADO_URL=http://localhost:8000`,
`DATABASE_URL=sqlite:///hospedado.sqlite3` e as duas chaves definidas:

```bash
uv run python -m felixo_notion_mcp.api.hospedado
```

**Fora desta entrega:** a SPA e o REST no servidor (o REST local não tem login), Client ID Metadata
Document, envio de arquivo, contas de equipe e o item do servidor hospedado no menu do `start_app.py`.
