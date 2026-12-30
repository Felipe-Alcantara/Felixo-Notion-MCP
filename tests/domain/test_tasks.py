from __future__ import annotations

import json

import pytest
import responses
from tests.notion_falso import fonte_de, simular_database, url_das_linhas

from felixo_notion_mcp import CamposTarefa, NotionClient, TaskList, tarefa_de_pagina
from felixo_notion_mcp.core.constants import NOTION_BASE_URL

TOKEN = "ntn_test_token"
DB = "db_tarefas"


def criar_tasklist() -> TaskList:
    return TaskList(NotionClient(token=TOKEN), DB)


def pagina_tarefa(id_, nome, status=None, prazo=None, duracao=None, areas=None):
    """Monta o JSON cru de uma página de tarefa como vem do Notion."""
    props = {"Tarefa": {"type": "title", "title": [{"plain_text": nome}]}}
    if status is not None:
        props["Etapa"] = {"type": "status", "status": {"name": status}}
    if prazo is not None:
        props["Prazo"] = {"type": "date", "date": {"start": prazo}}
    if duracao is not None:
        props["Esforço"] = {"type": "status", "status": {"name": duracao}}
    if areas is not None:
        props["Áreas da vida"] = {
            "type": "relation",
            "relation": [{"id": aid} for aid in areas],
        }
    return {"id": id_, "url": f"https://notion.so/{id_}", "properties": props}


# -- Normalização ----------------------------------------------------------


def test_tarefa_de_pagina_extrai_campos():
    t = tarefa_de_pagina(
        pagina_tarefa(
            "t1",
            "Estudar",
            "Entrada",
            "2026-07-01",
            duracao="Dias",
            areas=["area-1"],
        ),
        CamposTarefa(),
    )
    assert t.id == "t1"
    assert t.nome == "Estudar"
    assert t.status == "Entrada"
    assert t.prazo == "2026-07-01"
    assert t.duracao == "Dias"
    assert t.areas == ["area-1"]
    assert t.areas_nomes == []  # puro, sem enriquecimento


def test_tarefa_de_pagina_lida_com_campos_ausentes():
    t = tarefa_de_pagina(pagina_tarefa("t1", "Sem status"), CamposTarefa())
    assert t.status is None
    assert t.prazo is None
    assert t.duracao is None
    assert t.areas == []


def test_campos_configuraveis():
    pagina = {
        "id": "t1",
        "properties": {"Título": {"type": "title", "title": [{"plain_text": "X"}]}},
    }
    t = tarefa_de_pagina(pagina, CamposTarefa(nome="Título"))
    assert t.nome == "X"


# -- Listar ----------------------------------------------------------------


@responses.activate
def test_listar_retorna_tarefas():
    simular_database(DB)
    responses.add(
        responses.POST,
        url_das_linhas(DB),
        json={"results": [pagina_tarefa("t1", "A", "Entrada")], "has_more": False},
        status=200,
    )
    tarefas = criar_tasklist().listar()
    assert [t.nome for t in tarefas] == ["A"]


@responses.activate
def test_listar_por_status_envia_filtro():
    simular_database(DB)
    responses.add(
        responses.POST,
        url_das_linhas(DB),
        json={"results": [], "has_more": False},
        status=200,
    )
    criar_tasklist().listar(status="Entrada")
    corpo = json.loads(responses.calls[1].request.body)
    assert corpo["filter"] == {
        "property": "Etapa",
        "status": {"equals": "Entrada"},
    }


@responses.activate
def test_listar_por_status_duracao_e_area_envia_filtro_composto():
    simular_database(DB)
    responses.add(
        responses.POST,
        url_das_linhas(DB),
        json={"results": [], "has_more": False},
        status=200,
    )
    criar_tasklist().listar(status="Entrada", duracao="Dias", areas=["area-1"])
    corpo = json.loads(responses.calls[1].request.body)
    assert corpo["filter"] == {
        "and": [
            {"property": "Etapa", "status": {"equals": "Entrada"}},
            {"property": "Esforço", "status": {"equals": "Dias"}},
            {"property": "Áreas da vida", "relation": {"contains": "area-1"}},
        ]
    }


