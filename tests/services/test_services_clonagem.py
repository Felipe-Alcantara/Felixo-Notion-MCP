"""Testes do caso de uso de clonagem de databases (``services.clonagem``).

A clonagem encadeia várias chamadas (criar database, ler/atualizar data source,
copiar linhas). Em vez de mockar todo o HTTP, injeta-se um cliente falso que
grava as chamadas — assim os testes afirmam o comportamento difícil descoberto
em uso: auto-relação reapontada para o clone, relação externa preservada,
opções de ``status`` recriadas, e cópia de linhas ignorando campos automáticos.
"""

from __future__ import annotations

import pytest

from felixo_notion_mcp.core.exceptions import ClonagemIncompletaError, NotionConnectionError
from felixo_notion_mcp.services import clonagem as svc
from felixo_notion_mcp.services.relacoes import RelacaoGrandeDemaisError

ORIGEM_DB = "db_origem"
ORIGEM_FONTE = "fonte_origem"
CLONE_DB = "db_clone"
CLONE_FONTE = "fonte_clone"
AREAS_FONTE = "fonte_areas"
PAGINA_PAI = "pagina_pai"

# Schema da origem cobrindo os casos: title, status, select, auto-relação
# (aponta para a própria fonte), relação externa (Áreas) e campo automático.
SCHEMA_ORIGEM = {
    "Tarefa": {"type": "title", "title": {}},
    "Esforço": {
        "type": "status",
        "status": {"options": [{"name": "Dias"}, {"name": "Minutos"}]},
    },
    "Prioridade": {"type": "select", "select": {"options": [{"name": "Alta"}]}},
    "Subtarefas": {
        "type": "relation",
        "relation": {"data_source_id": ORIGEM_FONTE, "single_property": {}},
    },
    "Áreas da vida": {
        "type": "relation",
        "relation": {"data_source_id": AREAS_FONTE, "single_property": {}},
    },
    "Criado em": {"type": "created_time", "created_time": {}},
}


class FakeClient:
    """Cliente falso que grava as chamadas relevantes da clonagem."""

    def __init__(self, linhas: list[dict] | None = None) -> None:
        self.linhas = linhas or []
        self.schema_aplicado: dict | None = None
        self.paginas_criadas: list[dict] = []
        self.titulo_criado: str | None = None
        self.pagina_destino: str | None = None
        self.pai_do_database: dict = {"type": "page_id", "page_id": PAGINA_PAI}

    def listar_data_sources(self, database_id):
        if database_id == ORIGEM_DB:
            return [{"id": ORIGEM_FONTE, "name": "Tarefas"}]
        if database_id == CLONE_DB:
            return [{"id": CLONE_FONTE, "name": "Tarefas (cópia)"}]
        return []

    def get_data_source(self, data_source_id):
        if data_source_id == ORIGEM_FONTE:
            return {
                "properties": SCHEMA_ORIGEM,
                "parent": {"type": "database_id", "database_id": ORIGEM_DB},
                "database_parent": self.pai_do_database,
            }
        return {"properties": {}}

    def criar_database(self, pagina_id, titulo, propriedades):
        self.pagina_destino = pagina_id
        self.titulo_criado = titulo
        return {"id": CLONE_DB}

    def atualizar_data_source(self, data_source_id, *, propriedades):
        self.schema_aplicado = propriedades
        return {"properties": propriedades}

    def consultar_data_source(self, data_source_id, page_size=100, buscar_todos=False, filtro=None):
        return self.linhas if data_source_id == ORIGEM_FONTE else []

    def criar_pagina_em_fonte(self, data_source_id, propriedades):
        self.paginas_criadas.append({"fonte": data_source_id, "props": propriedades})
        return {"id": f"nova_{len(self.paginas_criadas)}"}


def test_clona_schema_sem_title_e_com_titulo_padrao():
    cli = FakeClient()
    resultado = svc.clonar_database(ORIGEM_DB, cliente=cli)

    assert resultado["id"] == CLONE_DB
    assert resultado["data_source_id"] == CLONE_FONTE
    assert cli.titulo_criado == "Tarefas (cópia)"
    # title não é recriado (o database já nasce com ele).
    assert "Tarefa" not in cli.schema_aplicado
    # demais propriedades entram.
    assert set(cli.schema_aplicado) == {
        "Esforço",
        "Prioridade",
        "Subtarefas",
        "Áreas da vida",
        "Criado em",
    }


def test_status_recria_opcoes():
    cli = FakeClient()
    svc.clonar_database(ORIGEM_DB, cliente=cli)
    esforco = cli.schema_aplicado["Esforço"]
    assert esforco == {"status": {"options": [{"name": "Dias"}, {"name": "Minutos"}]}}


