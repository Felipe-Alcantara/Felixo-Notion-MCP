"""Ligar duas linhas por uma relação sem deixar a volta faltando.

Uma relação ``single_property`` do Notion parece bidirecional na interface, mas
pela API grava só o lado escrito. Uma malha de tarefas ligadas escrita de um
lado só fica pela metade — e o buraco só aparece quando alguém abre a página do
outro lado e não acha o caminho de volta.
"""

from __future__ import annotations

from typing import Any

import pytest

from felixo_notion_mcp.services.relacoes import RelacaoNaoConfirmadaError, relacionar

DATABASE = "30296e2d-cd39-4cf3-8bbd-3fb2f53c0195"
OUTRO_DATABASE = "38e91f95-497e-818b-ab08-ff19918d6c7c"


class ClienteFalso:
    """Duas linhas do mesmo database, com uma coluna de relação configurável."""

    def __init__(
        self,
        *,
        tipo: str = "single_property",
        alvo: str = DATABASE,
        ligados: dict[str, list[str]] | None = None,
        coluna: str = "Relacionadas",
    ) -> None:
        self.tipo = tipo
        self.alvo = alvo
        self.coluna = coluna
        self.ligados = ligados or {}
        self.patches: list[tuple[str, dict[str, Any]]] = []

    def obter_pagina(self, page_id: str) -> dict[str, Any]:
        relacao = [{"id": item} for item in self.ligados.get(page_id, [])]
        return {
            "id": page_id,
            "parent": {"type": "database_id", "database_id": DATABASE},
            "properties": {
                self.coluna: {"type": "relation", "relation": relacao},
                "Nome": {"type": "title", "title": []},
            },
        }

    def get_database(self, database_id: str) -> dict[str, Any]:
        return {
            "id": DATABASE,
            "properties": {
                self.coluna: {
                    "type": "relation",
                    "relation": {"database_id": self.alvo, "type": self.tipo},
                }
            },
        }

    def atualizar_pagina(self, page_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        self.patches.append((page_id, payload))
        ids = [item["id"] for item in payload[self.coluna]["relation"]]
        self.ligados[page_id] = ids
        return {"id": page_id}


def test_relacao_de_mao_unica_escreve_as_duas_pontas():
    cliente = ClienteFalso()

    resultado = relacionar("pagina-a", "pagina-b", "Relacionadas", cliente=cliente)

    assert [page_id for page_id, _ in cliente.patches] == ["pagina-a", "pagina-b"]
    assert cliente.ligados["pagina-a"] == ["pagina-b"]
    assert cliente.ligados["pagina-b"] == ["pagina-a"]
    assert resultado["paginas_escritas"] == ["pagina-a", "pagina-b"]
    assert resultado["bidirecional"] is False


def test_relacao_bidirecional_escreve_so_um_lado():
    """Em dual_property o Notion espelha sozinho — escrever a volta é redundante."""

    cliente = ClienteFalso(tipo="dual_property", alvo=OUTRO_DATABASE)

    resultado = relacionar("pagina-a", "pagina-b", "Relacionadas", cliente=cliente)

    assert [page_id for page_id, _ in cliente.patches] == ["pagina-a"]
    assert resultado["bidirecional"] is True


def test_mao_unica_entre_databases_diferentes_nao_inventa_volta():
    """Não existe coluna de volta no outro database: escrever daria erro."""

    cliente = ClienteFalso(tipo="single_property", alvo=OUTRO_DATABASE)

    resultado = relacionar("pagina-a", "pagina-b", "Relacionadas", cliente=cliente)

    assert [page_id for page_id, _ in cliente.patches] == ["pagina-a"]
    assert resultado["paginas_escritas"] == ["pagina-a"]


def test_operacao_e_idempotente():
    """Rodar de novo não duplica a ligação nem gasta requisição."""

    cliente = ClienteFalso()
    relacionar("pagina-a", "pagina-b", "Relacionadas", cliente=cliente)
    cliente.patches.clear()

    resultado = relacionar("pagina-a", "pagina-b", "Relacionadas", cliente=cliente)

    assert cliente.patches == []
    assert resultado["paginas_ja_no_estado"] == ["pagina-a", "pagina-b"]
    assert cliente.ligados["pagina-a"] == ["pagina-b"]


def test_ligacao_nova_preserva_as_que_ja_existiam():
    cliente = ClienteFalso(ligados={"pagina-a": ["antiga"]})

    relacionar("pagina-a", "pagina-b", "Relacionadas", cliente=cliente)

    assert cliente.ligados["pagina-a"] == ["antiga", "pagina-b"]


def test_desfazer_remove_das_duas_pontas():
    cliente = ClienteFalso()
    relacionar("pagina-a", "pagina-b", "Relacionadas", cliente=cliente)

    resultado = relacionar(
        "pagina-a", "pagina-b", "Relacionadas", desfazer=True, cliente=cliente
    )

    assert cliente.ligados["pagina-a"] == []
    assert cliente.ligados["pagina-b"] == []
    assert resultado["acao"] == "desfeita"


def test_desfazer_o_que_nao_existe_nao_escreve():
    cliente = ClienteFalso()

    resultado = relacionar(
        "pagina-a", "pagina-b", "Relacionadas", desfazer=True, cliente=cliente
    )

    assert cliente.patches == []
    assert resultado["paginas_escritas"] == []


def test_id_com_e_sem_hifen_conta_como_a_mesma_pagina():
    """A API aceita as duas formas; comparar cru duplicaria a ligação."""

    com_hifen = "3bf91f95-497e-81c3-a67e-da4f60abaab9"
    sem_hifen = "3bf91f9549 7e81c3a67eda4f60abaab9".replace(" ", "")
    cliente = ClienteFalso(ligados={"pagina-a": [com_hifen]})

    resultado = relacionar("pagina-a", sem_hifen, "Relacionadas", cliente=cliente)

    assert "pagina-a" in resultado["paginas_ja_no_estado"]
    assert cliente.ligados["pagina-a"] == [com_hifen]


def test_coluna_inexistente_lista_as_relacoes_disponiveis():
    cliente = ClienteFalso()

    with pytest.raises(ValueError, match="Relacionadas"):
        relacionar("pagina-a", "pagina-b", "Não existe", cliente=cliente)


def test_coluna_que_nao_e_relacao_aponta_o_comando_certo():
    cliente = ClienteFalso()

    with pytest.raises(ValueError, match="editar-linha"):
        relacionar("pagina-a", "pagina-b", "Nome", cliente=cliente)


# -- relações com mais de 25 páginas --------------------------------------------------


class RelacaoGrande(ClienteFalso):
    """Como a API: ``GET /pages`` devolve 25 referências e ``has_more``."""

    def __init__(self, total: int, **kwargs: Any) -> None:
        super().__init__(tipo="dual_property", alvo=OUTRO_DATABASE, **kwargs)
        self.ligados["pagina-a"] = [f"b{i:02d}" for i in range(total)]
        self.leituras_de_propriedade = 0

    def obter_pagina(self, page_id: str) -> dict[str, Any]:
        pagina = super().obter_pagina(page_id)
        prop = pagina["properties"][self.coluna]
        prop["id"] = "%3ARel"
        prop["has_more"] = len(prop["relation"]) > 25
        prop["relation"] = prop["relation"][:25]
        return pagina

    def ler_itens_de_propriedade(self, page_id: str, property_id: str) -> list[dict[str, Any]]:
        assert property_id == "%3ARel"
        self.leituras_de_propriedade += 1
        return [
            {"object": "property_item", "type": "relation", "relation": {"id": item}}
            for item in self.ligados.get(page_id, [])
        ]


def test_ligar_com_mais_de_25_nao_apaga_as_excedentes():
    """Medido: 26 ligadas + 1 nova gravava 26, e a 26ª sumia."""

    cliente = RelacaoGrande(40)

    relacionar("pagina-a", "nova", "Relacionadas", cliente=cliente)

    assert len(cliente.ligados["pagina-a"]) == 41
    assert cliente.ligados["pagina-a"][-1] == "nova"


def test_desfazer_com_mais_de_25_remove_so_o_alvo():
    cliente = RelacaoGrande(40)

    relacionar("pagina-a", "b00", "Relacionadas", desfazer=True, cliente=cliente)

    assert len(cliente.ligados["pagina-a"]) == 39
    assert "b00" not in cliente.ligados["pagina-a"]


def test_alvo_ja_ligado_depois_da_25a_posicao_nao_gera_escrita():
    cliente = RelacaoGrande(40)

    resultado = relacionar("pagina-a", "b30", "Relacionadas", cliente=cliente)

    assert cliente.patches == []
    assert resultado["paginas_ja_no_estado"] == ["pagina-a"]


def test_desfazer_alvo_depois_da_25a_posicao_remove_de_fato():
    cliente = RelacaoGrande(40)

    resultado = relacionar("pagina-a", "b30", "Relacionadas", desfazer=True, cliente=cliente)

    assert resultado["paginas_escritas"] == ["pagina-a"]
    assert "b30" not in cliente.ligados["pagina-a"]


def test_relacao_ate_25_nao_faz_leitura_extra():
    cliente = RelacaoGrande(3)

    relacionar("pagina-a", "nova", "Relacionadas", cliente=cliente)

    assert cliente.leituras_de_propriedade == 0


def test_relacao_que_passaria_de_100_e_recusada_antes_do_patch():
    from felixo_notion_mcp.core.exceptions import NotionSyncError
    from felixo_notion_mcp.services.relacoes import RelacaoGrandeDemaisError

    cliente = RelacaoGrande(100)

    with pytest.raises(RelacaoGrandeDemaisError) as erro:
        relacionar("pagina-a", "nova", "Relacionadas", cliente=cliente)

    assert cliente.patches == []
    assert isinstance(erro.value, NotionSyncError) and isinstance(erro.value, ValueError)
    assert erro.value.tamanho == 101


# -- a guarda-chuva como alvo: as duas pontas -----------------------------------------------


class GuardaChuva(ClienteFalso):
    """Relação ``single_property`` auto-referente (a das tasks): sem espelho, as duas pontas
    são gravadas. Qualquer página com mais de 25 ligações vem cortada, como na API."""

    def __init__(self, **ligados: list[str]) -> None:
        super().__init__(ligados={k.replace("_", "-"): v for k, v in ligados.items()})
        self.leituras_de_propriedade = 0

    def obter_pagina(self, page_id: str) -> dict[str, Any]:
        pagina = super().obter_pagina(page_id)
        prop = pagina["properties"][self.coluna]
        prop["id"] = "%3ARel"
        prop["has_more"] = len(prop["relation"]) > 25
        prop["relation"] = prop["relation"][:25]
        return pagina

    def ler_itens_de_propriedade(self, page_id: str, property_id: str) -> list[dict[str, Any]]:
        assert property_id == "%3ARel"
        self.leituras_de_propriedade += 1
        return [
            {"object": "property_item", "type": "relation", "relation": {"id": item}}
            for item in self.ligados.get(page_id, [])
        ]


class OutraSessaoGravaPorCima(GuardaChuva):
    """Outra sessão, que leu a mesma lista antes, regrava ``pagina-b`` logo depois."""

    def __init__(self, por_cima: list[str], **ligados: list[str]) -> None:
        super().__init__(**ligados)
        self.por_cima = por_cima

    def atualizar_pagina(self, page_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        resposta = super().atualizar_pagina(page_id, payload)
        if page_id == "pagina-b":
            self.ligados[page_id] = list(self.por_cima)
        return resposta


def _filhas(total: int) -> list[str]:
    return [f"f{i:02d}" for i in range(total)]


def test_ligar_na_guarda_chuva_como_alvo_preserva_as_excedentes_nas_duas_pontas():
    """O cenário da task: ``relacionar <nova> <guarda-chuva>``, com 40 ligações no alvo."""

    cliente = GuardaChuva(pagina_b=_filhas(40))

    resultado = relacionar("nova", "pagina-b", "Relacionadas", cliente=cliente)

    assert cliente.ligados["pagina-b"] == [*_filhas(40), "nova"]
    assert cliente.ligados["nova"] == ["pagina-b"]
    assert resultado["paginas_escritas"] == ["nova", "pagina-b"]


def test_desfazer_na_guarda_chuva_alem_da_25a_remove_so_o_alvo_nas_duas_pontas():
    filhas = _filhas(40)
    cliente = GuardaChuva(pagina_b=filhas, f35=["pagina-b"])

    relacionar("f35", "pagina-b", "Relacionadas", desfazer=True, cliente=cliente)

    assert cliente.ligados["pagina-b"] == [f for f in filhas if f != "f35"]
    assert cliente.ligados["f35"] == []


def test_ligar_com_as_duas_pontas_acima_de_25_nao_perde_nenhuma():
    cliente = GuardaChuva(pagina_a=_filhas(30), pagina_b=[f"g{i:02d}" for i in range(40)])

    relacionar("pagina-a", "pagina-b", "Relacionadas", cliente=cliente)

    assert cliente.ligados["pagina-a"] == [*_filhas(30), "pagina-b"]
    assert cliente.ligados["pagina-b"] == [*(f"g{i:02d}" for i in range(40)), "pagina-a"]


def test_alvo_ja_ligado_alem_da_25a_na_guarda_chuva_nao_escreve_nada():
    cliente = GuardaChuva(pagina_b=[*_filhas(40), "nova"], nova=["pagina-b"])

    resultado = relacionar("nova", "pagina-b", "Relacionadas", cliente=cliente)

    assert cliente.patches == []
    assert resultado["paginas_ja_no_estado"] == ["nova", "pagina-b"]


def test_ligacao_apagada_por_outra_sessao_falha_em_vez_de_dizer_sucesso():
    """Sem a releitura, o comando dizia que ligou e a guarda-chuva ficava sem a tarefa."""

    cliente = OutraSessaoGravaPorCima([*_filhas(30), "de-outra"], pagina_b=_filhas(30))

    with pytest.raises(RelacaoNaoConfirmadaError, match="pagina-b.*faltam nova") as erro:
        relacionar("nova", "pagina-b", "Relacionadas", cliente=cliente)

    assert erro.value.faltando == ["nova"]
    assert erro.value.sobrando == []


def test_desfazer_revertido_por_outra_sessao_falha():
    cliente = OutraSessaoGravaPorCima(_filhas(30), pagina_b=_filhas(30), f28=["pagina-b"])

    with pytest.raises(RelacaoNaoConfirmadaError, match="continua ligada a f28") as erro:
        relacionar("f28", "pagina-b", "Relacionadas", desfazer=True, cliente=cliente)

    assert erro.value.faltando == []
    assert erro.value.sobrando == ["f28"]
