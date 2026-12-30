"""Detecção das colunas de tarefa e o uso dela pela ``TaskList``."""

from __future__ import annotations

import pytest

from felixo_notion_mcp import NotionConnectionError, NotionHTTPError, TaskList
from felixo_notion_mcp.domain.colunas_de_tarefa import (
    coluna_de_prazo,
    coluna_de_status,
    coluna_de_titulo,
)

DB = "db_de_outra_pessoa"


def _schema(**tipos):
    """Schema a partir de ``Nome_da_coluna="tipo"``; os de opção ganham as opções de teste."""

    opcoes = {"options": [{"name": "A fazer"}, {"name": "Feito"}]}
    return {
        nome: {"type": tipo, tipo: opcoes if tipo in {"status", "select"} else {}}
        for nome, tipo in tipos.items()
    }


@pytest.mark.parametrize(
    ("colunas", "esperada"),
    [
        ({"Status": "status", "Prioridade": "select"}, "Status"),
        ({"Situação": "select", "Repositório": "select"}, "Situação"),
        # O tipo `status` vence o `select`, mesmo que o nome dele venha antes na ordem.
        ({"Etapa do funil": "select", "Status": "status"}, "Status"),
        # A palavra sozinha vence a que vem acompanhada.
        ({"Estado civil": "select", "Status": "select"}, "Status"),
        # Sem nome de status, só serve se for a única.
        ({"Andamento": "status", "Prioridade": "status", "Esforço": "status"}, "Andamento"),
        ({"Andamento": "status", "Aprovação": "status"}, None),
        # Um `select` qualquer nunca vira status.
        ({"Repositório": "select"}, None),
        # Sem coluna de status, o checkbox de concluída; "Incompleto" e "Perfeito" não são.
        ({"Feito": "checkbox", "Em andamento": "checkbox"}, "Feito"),
        ({"Done": "checkbox", "Status": "status"}, "Status"),
        ({"Incompleto": "checkbox", "Perfeito": "checkbox"}, None),
        ({}, None),
    ],
)
def test_coluna_de_status(colunas, esperada):
    assert coluna_de_status(_schema(**colunas)) == esperada


def test_a_coluna_de_duracao_nao_vira_status():
    assert coluna_de_status(_schema(Tamanho="status"), exceto="Tamanho") is None


@pytest.mark.parametrize(
    ("colunas", "esperada"),
    [
        ({"Data de entrega": "date", "Criada": "date"}, "Data de entrega"),
        ({"Due date": "date"}, "Due date"),
        ({"due_date": "date"}, "due_date"),
        # "Data" pode ser qualquer coisa, e texto não é data.
        ({"Data": "date", "Prazo": "rich_text"}, None),
    ],
)
def test_coluna_de_prazo(colunas, esperada):
    assert coluna_de_prazo(_schema(**colunas)) == esperada


def test_coluna_de_titulo():
    assert coluna_de_titulo(_schema(Nome="title", Status="status")) == "Nome"
    assert coluna_de_titulo({}) is None


class ClienteDoDatabase:
    """Como a API: responde 400 à coluna que não existe ou que é de outro tipo."""

    def __init__(self, propriedades, erro_no_schema=None):
        self.propriedades = propriedades
        self.erro_no_schema = erro_no_schema
        self.chamadas = []

    def _conferir(self, coluna, corpo):
        if self.propriedades.get(coluna, {}).get("type") not in corpo:
            raise NotionHTTPError(400, '{"code": "validation_error"}')

    def _pagina(self, gravadas):
        propriedades = {
            nome: {"type": info["type"], info["type"]: None}
            for nome, info in self.propriedades.items()
            if info["type"] != "title"
        }
        propriedades["Nome"] = {"type": "title", "title": [{"plain_text": "Ler"}]}
        for nome, valor in gravadas.items():
            propriedades[nome] = {"type": self.propriedades[nome]["type"], **valor}
        return {"id": "t1", "url": "u1", "properties": propriedades}

    def get_database(self, database_id):
        self.chamadas.append("schema")
        if self.erro_no_schema:
            raise self.erro_no_schema
        return {"id": database_id, "properties": self.propriedades}

    def consultar_database(self, database_id, buscar_todos=False, filtro=None):
        self.chamadas.append(filtro)
        for parte in (filtro or {}).get("and", [filtro] if filtro else []):
            self._conferir(parte["property"], parte)
        return [self._pagina({})]

    def _gravar(self, propriedades):
        self.chamadas.append(propriedades)
        for coluna, valor in propriedades.items():
            self._conferir(coluna, valor)
        return self._pagina(propriedades)

    def atualizar_pagina(self, page_id, propriedades):
        return self._gravar(propriedades)

    def criar_pagina(self, database_id, propriedades):
        return self._gravar(propriedades)