def test_auto_relacao_aponta_para_o_clone():
    cli = FakeClient()
    svc.clonar_database(ORIGEM_DB, cliente=cli)
    # 'Subtarefas' apontava para a própria fonte de origem -> deve apontar para
    # a fonte do clone, não de volta para a origem.
    rel = cli.schema_aplicado["Subtarefas"]["relation"]
    assert rel["data_source_id"] == CLONE_FONTE


def test_relacao_externa_e_preservada():
    cli = FakeClient()
    svc.clonar_database(ORIGEM_DB, cliente=cli)
    # 'Áreas da vida' aponta para outro database -> preserva o mesmo alvo.
    rel = cli.schema_aplicado["Áreas da vida"]["relation"]
    assert rel["data_source_id"] == AREAS_FONTE


def test_relacoes_como_texto_viram_rich_text():
    cli = FakeClient()
    svc.clonar_database(ORIGEM_DB, relacoes="texto", cliente=cli)
    assert cli.schema_aplicado["Subtarefas"] == {"rich_text": {}}
    assert cli.schema_aplicado["Áreas da vida"] == {"rich_text": {}}


def test_relacoes_invalido_levanta():
    with pytest.raises(ValueError):
        svc.clonar_database(ORIGEM_DB, relacoes="qualquer", cliente=FakeClient())


def test_sem_linhas_nao_copia():
    cli = FakeClient(linhas=[{"properties": {}}])
    resultado = svc.clonar_database(ORIGEM_DB, cliente=cli)
    assert resultado["linhas_copiadas"] == 0
    assert cli.paginas_criadas == []


def test_com_linhas_copia_valores_e_ignora_automaticos():
    linha = {
        "id": "linha1",
        "properties": {
            "Tarefa": {"type": "title", "title": [{"plain_text": "Fazer X"}]},
            "Esforço": {"type": "status", "status": {"name": "Dias"}},
            "Áreas da vida": {"type": "relation", "relation": [{"id": "area1"}]},
            "Criado em": {"type": "created_time", "created_time": "2026-01-01"},
        }
    }
    cli = FakeClient(linhas=[linha])
    resultado = svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)

    assert resultado["linhas_copiadas"] == 1
    props = cli.paginas_criadas[0]["props"]
    # title e status copiam; relação externa é preservada.
    assert props["Tarefa"] == {"title": [{"type": "text", "text": {"content": "Fazer X"}}]}
    assert props["Esforço"] == {"status": {"name": "Dias"}}
    assert props["Áreas da vida"] == {"relation": [{"id": "area1"}]}
    # campo automático não é copiado.
    assert "Criado em" not in props


def test_com_linhas_texto_ignora_relacao():
    linha = {
        "id": "linha1",
        "properties": {
            "Tarefa": {"type": "title", "title": [{"plain_text": "Y"}]},
            "Áreas da vida": {"type": "relation", "relation": [{"id": "area1"}]},
        }
    }
    cli = FakeClient(linhas=[linha])
    svc.clonar_database(ORIGEM_DB, com_linhas=True, relacoes="texto", cliente=cli)
    props = cli.paginas_criadas[0]["props"]
    assert "Áreas da vida" not in props
    assert "Tarefa" in props


def test_titulo_e_pagina_destino_customizados():
    cli = FakeClient()
    svc.clonar_database(
        ORIGEM_DB, titulo="Meu Clone", pagina_destino="outra_pagina", cliente=cli
    )
    assert cli.titulo_criado == "Meu Clone"
    assert cli.pagina_destino == "outra_pagina"


def test_pagina_destino_padrao_e_a_pai_da_origem():
    cli = FakeClient()
    svc.clonar_database(ORIGEM_DB, cliente=cli)
    assert cli.pagina_destino == PAGINA_PAI


def test_database_dentro_de_coluna_e_clonado_na_pagina_que_a_contem():
    pais = {
        "coluna": {"type": "block_id", "block_id": "colunas"},
        "colunas": {"type": "page_id", "page_id": PAGINA_PAI},
    }

    class DentroDeColuna(FakeClient):
        def obter_bloco(self, block_id):
            return {"id": block_id, "parent": pais[block_id]}

    cli = DentroDeColuna()
    cli.pai_do_database = {"type": "block_id", "block_id": "coluna"}
    svc.clonar_database(ORIGEM_DB, cliente=cli)
    assert cli.pagina_destino == PAGINA_PAI


