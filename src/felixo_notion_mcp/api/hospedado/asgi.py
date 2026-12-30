"""O processo único do servidor hospedado: ``/mcp``, as rotas de OAuth, o Django e ``/saude``."""

from __future__ import annotations

import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "felixo_notion_mcp.api.hospedado.settings")

from django.conf import settings  # noqa: E402
from django.core.asgi import get_asgi_application  # noqa: E402

# Carrega os apps do Django: os módulos abaixo importam modelos.
_django = get_asgi_application()

from mcp.server.auth.handlers.metadata import MetadataHandler  # noqa: E402
from mcp.server.auth.provider import construct_redirect_uri  # noqa: E402
from mcp.server.auth.routes import (  # noqa: E402
    build_metadata,
    cors_middleware,
    create_auth_routes,
    create_protected_resource_routes,
)
from mcp.server.auth.settings import (  # noqa: E402
    AuthSettings,
    ClientRegistrationOptions,
    RevocationOptions,
)
from mcp.server.transport_security import TransportSecuritySettings  # noqa: E402
from pydantic import AnyHttpUrl  # noqa: E402
from starlette.responses import Response  # noqa: E402
from starlette.routing import Mount, Route  # noqa: E402
from starlette.types import ASGIApp, Message, Receive, Scope, Send  # noqa: E402

from felixo_notion_mcp.api.hospedado import registro_de_log  # noqa: E402
from felixo_notion_mcp.api.hospedado.config import Config  # noqa: E402
from felixo_notion_mcp.api.hospedado.ferramentas import ServidorHospedado  # noqa: E402
from felixo_notion_mcp.api.hospedado.oauth import Provedor, revogar  # noqa: E402
from felixo_notion_mcp.api.hospedado.portao import CORPO_DO_MCP, Portao  # noqa: E402


def _com_iss(app: ASGIApp, url: str) -> ASGIApp:
    """Põe ``iss`` também nos erros que o SDK devolve ao cliente por redirect (RFC 9207)."""

    async def responder(scope: Scope, receive: Receive, send: Send) -> None:
        async def enviar(mensagem: Message) -> None:
            if mensagem["type"] == "http.response.start":
                mensagem["headers"] = [
                    (nome, construct_redirect_uri(valor.decode(), iss=url).encode())
                    if nome == b"location" and not valor.startswith(f"{url}/".encode())
                    else (nome, valor)
                    for nome, valor in mensagem["headers"]
                ]
            await send(mensagem)

        await app(scope, receive, enviar)

    return responder


def _rotas_de_oauth(config: Config, provedor: Provedor, auth: AuthSettings) -> list[Route]:
    registro = ClientRegistrationOptions(enabled=True)
    metadados = build_metadata(
        auth.issuer_url, None, registro, RevocationOptions(enabled=True)
    )
    # O SDK anuncia só cliente com segredo; aqui todos são públicos.
    metadados.token_endpoint_auth_methods_supported = ["none"]
    metadados.revocation_endpoint_auth_methods_supported = ["none"]
    metadados.authorization_response_iss_parameter_supported = True
    metadados.op_policy_uri = AnyHttpUrl(f"{config.url}/privacidade")
    metadados.op_tos_uri = AnyHttpUrl(f"{config.url}/termos")
    descoberta = "/.well-known/oauth-authorization-server"
    metodos = ["GET", "OPTIONS"]
    rotas = [
        Route(
            descoberta,
            endpoint=cors_middleware(MetadataHandler(metadados).handle, metodos),
            methods=metodos,
        ),
        Route(
            "/revoke",
            endpoint=cors_middleware(revogar, ["POST", "OPTIONS"]),
            methods=["POST", "OPTIONS"],
        ),
    ]
    for rota in create_auth_routes(
        provedor,
        issuer_url=auth.issuer_url,
        client_registration_options=registro,
    ):
        if rota.path == "/authorize":
            rota.app = _com_iss(rota.app, config.url)
        if rota.path != descoberta:
            rotas.append(rota)
    # O SDK serve a descoberta em ``/.well-known/oauth-protected-resource/mcp``; quem procura na
    # raiz acha a mesma.
    (recurso,) = create_protected_resource_routes(auth.resource_server_url, [auth.issuer_url])
    rotas.append(
        Route("/.well-known/oauth-protected-resource", endpoint=recurso.endpoint, methods=metodos)
    )
    return rotas


def _so_post(app: ASGIApp) -> ASGIApp:
    """``GET`` no ``/mcp`` abriria um fluxo de avisos que este servidor nunca manda e que ficaria
    aberto para sempre. A especificação permite responder 405."""

    async def responder(scope: Scope, receive: Receive, send: Send) -> None:
        if scope["method"] == "POST":
            await app(scope, receive, send)
        else:
            await Response(status_code=405, headers={"Allow": "POST"})(scope, receive, send)

    return responder


def criar_app(config: Config) -> ASGIApp:
    provedor = Provedor(config)
    servidor = ServidorHospedado(config, provedor)
    # Sem sessão: cada requisição traz a própria credencial, e uma nunca herda a de outra. O host já
    # foi conferido pelo Portao; o Origin não se confere porque não há cookie no ``/mcp``.
    app = servidor.streamable_http_app(
        stateless_http=True,
        json_response=True,
        max_request_body_size=CORPO_DO_MCP,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )
    (do_mcp,) = (rota for rota in app.router.routes if rota.path == "/mcp")
    # Por dentro da autenticação: sem credencial, a resposta segue sendo o 401 que abre o login.
    do_mcp.app.app = _so_post(do_mcp.app.app)
    app.router.routes[:0] = _rotas_de_oauth(config, provedor, servidor.settings.auth)
    app.router.routes.append(Mount("/", app=_django))
    return Portao(app, config)


app = criar_app(settings.HOSPEDADO)
# Depois do SDK, que instala o próprio log ao criar o servidor e escreveria o texto das exceções.
registro_de_log.configurar()
