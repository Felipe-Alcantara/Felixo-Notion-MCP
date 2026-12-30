"""O servidor de autorização: quem entrega tokens deste ``/mcp`` aos clientes MCP.

As rotas são as do SDK (``mcp.server.auth``), que confere PKCE, cliente e redirect. Aqui ficam o que
ele pede ao provedor, o consentimento e de quem é cada credencial que chega ao ``/mcp``.

Exigências conferidas em 30/12/2026:
https://claude.com/docs/connectors/building/authentication e
https://modelcontextprotocol.io/specification/latest/basic/authorization
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Any, TypeVar
from urllib.parse import urlsplit

import anyio
import anyio.to_thread
from django.core import signing
from django.db import connections
from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    AuthorizeError,
    RefreshToken,
    RegistrationError,
    TokenError,
    construct_redirect_uri,
)
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from pydantic import AnyUrl
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from felixo_notion_mcp.api.hospedado.config import Config
from felixo_notion_mcp.api.hospedado.credenciais import CHAVE_DO_NOTION
from felixo_notion_mcp.api.hospedado.registro_de_log import log
from felixo_notion_mcp.repositories.hospedado import autorizacoes, cifra, contas
from felixo_notion_mcp.repositories.hospedado.models import Conexao, Conta

_T = TypeVar("_T")

PEDIDO_VALE_S = 600
_LOOPBACK = ("localhost", "127.0.0.1", "::1")
_DESAFIO = re.compile(r"[A-Za-z0-9_-]{43}")

#: Threads só do banco: ferramenta demorada ocupando as outras não atrasa a emissão de token, que o
#: Claude espera por 10 s.
_vagas_do_banco = anyio.CapacityLimiter(10)


async def no_banco(funcao: Callable[..., _T], *args: Any, **kwargs: Any) -> _T:
    """Roda uma função do banco numa thread e devolve a conexão ao fim."""

    def rodar() -> _T:
        try:
            return funcao(*args, **kwargs)
        finally:
            connections.close_all()

    return await anyio.to_thread.run_sync(rodar, limiter=_vagas_do_banco)


# -- Redirects ---------------------------------------------------------------------------


def _loopback(uri: str) -> tuple[str, str, str] | None:
    """Host, caminho e query de um redirect para a própria máquina, sem a porta (RFC 8252, 7.3)."""

    partes = urlsplit(uri)
    # ``hostname``, e não o começo do texto: http://localhost:80@outro.com vai para outro.com.
    if partes.scheme != "http" or partes.hostname not in _LOOPBACK or partes.fragment:
        return None
    return partes.hostname, partes.path, partes.query


def redirect_permitido(config: Config, uri: str) -> bool:
    """Só os destinos da lista e o loopback: ninguém recebe um código no próprio endereço."""

    return uri in config.redirects or _loopback(uri) is not None


class _Cliente(OAuthClientInformationFull):
    """O cliente registrado, com o redirect de loopback aceito em qualquer porta."""

    def validate_redirect_uri(self, redirect_uri: AnyUrl | None) -> AnyUrl:
        if redirect_uri is not None:
            pedido = _loopback(str(redirect_uri))
            if pedido and pedido in [_loopback(str(uri)) for uri in self.redirect_uris or []]:
                return redirect_uri
        return super().validate_redirect_uri(redirect_uri)

    def validate_scope(self, requested_scope: str | None) -> list[str]:
        # Não há escopos: o alcance é o das páginas que a pessoa liberou no Notion.
        return []


# -- Consentimento -----------------------------------------------------------------------


@dataclass(frozen=True)
class Pedido:
    """O pedido de autorização, que viaja assinado na URL enquanto a pessoa entra e decide."""

    client_id: str
    redirect_uri: str
    redirect_informado: bool
    desafio: str
    state: str | None

    @property
    def destino(self) -> str:
        """O host para onde o código vai: é o que a pessoa precisa conferir."""

        return urlsplit(self.redirect_uri).netloc

    @property
    def local(self) -> bool:
        return _loopback(self.redirect_uri) is not None

    def assinar(self) -> str:
        return signing.dumps(asdict(self), salt="pedido", compress=True)

    @staticmethod
    def ler(assinado: str) -> Pedido | None:
        """O pedido, ou ``None`` se foi alterado ou venceu."""

        try:
            return Pedido(**signing.loads(assinado, salt="pedido", max_age=PEDIDO_VALE_S))
        except signing.BadSignature:
            return None

    def responder(self, config: Config, **parametros: str) -> str:
        """A volta ao cliente, com quem emitiu (``iss``, RFC 9207)."""

        return construct_redirect_uri(
            self.redirect_uri, **parametros, state=self.state, iss=config.url
        )


def aprovar(config: Config, pedido: Pedido, conta: Conta, conexao_id: str) -> str | None:
    """Grava o consentimento e devolve para onde mandar a pessoa.

    ``None`` se a conexão não é desta conta, ou se o cliente ou o destino deixaram de valer.
    """

    if autorizacoes.cliente(pedido.client_id) is None:
        return None
    if not redirect_permitido(config, pedido.redirect_uri):
        return None
    codigo = autorizacoes.autorizar(
        conta,
        conexao_id,
        client_id=pedido.client_id,
        desafio=pedido.desafio,
        redirect_uri=pedido.redirect_uri,
        redirect_informado=pedido.redirect_informado,
    )
    if codigo is None:
        return None
    log.info("cliente_autorizado conta=%s", conta.pk)
    return pedido.responder(config, code=codigo)


async def revogar(requisicao: Request) -> Response:
    """``/revoke`` (RFC 7009): apaga a autorização do token. Token desconhecido também é 200."""

    dados = await requisicao.form()
    token, client_id = dados.get("token"), dados.get("client_id")
    if not isinstance(token, str) or not isinstance(client_id, str):
        return JSONResponse({"error": "invalid_request"}, status_code=400)
    await no_banco(autorizacoes.revogar, client_id, token)
    return Response(status_code=200)


# -- Provedor do SDK ---------------------------------------------------------------------


def _token(par: autorizacoes.Par | None) -> OAuthToken:
    if par is None:
        raise TokenError("invalid_grant", "O código ou refresh token não vale mais.")
    return OAuthToken(
        access_token=par.acesso,
        refresh_token=par.renovacao,
        expires_in=int(autorizacoes.ACESSO_VALE.total_seconds()),
    )


class Provedor:
    """``OAuthAuthorizationServerProvider`` e ``TokenVerifier`` do SDK sobre o nosso banco.

    Sem ``revoke_token``: o ``/revoke`` do SDK exige ``client_secret`` até de cliente público, e o
    daqui é :func:`revogar`.
    """

    def __init__(self, config: Config) -> None:
        self.config = config

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        achado = await no_banco(autorizacoes.cliente, client_id)
        if achado is None:
            return None
        return _Cliente(
            client_id=achado.pk,
            client_name=achado.nome or None,
            redirect_uris=achado.redirects,
            token_endpoint_auth_method="none",
        )

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        redirects = [str(uri) for uri in client_info.redirect_uris or []]
        if not 1 <= len(redirects) <= 5 or not all(
            redirect_permitido(self.config, uri) and len(uri) <= 500 for uri in redirects
        ):
            raise RegistrationError(
                "invalid_redirect_uri",
                "Este servidor só aceita o retorno do Claude e o da própria máquina (localhost).",
            )
        # Todo cliente é público (RFC 7591, 3.2.1): com PKCE e refresh rotativo, um segredo que o
        # servidor teria de guardar legível não protege nada a mais. O SDK devolve este objeto.
        client_info.token_endpoint_auth_method = "none"
        client_info.client_secret = None
        client_info.client_secret_expires_at = None
        await no_banco(autorizacoes.limpar_vencidos)
        await no_banco(
            autorizacoes.registrar_cliente,
            client_info.client_id,
            nome="".join(c for c in client_info.client_name or "" if c.isprintable())[:100],
            redirects=redirects,
        )

    async def authorize(
        self, client: OAuthClientInformationFull, params: AuthorizationParams
    ) -> str:
        if not redirect_permitido(self.config, str(params.redirect_uri)):
            raise AuthorizeError("invalid_request", "Este destino não é mais aceito.")
        if params.resource and params.resource.rstrip("/").lower() != self.config.url_mcp:
            raise AuthorizeError("invalid_target", "Este servidor só autoriza o próprio /mcp.")
        if not _DESAFIO.fullmatch(params.code_challenge):
            raise AuthorizeError("invalid_request", "code_challenge inválido.")
        if len(params.state or "") > 2000:
            raise AuthorizeError("invalid_request", "state longo demais.")
        pedido = Pedido(
            client_id=client.client_id,
            redirect_uri=str(params.redirect_uri),
            redirect_informado=params.redirect_uri_provided_explicitly,
            desafio=params.code_challenge,
            state=params.state,
        )
        return f"{self.config.url}/consentimento?pedido={pedido.assinar()}"

    async def load_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: str
    ) -> AuthorizationCode | None:
        achada = await no_banco(autorizacoes.do_codigo, client.client_id, authorization_code)
        if achada is None:
            return None
        return AuthorizationCode(
            code=authorization_code,
            scopes=[],
            expires_at=achada.codigo_expira_em.timestamp(),
            client_id=client.client_id,
            code_challenge=achada.desafio,
            redirect_uri=achada.redirect_uri,
            redirect_uri_provided_explicitly=achada.redirect_informado,
        )

    async def exchange_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: AuthorizationCode
    ) -> OAuthToken:
        return _token(await no_banco(autorizacoes.trocar_codigo, authorization_code.code))

    async def load_refresh_token(
        self, client: OAuthClientInformationFull, refresh_token: str
    ) -> RefreshToken | None:
        achado = await no_banco(autorizacoes.da_renovacao, client.client_id, refresh_token)
        if achado is None:
            return None
        return RefreshToken(
            token=refresh_token,
            client_id=client.client_id,
            scopes=[],
            expires_at=int(achado.expira_em.timestamp()),
        )

    async def exchange_refresh_token(
        self, client: OAuthClientInformationFull, refresh_token: RefreshToken, scopes: list[str]
    ) -> OAuthToken:
        par = await no_banco(autorizacoes.renovar, refresh_token.token)
        # Quem está em uso renova de hora em hora: é o relógio da faxina.
        await no_banco(autorizacoes.limpar_vencidos)
        return _token(par)

    async def verify_token(self, token: str) -> AccessToken | None:
        """De quem é a credencial do cabeçalho ``Authorization`` do ``/mcp``, ou ``None``."""

        if token.startswith("ntn_"):
            if not self.config.repasse or not CHAVE_DO_NOTION.fullmatch(token):
                return None
            return self._acesso(token, "repasse", quem=cifra.resumo(token)[:16])
        if token.startswith(cifra.PREFIXO_CHAVE):
            conexao = await no_banco(contas.conexao_da_chave, token)
            return self._da_conexao(token, "chave", conexao)
        if token.startswith(cifra.PREFIXO_ACESSO):
            achado = await no_banco(autorizacoes.do_acesso, token)
            if achado is None:
                return None
            autorizacao = achado.autorizacao
            return self._da_conexao(
                token, "oauth", autorizacao.conexao, client_id=autorizacao.cliente_id
            )
        return None

    def _da_conexao(
        self, token: str, via: str, conexao: Conexao | None, client_id: str | None = None
    ) -> AccessToken | None:
        # A lista de convidados vale a cada acesso: quem saiu dela perde o que já tinha.
        if conexao is None or not self.config.aceita(conexao.conta.email):
            return None
        return self._acesso(
            token, via, quem=str(conexao.conta_id), conexao=str(conexao.pk), client_id=client_id
        )

    def _acesso(
        self,
        token: str,
        via: str,
        *,
        quem: str,
        conexao: str | None = None,
        client_id: str | None = None,
    ) -> AccessToken:
        return AccessToken(
            token=token,
            client_id=client_id or via,
            scopes=[],
            resource=self.config.url_mcp,
            subject=quem,
            claims={"via": via, "conexao": conexao},
        )
