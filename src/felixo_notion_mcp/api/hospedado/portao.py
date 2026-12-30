"""O que toda requisição passa antes de chegar ao MCP, ao OAuth ou ao Django.

O corpo é lido aqui, com vaga e prazo: quem manda devagar ocupa só as vagas do próprio IP, e o resto
do servidor nem começa a trabalhar. ``/saude`` responde antes de tudo isso.
"""

from __future__ import annotations

import asyncio
import ipaddress
import json
import os
from urllib.parse import parse_qsl

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from felixo_notion_mcp.api.hospedado.config import Config
from felixo_notion_mcp.api.hospedado.limites import Ritmo, Vagas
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

#: Um pedido MCP de 256 KB já é um texto de 80 páginas.
CORPO_DO_MCP = 256 * 1024
_CORPO_MAXIMO = 64 * 1024
PRAZO_DO_CORPO_S = 10

#: Por minuto e por IP. O Claude fala com o servidor de poucos IPs, que valem por muita gente: por
#: isso o ``/mcp`` tem folga, e o limite de verdade ali é por conta. O repasse não tem conta: o
#: limite dele é este, por IP e no total.
_POR_IP = {"mcp": 1200, "repasse": 60, "register": 30, "oauth": 240, "telas": 120}
_AO_TODO = {"repasse": (300, 60), "register": (500, 3600)}

#: Requisições ao mesmo tempo, por IP e ao todo, do primeiro byte do corpo ao fim da resposta.
_VAGAS = {
    "mcp": (60, 240),
    "repasse": (6, 24),
    "register": (10, 40),
    "oauth": (20, 100),
    "telas": (20, 100),
}

_MUITOS_PEDIDOS = (
    429,
    {"error": "too_many_requests", "error_description": "Pedidos demais. Espere um minuto."},
)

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


def _grupo(caminho: str, autorizacao: str) -> str:
    if caminho == "/mcp":
        return "repasse" if autorizacao[7:].startswith("ntn_") else "mcp"
    if caminho == "/register":
        return "register"
    return "oauth" if caminho in {"/authorize", "/token", "/revoke"} else "telas"


class Portao:
    """Host, credencial na URL, ritmo e vagas por IP, corpo e cabeçalhos de segurança."""

    def __init__(self, app: ASGIApp, config: Config) -> None:
        self._app = app
        self._host = config.host
        self._ritmos = {grupo: Ritmo(maximo) for grupo, maximo in _POR_IP.items()}
        self._totais = {grupo: Ritmo(*limite) for grupo, limite in _AO_TODO.items()}
        self._vagas = {grupo: Vagas(*limite) for grupo, limite in _VAGAS.items()}

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            # Só o início e o fim do processo: o servidor não tem WebSocket.
            if scope["type"] == "lifespan":
                await self._app(scope, receive, send)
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
        cabecalhos = Headers(scope=scope)
        grupo = _grupo(caminho, cabecalhos.get("authorization", ""))
        ip = ip_de(scope)
        recusado = self._recusar(scope, caminho, grupo, ip)
        if recusado:
            await _responder(enviar, *recusado)
            return
        with self._vagas[grupo].ocupar(ip) as ha_vaga:
            if not ha_vaga:
                await _responder(enviar, *_MUITOS_PEDIDOS)
                return
            if caminho == "/mcp" and "authorization" not in cabecalhos:
                # A resposta é 401 qualquer que seja o corpo: não vale a espera.
                corpo: bytes | int = b""
            else:
                corpo = await _ler_corpo(
                    receive, cabecalhos, CORPO_DO_MCP if caminho == "/mcp" else _CORPO_MAXIMO
                )
            if isinstance(corpo, int):
                await _responder(enviar, corpo, {"error": "invalid_request"})
                return
            await self._app(scope, _ja_lido(corpo, receive), enviar)

    def _recusar(
        self, scope: Scope, caminho: str, grupo: str, ip: str
    ) -> tuple[int, dict[str, str]] | None:
        if Headers(scope=scope).get("host", "").lower() != self._host:
            return 400, {"error": "invalid_host"}
        if _tem_credencial(caminho, scope.get("query_string", b"")):
            return 400, {
                "error": "invalid_request",
                "error_description": "Credencial não vai na URL: use o cabeçalho Authorization. "
                "Se era uma chave de verdade, troque-a.",
            }
        total = self._totais.get(grupo)
        if not self._ritmos[grupo].permite(ip) or (total and not total.permite("todos")):
            return _MUITOS_PEDIDOS
        return None


async def _ler_corpo(receive: Receive, cabecalhos: Headers, maximo: int) -> bytes | int:
    """O corpo inteiro, ou o status da recusa: 413 se é grande, 408 se demorou ou não terminou."""

    declarado = cabecalhos.get("content-length", "")
    if declarado.isdecimal() and int(declarado[:12]) > maximo:
        return 413
    corpo = bytearray()
    try:
        async with asyncio.timeout(PRAZO_DO_CORPO_S):
            while True:
                mensagem = await receive()
                if mensagem["type"] == "http.disconnect":
                    return 408
                corpo += mensagem.get("body", b"")
                if len(corpo) > maximo:
                    return 413
                if not mensagem.get("more_body"):
                    return bytes(corpo)
    except TimeoutError:
        return 408


def _ja_lido(corpo: bytes, receive: Receive) -> Receive:
    """O ``receive`` que entrega o corpo já lido e, depois, só a desconexão."""

    entregue = False

    async def receber() -> Message:
        nonlocal entregue
        if not entregue:
            entregue = True
            return {"type": "http.request", "body": corpo, "more_body": False}
        while (mensagem := await receive())["type"] != "http.disconnect":
            pass
        return mensagem

    return receber


async def _responder(send: Send, status: int, corpo: dict[str, str]) -> None:
    cabecalhos = [(b"content-type", b"application/json")]
    if status >= 400:
        # O corpo recusado pode estar a caminho: não espera por ele.
        cabecalhos.append((b"connection", b"close"))
    if status == 429:
        cabecalhos.append((b"retry-after", b"60"))
    await send({"type": "http.response.start", "status": status, "headers": cabecalhos})
    texto = json.dumps(corpo, ensure_ascii=False)
    await send({"type": "http.response.body", "body": texto.encode()})