def test_database_na_raiz_do_workspace_pede_a_pagina_de_destino():
    cli = FakeClient()
    cli.pai_do_database = {"type": "workspace", "workspace": True}
    with pytest.raises(ValueError, match="pagina_destino"):
        svc.clonar_database(ORIGEM_DB, cliente=cli)
    assert cli.pagina_destino is None


def test_origem_sem_data_source_levanta():
    class SemFonte(FakeClient):
        def listar_data_sources(self, database_id):
            return []

    with pytest.raises(ValueError, match="sem data source"):
        svc.clonar_database(ORIGEM_DB, cliente=SemFonte())


def test_origem_com_multiplas_fontes_levanta():
    class MultiFonte(FakeClient):
        def listar_data_sources(self, database_id):
            return [{"id": "a"}, {"id": "b"}]

    with pytest.raises(ValueError, match="múltiplos data sources"):
        svc.clonar_database(ORIGEM_DB, cliente=MultiFonte())


def test_com_linhas_copia_a_relacao_inteira_quando_a_consulta_a_corta_em_25():
    """Medido na API real: a consulta devolve 25 de 30 ligações com ``has_more``, e a cópia
    levava só as 25."""

    areas = [f"area{i:02d}" for i in range(30)]
    linha = {
        "id": "linha1",
        "properties": {
            "Tarefa": {"type": "title", "title": [{"plain_text": "Fazer X"}]},
            "Áreas da vida": {
                "id": "%3AAr",
                "type": "relation",
                "relation": [{"id": a} for a in areas[:25]],
                "has_more": True,
            },
        },
    }

    class ClienteComRelacaoLonga(FakeClient):
        lidos: list[tuple[str, str]] = []

        def ler_itens_de_propriedade(self, page_id, property_id):
            self.lidos.append((page_id, property_id))
            return [
                {"object": "property_item", "type": "relation", "relation": {"id": a}}
                for a in areas
            ]

    cli = ClienteComRelacaoLonga(linhas=[linha])
    svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)

    assert cli.lidos == [("linha1", "%3AAr")]
    assert cli.paginas_criadas[0]["props"]["Áreas da vida"] == {
        "relation": [{"id": a} for a in areas]
    }


def test_relacao_ate_25_na_clonagem_nao_faz_leitura_extra():
    linha = {
        "id": "linha1",
        "properties": {
            "Tarefa": {"type": "title", "title": [{"plain_text": "Y"}]},
            "Áreas da vida": {"id": "%3AAr", "type": "relation", "relation": [{"id": "a1"}]},
        },
    }
    cli = FakeClient(linhas=[linha])  # sem ler_itens_de_propriedade: chamar levantaria erro

    svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)

    assert cli.paginas_criadas[0]["props"]["Áreas da vida"] == {"relation": [{"id": "a1"}]}


# -- Ligações entre as linhas do próprio database -------------------------------


def _auto_relacao(espelho: str | None = None) -> dict:
    tipo = "dual_property" if espelho else "single_property"
    config = {"synced_property_name": espelho} if espelho else {}
    return {
        "type": "relation",
        "relation": {"data_source_id": ORIGEM_FONTE, "type": tipo, tipo: config},
    }


SCHEMA_SIMPLES = {"Tarefa": {"type": "title", "title": {}}, "Relacionadas": _auto_relacao()}
SCHEMA_DUPLO = {
    "Tarefa": {"type": "title", "title": {}},
    "Bloqueia": _auto_relacao("Bloqueada por"),
    "Bloqueada por": _auto_relacao("Bloqueia"),
}


def _linha(id_: str, ligacoes: dict[str, list[str]] | None = None, titulo: str | None = None):
    texto = id_ if titulo is None else titulo
    propriedades: dict = {
        "Tarefa": {"type": "title", "title": [{"plain_text": texto}] if texto else []}
    }
    for coluna, ids in (ligacoes or {}).items():
        propriedades[coluna] = {
            "id": coluna,
            "type": "relation",
            "relation": [{"id": i} for i in ids],
        }
    return {"id": id_, "properties": propriedades}


