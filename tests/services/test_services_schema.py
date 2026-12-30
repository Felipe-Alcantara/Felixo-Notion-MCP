from __future__ import annotations

import pytest

from felixo_notion_mcp.services import schema as svc


class ClienteFake:
    """NotionClient mínimo: um database com uma fonte."""

    def __init__(self, propriedades: dict):
        self._propriedades = dict(propriedades)
        self.atualizacoes_data_source: list[tuple[str, dict]] = []

    def resolver_data_source(self, database_id):
        return "ds1"

    def get_data_source(self, data_source_id):
        return {"properties": self._propriedades}

    def atualizar_data_source(self, data_source_id, *, propriedades):
        self.atualizacoes_data_source.append((data_source_id, propriedades))
        self._propriedades.update(propriedades)


def test_garantir_coluna_adiciona_quando_falta_via_data_source():
    cliente = ClienteFake({"Nome": {"type": "title", "title": {}}})

    criada = svc.garantir_coluna(
        "db1", "Idioma", {"select": {}}, cliente=cliente
    )

    assert criada is True
    assert cliente.atualizacoes_data_source == [("ds1", {"Idioma": {"select": {}}})]


def test_garantir_coluna_nao_mexe_quando_ja_existe():
    cliente = ClienteFake(
        {"Nome": {"type": "title", "title": {}}, "Idioma": {"type": "select", "select": {}}}
    )

    criada = svc.garantir_coluna(
        "db1", "Idioma", {"select": {}}, cliente=cliente
    )

    assert criada is False
    assert cliente.atualizacoes_data_source == []


def test_garantir_coluna_rejeita_nome_vazio():
    cliente = ClienteFake({})
    with pytest.raises(ValueError):
        svc.garantir_coluna("db1", "", {"select": {}}, cliente=cliente)


def test_renomear_coluna_via_data_source():
    cliente = ClienteFake(
        {"Nome": {"type": "title", "title": {}}, "Related to X": {"type": "relation"}}
    )

    svc.renomear_coluna("db1", "Related to X", "Bloqueia", cliente=cliente)

    assert cliente.atualizacoes_data_source == [
        ("ds1", {"Related to X": {"name": "Bloqueia"}})
    ]


def test_renomear_coluna_rejeita_coluna_inexistente():
    cliente = ClienteFake({"Nome": {"type": "title", "title": {}}})
    with pytest.raises(ValueError):
        svc.renomear_coluna("db1", "Não existe", "Novo nome", cliente=cliente)


def test_renomear_coluna_rejeita_colisao_de_nome():
    cliente = ClienteFake(
        {"Nome": {"type": "title", "title": {}}, "Idioma": {"type": "select"}}
    )
    with pytest.raises(ValueError):
        svc.renomear_coluna("db1", "Nome", "Idioma", cliente=cliente)


def test_renomear_coluna_rejeita_argumentos_vazios():
    cliente = ClienteFake({"Nome": {"type": "title", "title": {}}})
    with pytest.raises(ValueError):
        svc.renomear_coluna("db1", "", "Novo nome", cliente=cliente)
    with pytest.raises(ValueError):
        svc.renomear_coluna("db1", "Nome", "", cliente=cliente)


# -- remover_coluna ----------------------------------------------------------------


def test_remover_coluna_manda_null_para_o_data_source():
    cliente = ClienteFake(
        {"Nome": {"type": "title", "title": {}}, "Tema/Pilar": {"type": "multi_select"}}
    )

    resultado = svc.remover_coluna("db1", "Tema/Pilar", cliente=cliente)

    assert resultado == {"database_id": "db1", "coluna": "Tema/Pilar", "tipo": "multi_select"}
    assert cliente.atualizacoes_data_source == [("ds1", {"Tema/Pilar": None})]


@pytest.mark.parametrize(
    "coluna,mensagem", [("Nome", "título"), ("Inexistente", "Disponíveis: Nome")]
)
def test_remover_coluna_recusa_titulo_e_inexistente_sem_escrever(coluna, mensagem):
    cliente = ClienteFake({"Nome": {"type": "title"}})

    with pytest.raises(ValueError, match=mensagem):
        svc.remover_coluna("db1", coluna, cliente=cliente)

    assert cliente.atualizacoes_data_source == []