# -- Criar -----------------------------------------------------------------


@responses.activate
def test_criar_envia_propriedades():
    simular_database(DB, SCHEMA_TAREFAS)
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/pages",
        json=pagina_tarefa("novo", "Nova tarefa", "Entrada"),
        status=200,
    )
    t = criar_tasklist().criar("Nova tarefa", status="Entrada", prazo="2026-07-01")
    chamada_criacao = next(
        chamada
        for chamada in responses.calls
        if chamada.request.method == "POST" and chamada.request.url.endswith("/pages")
    )
    corpo = json.loads(chamada_criacao.request.body)
    assert corpo["parent"] == {"type": "data_source_id", "data_source_id": fonte_de(DB)}
    assert corpo["properties"]["Tarefa"]["title"][0]["text"]["content"] == "Nova tarefa"
    assert corpo["properties"]["Etapa"]["status"]["name"] == "Entrada"
    assert corpo["properties"]["Prazo"]["date"]["start"] == "2026-07-01"
    assert t.id == "novo"


@responses.activate
def test_criar_em_database_generico_descobre_o_titulo_e_recusa_o_que_nao_cabe():
    schema_relatorios = {
        "id": DB,
        "title": [{"plain_text": "Relatórios diários"}],
        "properties": {
            "Relatório": {"type": "title", "title": {}},
            "Data": {"type": "date", "date": {}},
            "Status": {
                "type": "status",
                "status": {"options": [{"name": "Concluído"}]},
            },
        },
    }
    titulo = {"type": "title", "title": [{"plain_text": "25/08/2026"}]}
    simular_database(DB, schema_relatorios)
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/pages",
        json={"id": "novo", "url": "u", "properties": {"Relatório": titulo}},
    )
    tasklist = criar_tasklist()

    with pytest.raises(ValueError) as recusa:
        tasklist.criar(
            "25/08/2026", status="Entrada", prazo="2026-08-25", duracao="Dias", areas=["a1"]
        )
    # Uma mensagem só, com tudo o que não cabe: quem chama corrige de uma vez.
    for trecho in ("'Entrada' não é uma opção de 'Status'. Opções: Concluído", "prazo"):
        assert trecho in str(recusa.value)
    assert "duracao" in str(recusa.value) and "areas" in str(recusa.value)
    assert not [c for c in responses.calls if c.request.method == "POST"]

    # Nenhuma área, numa linha nova, não é um campo a gravar.
    assert tasklist.criar("25/08/2026", areas=[]).nome == "25/08/2026"
    corpo = json.loads(responses.calls[-1].request.body)
    assert list(corpo["properties"]) == ["Relatório"]


# -- Atualizar / concluir --------------------------------------------------


@responses.activate
def test_atualizar_status_faz_patch():
    responses.add(
        responses.PATCH,
        f"{NOTION_BASE_URL}/pages/t1",
        json=pagina_tarefa("t1", "A", "Concluída"),
        status=200,
    )
    t = criar_tasklist().atualizar_status("t1", "Concluída")
    corpo = json.loads(responses.calls[0].request.body)
    assert corpo["properties"]["Etapa"]["status"]["name"] == "Concluída"
    assert t.status == "Concluída"


@responses.activate
def test_concluir_usa_status_informado():
    responses.add(
        responses.PATCH,
        f"{NOTION_BASE_URL}/pages/t1",
        json=pagina_tarefa("t1", "A", "Concluída"),
        status=200,
    )
    t = criar_tasklist().concluir("t1", "Concluída")
    assert t.status == "Concluída"


# -- Criar com duracao/areas ------------------------------------------------