class NotionFalso:
    """Guarda os clones como o Notion: descarta em silêncio a ligação para uma página de
    outra tabela, cria a coluna espelho com nome genérico e a preenche sozinho."""

    def __init__(self, schema: dict, linhas: list[dict]) -> None:
        self.schema = schema
        self.linhas = linhas
        self.clones: dict[str, dict[str, dict]] = {}  # database -> página -> coluna -> valor
        self.criados = 0
        self.espelhos: dict[str, str] = {}
        self.gravacoes: list[tuple[str, dict]] = []
        # método -> resultado de cada chamada: None passa, uma exceção é levantada.
        self.falhas: dict[str, list[Exception | None]] = {}

    def _falhar(self, metodo: str) -> None:
        erro = self.falhas[metodo].pop(0) if self.falhas.get(metodo) else None
        if erro:
            raise erro

    def listar_data_sources(self, database_id):
        fonte = ORIGEM_FONTE if database_id == ORIGEM_DB else database_id
        return [{"id": fonte, "name": "Tarefas"}]

    def get_data_source(self, data_source_id):
        assert data_source_id == ORIGEM_FONTE
        return {
            "properties": self.schema,
            "parent": {"type": "database_id", "database_id": ORIGEM_DB},
            "database_parent": {"type": "page_id", "page_id": PAGINA_PAI},
        }

    def criar_database(self, pagina_id, titulo, propriedades):
        self.criados += 1
        clone = f"clone{self.criados}"
        self.clones[clone] = {}
        return {"id": clone}

    def atualizar_data_source(self, data_source_id, *, propriedades):
        self._falhar("atualizar_data_source")
        for nome, definicao in propriedades.items():
            if "name" in definicao:
                coluna = next(c for c, espelho in self.espelhos.items() if espelho == nome)
                self.espelhos[coluna] = definicao["name"]
            elif "dual_property" in definicao.get("relation", {}):
                self.espelhos[nome] = f"Related to Tarefas ({nome})"
        return {
            "properties": {
                coluna: {"relation": {"dual_property": {"synced_property_name": espelho}}}
                for coluna, espelho in self.espelhos.items()
            }
        }

    def consultar_data_source(self, data_source_id, page_size=100, buscar_todos=False, filtro=None):
        return self.linhas

    def criar_pagina_em_fonte(self, data_source_id, propriedades):
        self._falhar("criar_pagina_em_fonte")
        paginas = self.clones[data_source_id]
        page_id = f"{data_source_id}p{len(paginas)}"
        titulo = propriedades.get("Tarefa", {}).get("title", [])
        paginas[page_id] = {"Tarefa": titulo[0]["text"]["content"] if titulo else ""}
        return {"id": page_id}

    def atualizar_pagina(self, page_id, propriedades):
        self._falhar("atualizar_pagina")
        self.gravacoes.append((page_id, propriedades))
        paginas = next(p for p in self.clones.values() if page_id in p)
        for coluna, valor in propriedades.items():
            ids = [r["id"] for r in valor["relation"] if r["id"] in paginas]
            paginas[page_id][coluna] = ids
            for a, b in self.espelhos.items():
                if coluna in (a, b):
                    for i in ids:
                        paginas[i].setdefault(b if coluna == a else a, []).append(page_id)

    def excluir_bloco(self, block_id):
        self._falhar("excluir_bloco")
        del self.clones[block_id]

    def ligacoes(self, coluna: str) -> dict[str, list[str]]:
        """Título -> títulos ligados, no único clone que pode existir."""

        (paginas,) = self.clones.values()
        return {
            pagina["Tarefa"]: [paginas[i]["Tarefa"] for i in pagina[coluna]]
            for pagina in paginas.values()
            if pagina.get(coluna)
        }


def test_ligacao_entre_linhas_vai_para_as_copias_mesmo_a_criada_depois():
    """Medido na API real: a cópia levava os IDs da origem e saía com a coluna vazia."""

    linhas = [
        _linha("A", {"Relacionadas": ["B"]}),
        _linha("B"),
        _linha("C", {"Relacionadas": ["C", "A"]}),
    ]
    cli = NotionFalso(SCHEMA_SIMPLES, linhas)

    resultado = svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)

    assert resultado["linhas_copiadas"] == 3
    assert cli.ligacoes("Relacionadas") == {"A": ["B"], "C": ["C", "A"]}


def test_coluna_dupla_continua_dupla_e_so_um_lado_e_gravado():
    linhas = [_linha("A", {"Bloqueia": ["B"]}), _linha("B", {"Bloqueada por": ["A"]})]
    cli = NotionFalso(SCHEMA_DUPLO, linhas)

    resultado = svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)

    assert cli.espelhos == {"Bloqueia": "Bloqueada por"}
    assert resultado["propriedades"] == ["Bloqueada por", "Bloqueia", "Tarefa"]
    assert cli.ligacoes("Bloqueia") == {"A": ["B"]}
    assert cli.ligacoes("Bloqueada por") == {"B": ["A"]}
    assert len(cli.gravacoes) == 1


