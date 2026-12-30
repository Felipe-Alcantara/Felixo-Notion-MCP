"""Suíte do servidor hospedado.

Roda num processo só dela (``tests/api/test_hospedado.py`` a chama), porque o Django aceita um
``settings`` por processo e o app local usa outro. À mão: ``pytest tests/hospedado``. O banco é um
SQLite temporário; com ``HOSPEDADO_TESTE_DATABASE_URL``, o que ela apontar, que é apagado.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import Mock

import pytest

_pasta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ.update(
    HOSPEDADO_URL="https://mcp.exemplo.com",
    DJANGO_SECRET_KEY="chave-de-teste-comprida-com-mais-de-cinquenta-caracteres",
    HOSPEDADO_CHAVE_CIFRAGEM="MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=",
    DATABASE_URL=os.environ.get("HOSPEDADO_TESTE_DATABASE_URL")
    or f"sqlite:///{(Path(_pasta.name) / 'teste.sqlite3').as_posix()}",
    NOTION_OAUTH_CLIENT_ID="cliente-notion",
    NOTION_OAUTH_CLIENT_SECRET="segredo-do-app-notion",
    HOSPEDADO_CONVIDADOS="ana@exemplo.com, Bia@Exemplo.com",
    HOSPEDADO_REPASSE="1",
    DJANGO_SETTINGS_MODULE="felixo_notion_mcp.api.hospedado.settings",
    # Credenciais da máquina, como se alguém as tivesse deixado no servidor.
    NOTION_TOKEN="ntn_da_maquina",
    NOTION_DATABASE_ID="database-da-maquina",
    GITHUB_TOKEN="ghp_da_maquina",
    GITHUB_TOKEN_FELIPE="ghp_da_maquina",
    OPENROUTER_API_KEY="sk-da-maquina",
)

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.db import connections  # noqa: E402

from felixo_notion_mcp.api.hospedado import credenciais  # noqa: E402
from felixo_notion_mcp.repositories.hospedado import contas  # noqa: E402
from felixo_notion_mcp.repositories.hospedado.models import (  # noqa: E402
    ClienteOAuth,
    Conexao,
    Conta,
)


def pytest_collection_modifyitems(items):
    """Junto do resto, os dois settings brigariam, e as falhas não diriam por quê."""

    if any("hospedado" not in item.path.parts for item in items):
        raise pytest.UsageError("tests/hospedado roda num processo só dela: chame-a sozinha.")


@pytest.fixture(scope="session", autouse=True)
def _banco():
    call_command("migrate", verbosity=0)
    yield
    connections.close_all()


@pytest.fixture(autouse=True)
def _limpo(_banco):
    yield
    Conta.objects.all().delete()
    ClienteOAuth.objects.all().delete()


@pytest.fixture(autouse=True)
def _sem_rede(monkeypatch):
    """Nenhum teste sai para a rede: quem precisa do Notion usa a fixture ``notion``."""

    monkeypatch.setattr(
        "requests.sessions.Session.request", Mock(side_effect=AssertionError("foi à rede"))
    )


@pytest.fixture(autouse=True)
def _relogio_dos_limites_parado(monkeypatch):
    """A janela é o minuto cheio: um teste que passasse por uma virada veria o limite zerar."""

    monkeypatch.setattr("felixo_notion_mcp.api.hospedado.limites.monotonic", lambda: 1000.0)


@pytest.fixture
def config():
    return settings.HOSPEDADO


class NotionFalso:
    """As rotas de OAuth do Notion, com uma pessoa por código."""

    def __init__(self) -> None:
        self.pedidos: list[tuple[str, dict]] = []
        self.recusar: dict[str, str] = {}
        self.renovacoes = 0

    def post(self, url, *, json, auth, headers, timeout):
        rota = url.split("/v1", 1)[1]
        self.pedidos.append((rota, json))
        assert auth == ("cliente-notion", "segredo-do-app-notion")
        assert headers["Notion-Version"] >= "2026-03-11"
        chave = json.get("grant_type", rota)
        if chave in self.recusar:
            return Mock(status_code=400, json=lambda: {"error": self.recusar[chave]})
        if rota == "/oauth/revoke":
            return Mock(status_code=200, json=lambda: {"request_id": "r1"})
        if json["grant_type"] == "refresh_token":
            self.renovacoes += 1
            novo = {"access_token": f"ntn_renovado{self.renovacoes}", "refresh_token": "nrt_novo"}
            return Mock(status_code=200, json=lambda: {**novo, "bot_id": "b"})
        return Mock(status_code=200, json=lambda: self.pessoa(json["code"]))

    @staticmethod
    def pessoa(nome: str) -> dict:
        """``ana`` autorizando: o código do Notion é o nome dela."""

        return {
            "access_token": f"ntn_acesso_{nome}",
            "refresh_token": f"nrt_renovacao_{nome}",
            "bot_id": f"bot-{nome}",
            "workspace_name": f"Workspace de {nome}",
            "owner": {
                "type": "user",
                "user": {
                    "id": f"usuario-{nome}",
                    "name": nome.title(),
                    "person": {"email": f"{nome}@exemplo.com"},
                },
            },
        }


@pytest.fixture
def notion(monkeypatch):
    falso = NotionFalso()
    monkeypatch.setattr("felixo_notion_mcp.integrations.notion_oauth.requests.post", falso.post)
    return falso


@pytest.fixture
def ana(notion, config) -> tuple[Conta, Conexao]:
    return credenciais.entrar_com_notion(config, "ana")


@pytest.fixture
def bia(notion, config) -> tuple[Conta, Conexao]:
    return credenciais.entrar_com_notion(config, "bia")


@pytest.fixture
def chave_da_ana(ana):
    conta, conexao = ana
    return contas.criar_chave(conta, conexao.pk, "Claude Code")[1]


class ApiDoNotion:
    """A API do Notion no fio: responde o mínimo e anota com que token e aonde se foi."""

    def __init__(self) -> None:
        self.pedidos: list[tuple[str, str]] = []
        self.recusados: set[str] = set()

    def __call__(self, method, url, *, headers, **_kwargs):
        token = headers["Authorization"].removeprefix("Bearer ")
        self.pedidos.append((token, url))
        if token in self.recusados:
            corpo = {"code": "unauthorized", "message": "API token is invalid."}
            texto = json.dumps(corpo)
            return Mock(status_code=401, text=texto, content=texto.encode(), headers={})
        colunas = {"Nome": {"type": "title", "title": {}}, "x": {"type": "rich_text"}}
        rota = url.split("/v1", 1)[1]
        corpo = {
            "id": "x",
            "properties": colunas,
            "data_sources": [{"id": "ds1", "name": "Fonte"}],
            "results": [],
            # O título diz de quem é o token: é o que o teste de isolamento compara.
            "title": [{"plain_text": f"visto por {token}"}],
        }
        bloco = {"object": "block", "id": "b1", "type": "paragraph", "paragraph": {"rich_text": []}}
        if rota.split("?")[0].endswith("/children"):
            corpo = {"results": [bloco]}
        elif rota.startswith("/blocks/"):
            corpo = bloco
        texto = json.dumps(corpo)
        return Mock(
            status_code=200, json=lambda: corpo, headers={}, text=texto, content=texto.encode()
        )

    def tokens(self) -> set[str]:
        return {token for token, _ in self.pedidos}


@pytest.fixture
def api_do_notion(monkeypatch):
    api = ApiDoNotion()
    monkeypatch.setattr("felixo_notion_mcp.integrations.notion_client.requests.request", api)
    return api


@pytest.fixture
def http(config):
    """O servidor inteiro, com os limites zerados."""

    from starlette.testclient import TestClient

    from felixo_notion_mcp.api.hospedado.asgi import criar_app

    with TestClient(
        criar_app(config),
        base_url=config.url,
        client=("203.0.113.7", 50000),
        follow_redirects=False,
    ) as cliente:
        yield cliente


@pytest.fixture
def mcp(http):
    """Uma chamada JSON-RPC ao ``/mcp``: ``mcp(token, metodo, params)``."""

    def pedir(token: str | None, metodo: str, **params):
        cabecalhos = {"accept": "application/json, text/event-stream"}
        if token is not None:
            cabecalhos["authorization"] = f"Bearer {token}"
        corpo = {"jsonrpc": "2.0", "id": 1, "method": metodo, "params": params}
        return http.post("/mcp", headers=cabecalhos, json=corpo)

    return pedir


@pytest.fixture
def chamar(mcp):
    """O resultado de uma ferramenta: ``chamar(token, nome, **argumentos)``."""

    def pedir(token: str, nome: str, /, **argumentos) -> dict:
        resposta = mcp(token, "tools/call", name=nome, arguments=argumentos)
        assert resposta.status_code == 200, resposta.text
        return resposta.json()["result"]

    return pedir
