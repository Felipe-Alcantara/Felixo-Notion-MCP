"""Relação com mais de 25 ligações: quem mostra, compara ou regrava precisa da lista inteira.

Medido na API real em 2026-10-26: ``GET /pages`` e a consulta devolvem 25 de 30 ligações, com
``has_more``; as demais só saem pelo endpoint da propriedade. O falso daqui imita isso.
"""

from __future__ import annotations

from typing import Any

import pytest

from felixo_notion_mcp.core.exceptions import NotionHTTPError
from felixo_notion_mcp.integrations.notion_client import completar_relacoes
from felixo_notion_mcp.services import conteudo
from felixo_notion_mcp.services.movimentacao import prever_movimento

LONGA = [f"tarefa-{i:02d}" for i in range(30)]
OUTRA_LONGA = [f"area-{i:02d}" for i in range(26)]
CURTA = ["projeto-1"]


class Notion:
    """Um database de uma linha, com duas relações longas e uma curta."""

    def __init__(self) -> None:
        self.relacoes = {"%3ALo": LONGA, "%3AOu": OUTRA_LONGA, "%3ACu": CURTA}
        self.lidas: list[tuple[str, str]] = []
        self.pagina = {
            "id": "linha",
            "properties": {
                "Tarefa": {"type": "title", "title": [{"plain_text": "Guarda-chuva"}]},
                "Subtarefas": self._relacao("%3ALo"),
                "Áreas": self._relacao("%3AOu"),
                "Projeto": self._relacao("%3ACu"),
            },
        }

    def _relacao(self, id_: str) -> dict[str, Any]:
        ids = self.relacoes[id_]
        return {
            "id": id_,
            "type": "relation",
            "relation": [{"id": i} for i in ids[:25]],
            "has_more": len(ids) > 25,
        }

    def obter_pagina(self, page_id: str) -> dict[str, Any]:
        return self.pagina

    def ler_blocos(self, block_id: str, **_: Any) -> list[dict[str, Any]]:
        return []

    def listar_data_sources(self, database_id: str) -> list[dict[str, Any]]:
        return [{"id": "fonte"}]

    def consultar_data_source(self, fonte_id: str, **_: Any) -> list[dict[str, Any]]:
        return [self.pagina]

    def ler_itens_de_propriedade(self, page_id: str, property_id: str) -> list[dict[str, Any]]:
        self.lidas.append((page_id, property_id))
        return [
            {"object": "property_item", "type": "relation", "relation": {"id": i}}
            for i in self.relacoes[property_id]
        ]


def test_conteudo_mostra_a_relacao_inteira_e_so_a_cortada_custa_leitura():
    cliente = Notion()

    lido = conteudo.ler_pagina_ou_database("linha", cliente=cliente)

    assert lido["propriedades"]["Subtarefas"] == LONGA
    assert lido["propriedades"]["Áreas"] == OUTRA_LONGA
    assert lido["propriedades"]["Projeto"] == CURTA
    assert cliente.lidas == [("linha", "%3ALo"), ("linha", "%3AOu")]


def test_conteudo_falha_se_o_resto_da_relacao_nao_puder_ser_lido():
    """Engolir o erro devolveria a página sem propriedade nenhuma, ou a lista cortada."""

    cliente = Notion()

    def falhar(page_id: str, property_id: str) -> list[dict[str, Any]]:
        raise NotionHTTPError(500, '{"message":"falha simulada"}')

    cliente.ler_itens_de_propriedade = falhar  # type: ignore[method-assign]

    with pytest.raises(NotionHTTPError):
        conteudo.ler_pagina_ou_database("linha", cliente=cliente)


def test_linhas_com_propriedades_traz_a_relacao_inteira():
    (linha,) = conteudo.listar_linhas("db", propriedades=True, cliente=Notion())

    assert linha["propriedades"]["Subtarefas"] == LONGA


def test_linhas_sem_propriedades_nao_gasta_leitura():
    cliente = Notion()

    conteudo.listar_linhas("db", cliente=cliente)

    assert cliente.lidas == []


def test_previsao_de_movimento_lista_todas_as_ligacoes_que_se_perdem():
    previsao = prever_movimento("linha", "pagina-destino", cliente=Notion())

    perdidas = {coluna.nome: coluna.valor for coluna in previsao.perdidas}
    assert perdidas["Subtarefas"] == LONGA


def test_completar_so_as_colunas_pedidas_sem_mudar_a_pagina_recebida():
    cliente = Notion()

    completa = completar_relacoes(cliente, cliente.pagina, {"Subtarefas"})

    assert [r["id"] for r in completa["properties"]["Subtarefas"]["relation"]] == LONGA
    assert completa["properties"]["Subtarefas"]["has_more"] is False
    assert cliente.lidas == [("linha", "%3ALo")]
    assert len(completa["properties"]["Áreas"]["relation"]) == 25
    assert len(cliente.pagina["properties"]["Subtarefas"]["relation"]) == 25


@pytest.mark.parametrize("pagina", [{}, {"properties": None}, {"properties": {"X": None}}])
def test_completar_devolve_a_pagina_sem_relacao_como_veio(pagina):
    assert completar_relacoes(Notion(), pagina) is pagina