def test_coluna_dupla_com_mais_de_100_ligacoes_e_gravada_pelo_outro_lado():
    filhas = [f"f{i}" for i in range(101)]
    linhas = [_linha("mae", {"Bloqueia": filhas})]
    linhas += [_linha(f, {"Bloqueada por": ["mae"]}) for f in filhas]
    cli = NotionFalso(SCHEMA_DUPLO, linhas)

    svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)

    assert cli.ligacoes("Bloqueia") == {"mae": filhas}


def test_coluna_simples_com_mais_de_100_ligacoes_e_recusada_antes_de_criar():
    filhas = [f"f{i}" for i in range(101)]
    linhas = [_linha("mae", {"Relacionadas": filhas}), *map(_linha, filhas)]
    cli = NotionFalso(SCHEMA_SIMPLES, linhas)

    with pytest.raises(RelacaoGrandeDemaisError):
        svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)

    assert cli.criados == 0


def test_ligacoes_cortadas_em_25_pela_consulta_sao_lidas_inteiras():
    filhas = [f"f{i}" for i in range(30)]
    mae = _linha("mae", {"Relacionadas": filhas[:25]})
    mae["properties"]["Relacionadas"]["has_more"] = True
    cli = NotionFalso(SCHEMA_SIMPLES, [mae, *map(_linha, filhas)])
    cli.ler_itens_de_propriedade = lambda page_id, property_id: [
        {"type": "relation", "relation": {"id": f}} for f in filhas
    ]

    svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)

    assert cli.ligacoes("Relacionadas") == {"mae": filhas}


def test_linha_sem_outro_valor_e_copiada_se_tiver_ligacao():
    linhas = [
        _linha("A", {"Relacionadas": ["ligada"]}),
        _linha("ligada", titulo=""),
        _linha("so-ligacao", {"Relacionadas": ["A"]}, titulo=""),
        _linha("em-branco", titulo=""),
    ]
    cli = NotionFalso(SCHEMA_SIMPLES, linhas)

    resultado = svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)

    assert resultado["linhas_copiadas"] == 3
    assert cli.ligacoes("Relacionadas") == {"A": [""], "": ["A"]}


def test_ligacao_para_pagina_que_nao_foi_copiada_fica_de_fora():
    linhas = [_linha("A", {"Relacionadas": ["na-lixeira", "B"]}), _linha("B")]
    cli = NotionFalso(SCHEMA_SIMPLES, linhas)

    svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)

    ((_, gravado),) = cli.gravacoes
    assert gravado == {"Relacionadas": {"relation": [{"id": "clone1p1"}]}}


def test_relacoes_como_texto_nao_grava_ligacoes():
    linhas = [_linha("A", {"Relacionadas": ["B"]}), _linha("B")]
    cli = NotionFalso(SCHEMA_SIMPLES, linhas)

    svc.clonar_database(ORIGEM_DB, com_linhas=True, relacoes="texto", cliente=cli)

    assert cli.gravacoes == []


@pytest.mark.parametrize(
    ("metodo", "passam"),
    [("atualizar_data_source", 1), ("criar_pagina_em_fonte", 1), ("atualizar_pagina", 1)],
)
def test_falha_no_meio_desfaz_o_clone_e_repetir_nao_duplica(metodo, passam):
    linhas = [
        _linha("A", {"Bloqueia": ["B"]}),
        _linha("B", {"Bloqueia": ["C"], "Bloqueada por": ["A"]}),
        _linha("C", {"Bloqueada por": ["B"]}),
    ]
    cli = NotionFalso(SCHEMA_DUPLO, linhas)
    cli.falhas[metodo] = [None] * passam + [NotionConnectionError("caiu")]

    with pytest.raises(ClonagemIncompletaError, match="lixeira") as erro:
        svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)
    assert erro.value.desfeito is True
    assert isinstance(erro.value.causa, NotionConnectionError)
    assert cli.clones == {}

    resultado = svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)

    assert resultado["linhas_copiadas"] == 3
    assert cli.ligacoes("Bloqueia") == {"A": ["B"], "B": ["C"]}
    assert cli.ligacoes("Bloqueada por") == {"B": ["A"], "C": ["B"]}


def test_clone_que_nao_pode_ser_desfeito_e_apontado_no_erro():
    cli = NotionFalso(SCHEMA_SIMPLES, [_linha("A")])
    cli.falhas["criar_pagina_em_fonte"] = [NotionConnectionError("caiu")]
    cli.falhas["excluir_bloco"] = [NotionConnectionError("caiu de novo")]

    with pytest.raises(ClonagemIncompletaError, match="clone1.*apague-o antes") as erro:
        svc.clonar_database(ORIGEM_DB, com_linhas=True, cliente=cli)

    assert erro.value.desfeito is False
    assert list(cli.clones) == ["clone1"]
