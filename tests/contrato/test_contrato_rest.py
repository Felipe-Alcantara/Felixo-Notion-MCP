"""Contrato da API REST: rotas, métodos e campos que a SPA e scripts consomem.

As rotas de tarefas, opções e GitHub têm os testes de comportamento em
``tests/api/http/test_api_tarefas.py``; aqui ficam presos a lista inteira de rotas, os métodos
que cada uma aceita e o formato das respostas que aqueles testes não conferem.
"""

from __future__ import annotations

import json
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
def test_databases_lista_id_titulo_e_url_em_ordem_de_titulo(client):
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/search",
        json={
            "results": [
                {"id": "db2", "title": [{"plain_text": "revistas"}]},
                {"id": "db1", "url": "u1", "title": [{"plain_text": "Livros"}]},
            ],
            "has_more": False,
        },
    )

    resposta = client.get("/api/databases", {"query": "Liv"})

    assert resposta.status_code == 200
    assert resposta.json() == {
        "databases": [
            {"id": "db1", "titulo": "Livros", "url": "u1"},
            {"id": "db2", "titulo": "revistas", "url": ""},
        ]
    }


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


@responses.activate
def test_tarefa_sai_com_os_oito_campos(client):
    pagina = {
        "id": "t1",
        "url": "u1",
        "properties": {
            "Tarefa": {"type": "title", "title": [{"plain_text": "Ler"}]},
            "Etapa": {"type": "status", "status": {"name": "Entrada"}},
            "Prazo": {"type": "date", "date": {"start": "2026-07-01"}},
            "Esforço": {"type": "status", "status": {"name": "Dias"}},
            "Áreas da vida": {"type": "relation", "relation": [{"id": "a1"}]},
        },
    }
    area = {
        "id": "a1",
        "properties": {"Nome": {"type": "title", "title": [{"plain_text": "Estudos"}]}},
    }
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/databases/db_tarefas/query",
        json={"results": [pagina], "has_more": False},
    )
    responses.add(responses.PATCH, f"{NOTION_BASE_URL}/pages/t1", json=pagina)
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/databases/db_tarefas",
        json={
            "properties": {
                "Áreas da vida": {"type": "relation", "relation": {"database_id": "db_areas"}}
            }
        },
    )
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/databases/db_areas/query",
        json={"results": [area], "has_more": False},
    )
    esperada = {
        "id": "t1",
        "nome": "Ler",
        "status": "Entrada",
        "prazo": "2026-07-01",
        "duracao": "Dias",
        "areas": ["a1"],
        "areas_nomes": ["Estudos"],
        "url": "u1",
    }

    lista = client.get("/api/tarefas")
    editada = client.patch(
        "/api/tarefas/t1", data='{"status": "Entrada"}', content_type="application/json"
    )

    assert lista.json() == {"tarefas": [esperada]}
    assert editada.json() == esperada


@pytest.mark.parametrize(
    ("metodo", "rota", "corpo", "motivo"),
    [
        ("post", "tarefas", {}, "'nome' é obrigatório"),
        ("post", "tarefas", {"nome": " "}, "'nome' é obrigatório"),
        ("post", "tarefas", {"nome": 3}, "'nome' deve ser uma string"),
        ("post", "tarefas", {"nome": "A", "prazo": 1}, "'prazo' deve ser uma string"),
        ("post", "tarefas", {"nome": "A", "areas": "a1"}, "'areas' deve ser uma lista de strings"),
        ("patch", "tarefas/t1", {}, "ao menos um campo deve ser informado"),
        # O ID vem da rota: no corpo ele é ignorado, como qualquer campo desconhecido.
        ("patch", "tarefas/t1", {"task_id": "t2"}, "ao menos um campo deve ser informado"),
        (
            "patch",
            "tarefas/t1",
            {"status": None},
            "Ao menos um campo deve ser informado para editar.",
        ),
        ("post", "github/atualizar", {}, "'contas' é obrigatório"),
        (
            "post",
            "github/atualizar",
            {"contas": ["a", 1]},
            "'contas' deve ser uma lista de strings",
        ),
        (
            "post",
            "github/atualizar",
            {"contas": "a", "sem_readme": "sim"},
            "'sem_readme' deve ser booleano",
        ),
    ],
)
def test_entrada_invalida_diz_o_motivo(client, monkeypatch, metodo, rota, corpo, motivo):
    monkeypatch.delenv("GITHUB_CONTAS", raising=False)

    resposta = getattr(client, metodo)(
        f"/api/{rota}", data=json.dumps(corpo), content_type="application/json"
    )

    assert resposta.status_code == 400
    assert resposta.json() == {
        "erro": {"codigo": "validacao", "mensagem": f"Requisição inválida: {motivo}"}
    }


def test_github_sem_database_diz_o_motivo(client, monkeypatch):
    monkeypatch.delenv("NOTION_DATABASE_ID")

    resposta = client.post(
        "/api/github/atualizar", data='{"contas": "a"}', content_type="application/json"
    )

    assert resposta.status_code == 400
    assert resposta.json()["erro"]["mensagem"] == "Requisição inválida: 'database' é obrigatório"


def test_github_sem_corpo_usa_contas_e_database_do_ambiente(client, monkeypatch):
    from felixo_notion_mcp.services import inventario_github

    chamadas = []

    def atualizar_repos(contas, database_id, **opcoes):
        chamadas.append((contas, database_id, opcoes["sincronizar_readme"]))
        return inventario_github.ResumoInventario()

    monkeypatch.setenv("GITHUB_CONTAS", "felipe, outra")
    monkeypatch.setattr(inventario_github, "atualizar_repos", atualizar_repos)

    resposta = client.post("/api/github/atualizar", data="{}", content_type="application/json")

    assert chamadas == [(["felipe", "outra"], "db_tarefas", True)]
    assert resposta.json() == {
        "repos_encontrados": 0,
        "paginas_criadas": 0,
        "paginas_atualizadas": 0,
        "paginas_puladas": 0,
        "readmes_escritos": 0,
        "readmes_atualizados": 0,
        "erros": [],
        "avisos": [],
    }