@responses.activate
def test_criar_com_duracao_e_areas():
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/pages",
        json=pagina_tarefa("novo", "Tarefa", duracao="Dias", areas=["a1"]),
        status=200,
    )
    simular_database(DB, SCHEMA_TAREFAS)
    simular_database(AREAS_DB)
    responses.add(
        responses.POST,
        url_das_linhas(AREAS_DB),
        json={"results": [pagina_area("a1", "Estudos")], "has_more": False},
        status=200,
    )
    t = criar_tasklist().criar("Tarefa", duracao="Dias", areas=["a1"])
    chamada_criacao = next(
        chamada
        for chamada in responses.calls
        if chamada.request.method == "POST" and chamada.request.url.endswith("/pages")
    )
    corpo = json.loads(chamada_criacao.request.body)
    assert corpo["properties"]["Esforço"]["status"]["name"] == "Dias"
    assert corpo["properties"]["Áreas da vida"]["relation"] == [{"id": "a1"}]
    assert t.duracao == "Dias"
    assert t.areas == ["a1"]


# -- Editar ----------------------------------------------------------------


@responses.activate
def test_editar_envia_campos_parciais():
    responses.add(
        responses.PATCH,
        f"{NOTION_BASE_URL}/pages/t1",
        json=pagina_tarefa("t1", "Renomeada", "Assim que possível", duracao="Poucas horas"),
        status=200,
    )
    t = criar_tasklist().editar(
        "t1",
        nome="Renomeada",
        status="Assim que possível",
        duracao="Poucas horas",
    )
    corpo = json.loads(responses.calls[0].request.body)
    assert corpo["properties"]["Tarefa"]["title"][0]["text"]["content"] == "Renomeada"
    assert corpo["properties"]["Etapa"]["status"]["name"] == "Assim que possível"
    assert corpo["properties"]["Esforço"]["status"]["name"] == "Poucas horas"
    assert t.nome == "Renomeada"


@responses.activate
def test_editar_aceita_areas():
    responses.add(
        responses.PATCH,
        f"{NOTION_BASE_URL}/pages/t1",
        json=pagina_tarefa("t1", "A", areas=["a1", "a2"]),
        status=200,
    )
    simular_database(DB, SCHEMA_TAREFAS)
    simular_database(AREAS_DB)
    responses.add(
        responses.POST,
        url_das_linhas(AREAS_DB),
        json={
            "results": [pagina_area("a1", "Estudos"), pagina_area("a2", "Trabalho")],
            "has_more": False,
        },
        status=200,
    )
    criar_tasklist().editar("t1", areas=["a1", "a2"])
    corpo = json.loads(responses.calls[0].request.body)
    assert corpo["properties"]["Áreas da vida"]["relation"] == [
        {"id": "a1"},
        {"id": "a2"},
    ]


def test_editar_sem_campos_levanta_erro():
    import pytest

    with pytest.raises(ValueError, match="Ao menos um campo"):
        criar_tasklist().editar("t1")


# -- Opções ----------------------------------------------------------------

AREAS_DB = "db_areas"

SCHEMA_TAREFAS = {
    "id": DB,
    "properties": {
        "Tarefa": {"type": "title", "title": {}},
        "Etapa": {
            "type": "status",
            "status": {
                "options": [
                    {"name": "Entrada", "color": "default"},
                    {"name": "Concluída", "color": "green"},
                ],
            },
        },
        "Esforço": {
            "type": "status",
            "status": {
                "options": [
                    {"name": "Minutos", "color": "blue"},
                    {"name": "Dias", "color": "orange"},
                ],
            },
        },
        "Prazo": {"type": "date", "date": {}},
        "Áreas da vida": {
            "type": "relation",
            "relation": {"database_id": AREAS_DB},
        },
    },
}


def pagina_area(id_, nome):
    return {
        "id": id_,
        "properties": {"Tarefa": {"type": "title", "title": [{"plain_text": nome}]}},
    }


