"""O que toda requisição passa antes de chegar ao MCP, ao OAuth ou ao Django."""

from __future__ import annotations

import ipaddress
import json
import os
from urllib.parse import parse_qsl

from mcp.server.transport_security import RequestBodyLimitMiddleware
from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from felixo_notion_mcp.api.hospedado.config import Config
from felixo_notion_mcp.api.hospedado.limites import Ritmo
from felixo_notion_mcp.api.hospedado.registro_de_log import sem_segredos

#: Nomes com que se costuma pôr credencial na URL.
_CREDENCIAIS_NA_URL = {
    "access_token",
    "api_key",
    "apikey",
    "auth",
    "authorization",
    "bearer",
    "key",
    "notion_token",
    "refresh_token",
    "token",
}

_CORPO_MAXIMO = 64 * 1024

#: Por minuto e por IP. O Claude fala com o servidor de poucos IPs, que valem por muita gente: por
#: isso o ``/mcp`` tem folga, e o limite de verdade ali é por conta.
_POR_IP = {"mcp": 1200, "register": 30, "oauth": 240, "telas": 120}
_REGISTROS_POR_HORA = 500

#: Vão em toda resposta que não trouxer o seu.
_CABECALHOS = (
    # Sem ``form-action``: o navegador o aplica também ao redirect que vem depois do formulário, e
    # o consentimento termina num redirect para o cliente.
    (
        b"content-security-policy",
        b"default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; "
        b"frame-ancestors 'none'",
    ),
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"same-origin"),
    (b"cache-control", b"no-store"),
)


def ip_de(scope: Scope) -> str:
    """O IP de quem chamou; no IPv6, a rede /64, que é o que uma pessoa recebe.

    ``X-Real-IP`` é posto pela borda do Railway. Fora dele, qualquer um o escreveria.
    """

    ip = (scope.get("client") or ("", 0))[0]
    if os.environ.get("RAILWAY_ENVIRONMENT_NAME"):
        ip = Headers(scope=scope).get("x-real-ip", ip)
    try:
        endereco = ipaddress.ip_address(ip)
    except ValueError:
        return "desconhecido"
    if endereco.version == 6:
        return str(ipaddress.ip_network((endereco, 64), strict=False))
    return str(endereco)


def _tem_credencial(caminho: str, query: bytes) -> bool:
    """Pelo nome do parâmetro; no ``/mcp``, que não usa query, também pelo formato do valor."""

    # Fora do ``/mcp`` o formato enganaria: um ``code_challenge`` aleatório às vezes parece token.
    return any(
        nome.lower() in _CREDENCIAIS_NA_URL
        or (caminho == "/mcp" and sem_segredos(valor) != valor)
        for nome, valor in parse_qsl(query.decode("latin-1"), keep_blank_values=True)
    )


def _grupo(caminho: str) -> str:
    if caminho == "/mcp":
        return "mcp"
    if caminho == "/register":
        return "register"
    return "oauth" if caminho in {"/authorize", "/token", "/revoke"} else "telas"


class Portao:
    """Host, credencial na URL, ritmo por IP, tamanho do corpo e cabeçalhos de segurança."""

    def __init__(self, app: ASGIApp, config: Config) -> None:
        self._mcp = app
        self._resto = RequestBodyLimitMiddleware(app, _CORPO_MAXIMO)
        self._host = config.host
        self._ritmos = {grupo: Ritmo(maximo) for grupo, maximo in _POR_IP.items()}
        self._registros = Ritmo(_REGISTROS_POR_HORA, janela_s=3600)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            # Só o início e o fim do processo: o servidor não tem WebSocket.
            if scope["type"] == "lifespan":
                await self._mcp(scope, receive, send)
            return

        async def enviar(mensagem: Message) -> None:
            if mensagem["type"] == "http.response.start":
                postos = {nome.lower() for nome, _ in mensagem["headers"]}
                mensagem["headers"] = [
                    *mensagem["headers"],
                    *(par for par in _CABECALHOS if par[0] not in postos),
                ]
            await send(mensagem)

        caminho = scope["path"]
        if caminho == "/saude":
            # O Railway confere com outro ``Host`` e sem parar: responde antes de tudo.
            await _responder(enviar, 200, {"status": "ok"})
            return
        recusado = self._recusar(scope, caminho)
        if recusado:
            await _responder(enviar, *recusado)
            return
        await (self._mcp if caminho == "/mcp" else self._resto)(scope, receive, enviar)

    def _recusar(self, scope: Scope, caminho: str) -> tuple[int, dict[str, str]] | None:
        if Headers(scope=scope).get("host", "").lower() != self._host:
            return 400, {"error": "invalid_host"}
        if _tem_credencial(caminho, scope.get("query_string", b"")):
            return 400, {
                "error": "invalid_request",
                "error_description": "Credencial não vai na URL: use o cabeçalho Authorization. "
                "Se era uma chave de verdade, troque-a.",
            }
        grupo = _grupo(caminho)
        if not self._ritmos[grupo].permite(ip_de(scope)) or (
            grupo == "register" and not self._registros.permite("todos")
        ):
            return 429, {"error": "too_many_requests", "error_description": "Espere um minuto."}
        return None


async def _responder(send: Send, status: int, corpo: dict[str, str]) -> None:
    cabecalhos = [(b"content-type", b"application/json")]
    if status == 429:
        cabecalhos.append((b"retry-after", b"60"))
    await send({"type": "http.response.start", "status": status, "headers": cabecalhos})
    texto = json.dumps(corpo, ensure_ascii=False)
    await send({"type": "http.response.body", "body": texto.encode()})
