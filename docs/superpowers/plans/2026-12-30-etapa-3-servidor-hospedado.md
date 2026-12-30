# Etapa 3 — Servidor MCP hospedado: plano de implementação

**Objetivo:** o mesmo MCP da etapa 2, num servidor por URL, em que cada pessoa usa o próprio Notion
sem alcançar o de ninguém. Pronto para publicar; publicar é decisão do mantenedor.

**Spec:** [`2026-10-07-monolito-felixo-notion-mcp-design.md`](../specs/2026-10-07-monolito-felixo-notion-mcp-design.md),
seção 4. **Base:** [etapa 2](2026-12-29-etapa-2-nucleo.md).

## O que pode dar errado

Este servidor guarda acesso ao Notion de outras pessoas. A lista veio antes do código, e cada linha
tem um teste em `tests/hospedado/`.

| # | Risco | Defesa |
| --- | --- | --- |
| 1 | A pessoa A alcança a conexão, a chave ou a autorização de B | o `Contexto` sai só da credencial da requisição; toda consulta filtra pela conta |
| 2 | Token em log, em erro ou na resposta | nada de query string, argumento ou texto de exceção no log; filtro que apaga formatos de token |
| 3 | Token legível para quem lê o banco | tokens do Notion cifrados, com a chave fora do banco; os nossos só como hash |
| 4 | Credencial na URL | requisição com credencial na query é recusada |
| 5 | Redirect aberto, no OAuth e no login | lista de redirects permitidos, conferida no registro e na autorização; `proximo` só para o próprio site |
| 6 | Código ou refresh token reutilizado | uso único atômico; repetir derruba a autorização inteira |
| 7 | Código interceptado | PKCE S256 obrigatório, código preso ao cliente e ao redirect, 2 minutos de vida |
| 8 | Consentimento sem a pessoa saber | tela sempre mostrada, com o host do destino, CSRF e proibição de iframe |
| 9 | Login trocado (o retorno do Notion de outra pessoa) | `state` aleatório, preso à sessão, de uso único |
| 10 | Registro de cliente em massa | limite por IP e global, corpo de 64 KB, cliente sem uso apagado em 1 dia |
| 11 | SSRF por link ou anexo | nenhuma ferramenta hospedada busca URL nem lê caminho; a rede sai só para `api.notion.com` |
| 12 | Disco ou credencial da máquina ao alcance de quem conecta | `disponibilidade = local`; as variáveis do Notion, do GitHub e da OpenRouter são tiradas do processo |
| 13 | Consumo sem limite | limite por IP e por conta, chamadas simultâneas limitadas, prazo por chamada |
| 14 | Estranho cria conta | lista de convidados, ligada por padrão, com o e-mail que o Notion confirma |
| 15 | Token emitido para outro servidor | o token vale só para o `resource` deste `/mcp` |
| 16 | Host forjado | só o host configurado é atendido, fora `/saude` |
| 17 | Refresh do Notion em corrida perde a conexão | troca sob trava da linha; quem chega depois usa o token novo |

## Conferido na documentação oficial em 30/12/2026

- **[Claude, autenticação de conectores](https://claude.com/docs/connectors/building/authentication):**
  `401` com `WWW-Authenticate: Bearer resource_metadata=…`; `resource` igual à URL do `/mcp`; PKCE
  S256 anunciado; `/token` em `form-urlencoded` e `/register` em JSON; `invalid_grant` no refresh
  vencido; refresh rotativo; 10 s para descoberta, registro e token. O callback é
  `https://claude.ai/api/mcp/auth_callback`, e o Claude Code usa loopback em qualquer porta, com
  `localhost` e `127.0.0.1`. DCR segue aceito por padrão. **Mudou desde a spec:** o cabeçalho fixo
  (`static_headers`) saiu do beta e vale em todos os planos.
- **[MCP 2026-07-28](https://modelcontextprotocol.io/specification/latest/basic/authorization):**
  a resposta da autorização deve levar `iss` (RFC 9207). DCR ficou marcado como legado; o CIMD
  continua fora desta entrega (spec 1.5).
- **[Notion, autorização](https://developers.notion.com/docs/authorization) e
  [token](https://developers.notion.com/reference/create-a-token):** `owner=user`, Basic com
  `client_id:client_secret`, corpo JSON, `Notion-Version` `2026-03-11` ou mais nova nas rotas de
  OAuth. O refresh devolve um par novo. O e-mail só vem com a capacidade "User information with email
  addresses".
- **[`GET /v1/users/me`](https://developers.notion.com/reference/get-self):** na chave de integração
  interna, o `owner` é o **workspace**, não uma pessoa.
- **[Railway](https://docs.railway.com/config-as-code):** `railway.json` está aposentado, serviço
  novo não o lê e ele para de vez em 01/01/2027. `X-Real-IP` traz o IP de quem chamou.

## Decisões de desenho

1. **Quem entra na conta entra pelo OAuth do Notion.** A spec previa identificar também pela chave
   colada, mas a chave interna não diz de quem é, e tratá-la como identidade deixaria duas pessoas com
   a mesma chave na mesma conta. A chave é uma **conexão** de quem já entrou. Quem só tem a chave usa o
   repasse, sem conta.
2. **A conta é sempre a da pessoa que autorizou.** Autorizar com outro login do Notion entra na conta
   desse login; nada une contas.
3. **Cliente do DCR é sempre público.** O servidor responde `token_endpoint_auth_method: none` (a RFC
   7591 permite trocar o pedido) e não guarda segredo de cliente nenhum.
4. **Convidado se confere a cada acesso**, e não só na criação: tirar o e-mail da lista corta o acesso.
5. **Rede e disco fora por construção.** `coletar_artigos` e `artigo_markdown` buscam o link que a
   pessoa der, e `traduzir`, `atualizar_github` e `registro_diario_estimar` usam credencial da máquina:
   ficam só no modo local, com as que mexem em arquivo.
6. **Banco:** Postgres no ar e SQLite em desenvolvimento e teste, com o Django que o projeto já usa. A
   CI roda a suíte nos dois.
7. **Limites em memória**, porque é um processo só. Mais de uma réplica pede um contador
   compartilhado.
8. **REST e SPA ficam fora do hospedado nesta entrega.** O REST local não tem login e usa a credencial
   da máquina; nada do critério de aceite depende dele.

## Partes

Um PR por linha, empilhados nesta ordem. Cada um pode ir para a `main` sozinho.

| # | PR | Aceite |
| --- | --- | --- |
| 1 | este plano | links conferidos |
| 2 | `disponibilidade` no registro, renovação de token no cliente e servidor MCP montado a partir de qualquer credencial | contratos do MCP e da CLI idênticos; lista das ferramentas hospedadas presa em teste |
| 3 | banco: contas, conexões, chaves, cifra, OAuth do Notion | isolamento e cifra, em SQLite e Postgres |
| 4 | servidor de autorização, `/mcp`, repasse, limites e log | conformidade OAuth com o cliente do próprio SDK |
| 5 | telas: entrar, consentir, conexões, chaves, apagar a conta; rascunhos de privacidade e termos | CSRF, IDOR e redirect por teste |
| 6 | contêiner, variáveis e guia de publicação | a CI sobe o contêiner com Postgres e confere `/saude`, a descoberta e o `401` |

## Depende do mantenedor

Integração pública no Notion, DNS, variáveis no Railway, aprovação de privacidade e termos, e a prova
no claude.ai e no celular, que só existe com o servidor no ar.