@responses.activate
def test_opcoes_retorna_status_duracao_areas():
    simular_database(DB, SCHEMA_TAREFAS)
    simular_database(AREAS_DB)
    responses.add(
        responses.POST,
        url_das_linhas(AREAS_DB),
        json={
            "results": [pagina_area("a1", "Estudos"), pagina_area("a2", "Trabalho")],
            "has_more": False,
        },
        status=200,
    )
    opcoes = criar_tasklist().opcoes()
    assert opcoes["status"] == ["Entrada", "Concluída"]
    assert opcoes["duracao"] == ["Minutos", "Dias"]
    assert opcoes["areas"] == [
        {"id": "a1", "nome": "Estudos"},
        {"id": "a2", "nome": "Trabalho"},
    ]


# -- Listar com enriquecimento de áreas ------------------------------------


@responses.activate
def test_listar_enriquece_areas_nomes():
    responses.add(
        responses.POST,
        url_das_linhas(DB),
        json={
            "results": [pagina_tarefa("t1", "A", areas=["a1"])],
            "has_more": False,
        },
        status=200,
    )
    # Schema para descobrir o database de áreas
    simular_database(DB, SCHEMA_TAREFAS)
    # Consulta ao database de áreas
    simular_database(AREAS_DB)
    responses.add(
        responses.POST,
        url_das_linhas(AREAS_DB),
        json={"results": [pagina_area("a1", "Estudos")], "has_more": False},
        status=200,
    )
    tarefas = criar_tasklist().listar()
    assert tarefas[0].areas_nomes == ["Estudos"]


@responses.activate
def test_criar_enriquece_areas_nomes():
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/pages",
        json=pagina_tarefa("t1", "Nova", areas=["a1"]),
        status=200,
    )
    simular_database(DB, SCHEMA_TAREFAS)
    simular_database(AREAS_DB)
    responses.add(
        responses.POST,
        url_das_linhas(AREAS_DB),
        json={"results": [pagina_area("a1", "Estudos")], "has_more": False},
        status=200,
    )

    tarefa = criar_tasklist().criar("Nova", areas=["a1"])

    assert tarefa.areas_nomes == ["Estudos"]


@responses.activate
def test_editar_enriquece_areas_nomes():
    responses.add(
        responses.PATCH,
        f"{NOTION_BASE_URL}/pages/t1",
        json=pagina_tarefa("t1", "Editada", areas=["a1"]),
        status=200,
    )
    simular_database(DB, SCHEMA_TAREFAS)
    simular_database(AREAS_DB)
    responses.add(
        responses.POST,
        url_das_linhas(AREAS_DB),
        json={"results": [pagina_area("a1", "Estudos")], "has_more": False},
        status=200,
    )

    tarefa = criar_tasklist().editar("t1", nome="Editada", areas=["a1"])

    assert tarefa.areas_nomes == ["Estudos"]


# -- Áreas além da 25ª -------------------------------------------------------


class ClienteComAreasDemais:
    """Como a API: a página traz 25 áreas e ``has_more``; as 30 saem pela propriedade."""

    areas = [f"area-{i:02d}" for i in range(30)]

    def _pagina(self):
        pagina = pagina_tarefa("t1", "A", areas=self.areas[:25])
        pagina["properties"]["Áreas da vida"].update(id="%3AAr", has_more=True)
        return pagina

    def consultar_database(self, database_id, buscar_todos=False, filtro=None):
        if database_id == AREAS_DB:
            return [pagina_area(a, a.upper()) for a in self.areas]
        return [self._pagina()]

    def get_database(self, database_id):
        return SCHEMA_TAREFAS

    def atualizar_pagina(self, page_id, propriedades):
        return self._pagina()

    def ler_itens_de_propriedade(self, page_id, property_id):
        assert (page_id, property_id) == ("t1", "%3AAr")
        return [{"type": "relation", "relation": {"id": a}} for a in self.areas]


def test_listar_e_editar_devolvem_todas_as_areas():
    """O formulário do front regrava a lista que recebe: cortada, apagaria as demais."""

    tasklist = TaskList(ClienteComAreasDemais(), DB)

    (listada,) = tasklist.listar()

    assert listada.areas == ClienteComAreasDemais.areas
    assert listada.areas_nomes[-1] == "AREA-29"
    assert tasklist.editar("t1", nome="B").areas == ClienteComAreasDemais.areas
