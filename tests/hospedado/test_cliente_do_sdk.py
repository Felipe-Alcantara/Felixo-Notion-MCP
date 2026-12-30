"""O cliente oficial do MCP, por HTTP de verdade, do 401 à ferramenta e ao refresh."""

from __future__ import annotations

import socket
import threading
import time
from dataclasses import replace
from urllib.parse import parse_qs, parse_qsl, urlsplit

import anyio
import httpx2
import pytest
import uvicorn
from mcp import ClientSession
from mcp.client.auth import OAuthClientProvider
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.auth import AuthorizationCodeResult, OAuthClientMetadata

from felixo_notion_mcp.api.hospedado.asgi import criar_app
from felixo_notion_mcp.api.hospedado.oauth import Pedido, aprovar


class _Guardado:
    tokens = cliente = None

    async def get_tokens(self):
        return self.tokens

    async def set_tokens(self, tokens):
        self.tokens = tokens

    async def get_client_info(self):
        return self.cliente

    async def set_client_info(self, cliente):
        self.cliente = cliente


@pytest.fixture
def no_ar(config):
    with socket.socket() as livre:
        livre.bind(("127.0.0.1", 0))
        porta = livre.getsockname()[1]
    aqui = replace(config, url=f"http://127.0.0.1:{porta}")
    servidor = uvicorn.Server(
        uvicorn.Config(criar_app(aqui), port=porta, log_config=None, access_log=False)
    )
    linha = threading.Thread(target=servidor.run)
    linha.start()
    while not servidor.started:
        time.sleep(0.02)
    yield aqui
    servidor.should_exit = True
    linha.join()


def test_cliente_oficial_autoriza_chama_e_renova(no_ar, ana, api_do_notion):
    voltas: list[dict[str, str]] = []
    guardado = _Guardado()

    async def abrir_navegador(url: str) -> None:
        async with httpx2.AsyncClient() as navegador:
            resposta = await navegador.get(url)
        pedido = parse_qs(urlsplit(resposta.headers["location"]).query)["pedido"][0]

        def consentir():
            return aprovar(no_ar, Pedido.ler(pedido), ana[0], str(ana[1].pk))

        destino = await anyio.to_thread.run_sync(consentir)
        voltas.append(dict(parse_qsl(urlsplit(destino).query)))

    async def receber() -> AuthorizationCodeResult:
        return AuthorizationCodeResult(**voltas[-1])

    async def usar() -> None:
        credencial = OAuthClientProvider(
            no_ar.url_mcp,
            OAuthClientMetadata(
                client_name="teste", redirect_uris=["http://localhost:3118/callback"]
            ),
            guardado,
            abrir_navegador,
            receber,
        )
        async with (
            httpx2.AsyncClient(auth=credencial, timeout=20) as http,
            streamable_http_client(no_ar.url_mcp, http_client=http) as (leitura, escrita),
            ClientSession(leitura, escrita) as sessao,
        ):
            await sessao.initialize()
            assert "conteudo" in {t.name for t in (await sessao.list_tools()).tools}
            assert not (await sessao.call_tool("schema", {"database_id": "db"})).is_error
            primeiro = guardado.tokens
            # O prazo chega: o cliente troca o refresh e segue, sem abrir o navegador de novo.
            credencial.context.token_expiry_time = 1
            assert not (await sessao.call_tool("schema", {"database_id": "db"})).is_error
            assert guardado.tokens.refresh_token != primeiro.refresh_token

    anyio.run(usar)
    assert [volta["iss"] for volta in voltas] == [no_ar.url]
    assert api_do_notion.tokens() == {"ntn_acesso_ana"}
