"""Contrato da API REST: rotas, métodos e campos que a SPA e scripts consomem.

As rotas de tarefas, opções e GitHub têm os testes de comportamento em
``tests/api/http/test_api_tarefas.py``; aqui ficam presos a lista inteira de rotas, os métodos
que cada uma aceita e o formato das respostas que aqueles testes não conferem.
"""

from __future__ import annotations

import os

import pytest

pytest.importorskip("django")

import responses  # noqa: E402

from felixo_notion_mcp.core.constants import NOTION_BASE_URL  # noqa: E402

#: Rota (sob ``/api/``) -> métodos aceitos. ``health`` responde a qualquer método.
ROTAS = {
    "health": None,
    "tarefas": "GET, POST",
    "tarefas/<str:task_id>": "PATCH",
    "opcoes": "GET",
    "database-atual": "GET",
    "databases": "GET",
    "databases/<str:database_id>": "GET",
    "github/atualizar": "POST",
}


@pytest.fixture(scope="module", autouse=True)
def _django():
    os.environ.setdefault("DJANGO_DEBUG", "1")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "felixo_notion_mcp.api.http.config.settings")
    import django

    django.setup()


@pytest.fixture
def client(monkeypatch):
    from django.test import Client

    monkeypatch.setenv("NOTION_TOKEN", "ntn_test_token")
    monkeypatch.setenv("NOTION_DATABASE_ID", "db_tarefas")
    return Client(HTTP_HOST="localhost")


def test_rotas_sao_as_mesmas():
    from felixo_notion_mcp.api.http.rest.urls import urlpatterns

    assert {str(rota.pattern) for rota in urlpatterns} == set(ROTAS)


@pytest.mark.parametrize("rota", [r for r, metodos in ROTAS.items() if metodos])
def test_cada_rota_aceita_os_mesmos_metodos(client, rota):
    caminho = rota.replace("<str:task_id>", "x").replace("<str:database_id>", "x")

    resposta = client.options(f"/api/{caminho}")

    assert resposta.status_code == 405
    assert resposta["Allow"] == ROTAS[rota]


def test_health_responde_sem_configuracao(client, monkeypatch):
    monkeypatch.delenv("NOTION_TOKEN")

    assert client.get("/api/health").json() == {"status": "ok", "service": "automacoes-notion"}


def test_database_atual_sem_configuracao_e_400(client, monkeypatch):
    monkeypatch.delenv("NOTION_TOKEN")
    monkeypatch.delenv("NOTION_DATABASE_ID")

    resposta = client.get("/api/database-atual")

    assert resposta.status_code == 400
    assert "NOTION_DATABASE_ID" in resposta.json()["erro"]["mensagem"]


@responses.activate
def test_databases_lista_id_titulo_e_url(client):
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/search",
        json={
            "results": [{"id": "db1", "url": "u1", "title": [{"plain_text": "Livros"}]}],
            "has_more": False,
        },
    )

    resposta = client.get("/api/databases", {"query": "Liv"})

    assert resposta.status_code == 200
    assert resposta.json() == {"databases": [{"id": "db1", "titulo": "Livros", "url": "u1"}]}


@responses.activate
def test_database_detalhe_traz_colunas_e_linhas(client):
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/databases/db1",
        json={"data_sources": [{"id": "ds1", "name": "Livros"}]},
    )
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/data_sources/ds1",
        json={"properties": {"Nome": {"type": "title", "title": {}}}},
    )
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/data_sources/ds1/query",
        json={
            "results": [
                {
                    "id": "l1",
                    "url": "u1",
                    "properties": {
                        "Nome": {"type": "title", "title": [{"plain_text": "Dom Casmurro"}]}
                    },
                }
            ],
            "has_more": False,
        },
    )

    resposta = client.get("/api/databases/db1")

    assert resposta.status_code == 200
    assert resposta.json() == {
        "id": "db1",
        "colunas": [{"nome": "Nome", "tipo": "title"}],
        "linhas": [{"id": "l1", "url": "u1", "valores": {"Nome": "Dom Casmurro"}}],
    }