PADRAO = _schema(Nome="title", Etapa="status", Prazo="date", Status="select")
COM_SELECT = _schema(Nome="title", Status="select", Entrega="date", Repositorio="select")
COM_CHECKBOX = _schema(Nome="title", Feito="checkbox")


def test_colunas_padrao_vencem_e_nao_custam_uma_requisicao_a_mais():
    cliente = ClienteDoDatabase(PADRAO)
    tasklist = TaskList(cliente, DB)

    tasklist.listar(status="Feito")
    tasklist.editar("t1", status="Feito")

    assert cliente.chamadas == [
        {"property": "Etapa", "status": {"equals": "Feito"}},
        {"Etapa": {"status": {"name": "Feito"}}},
    ]


def test_listar_filtra_pela_coluna_detectada():
    cliente = ClienteDoDatabase(COM_SELECT)

    (tarefa,) = TaskList(cliente, DB).listar(status="Feito")

    assert tarefa.nome == "Ler"
    assert cliente.chamadas[1:] == [
        "schema",
        {"property": "Status", "select": {"equals": "Feito"}},
    ]


def test_listar_sem_filtro_le_as_colunas_detectadas_sem_pedir_o_schema():
    cliente = ClienteDoDatabase(COM_CHECKBOX)

    (tarefa,) = TaskList(cliente, DB).listar()

    assert tarefa.nome == "Ler"
    assert cliente.chamadas == [None]


def test_editar_grava_nas_colunas_detectadas():
    cliente = ClienteDoDatabase(COM_SELECT)

    tarefa = TaskList(cliente, DB).editar("t1", nome="Ler", status="Feito", prazo="2026-07-01")

    assert (tarefa.nome, tarefa.status, tarefa.prazo) == ("Ler", "Feito", "2026-07-01")
    assert set(cliente.chamadas[-1]) == {"Nome", "Status", "Entrega"}


def test_editar_nao_cria_opcao_nova_num_select():
    cliente = ClienteDoDatabase(COM_SELECT)

    with pytest.raises(ValueError, match="'Pronto' não é uma opção de 'Status'. Opções: A fazer"):
        TaskList(cliente, DB).atualizar_status("t1", "Pronto")

    assert cliente.chamadas[-1] == "schema"


def test_criar_usa_a_coluna_detectada_e_recusa_opcao_que_nao_existe():
    cliente = ClienteDoDatabase(COM_SELECT)
    tasklist = TaskList(cliente, DB)

    criada = tasklist.criar("Ler", status="Feito", prazo="2026-07-01")
    assert (criada.status, criada.prazo) == ("Feito", "2026-07-01")

    with pytest.raises(ValueError, match="'Entrada' não é uma opção de 'Status'. Opções: A fazer"):
        tasklist.criar("Ler", status="Entrada")
    assert cliente.chamadas[-1] == "schema"


def test_checkbox_de_concluida_vale_como_status():
    cliente = ClienteDoDatabase(COM_CHECKBOX)
    tasklist = TaskList(cliente, DB)

    assert tasklist.opcoes()["status"] == ["Não concluída", "Concluída"]
    assert tasklist.concluir("t1", "Concluída").status == "Concluída"
    assert cliente.chamadas[-1] == {"Feito": {"checkbox": True}}
    assert tasklist.atualizar_status("t1", "Não concluída").status == "Não concluída"
    tasklist.listar(status="Não concluída")
    assert cliente.chamadas[-1] == {"property": "Feito", "checkbox": {"equals": False}}
    with pytest.raises(ValueError, match="Opções: Não concluída, Concluída"):
        tasklist.listar(status="Feito")


def test_recusa_que_nao_e_por_causa_da_coluna_volta_como_veio():
    class ClienteQueRecusaAOpcao(ClienteDoDatabase):
        def _conferir(self, coluna, corpo):
            raise NotionHTTPError(400, "opção inválida")

    cliente = ClienteQueRecusaAOpcao(PADRAO)

    with pytest.raises(NotionHTTPError, match="opção inválida"):
        TaskList(cliente, DB).atualizar_status("t1", "Pronto")

    assert len(cliente.chamadas) == 2  # a recusada e o schema: não insiste no mesmo pedido


def test_schema_ilegivel_nao_esconde_a_recusa_original():
    cliente = ClienteDoDatabase(COM_SELECT, erro_no_schema=NotionConnectionError("sem rede"))

    with pytest.raises(NotionHTTPError, match="validation_error"):
        TaskList(cliente, DB).atualizar_status("t1", "Feito")
