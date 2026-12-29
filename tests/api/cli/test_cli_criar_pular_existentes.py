"""``criar --pular-existentes``: rodar de novo não duplica a linha que já existe."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from felixo_notion_mcp import TaskList
from felixo_notion_mcp.api.cli import notion_tasks as cli
from felixo_notion_mcp.domain import properties as p
from felixo_notion_mcp.domain.readers import ler_rich_text, ler_title

DB = "db-tarefas"


class DatabaseEmMemoria:
    """Cliente falso que guarda o que foi criado, para o mesmo lote rodar duas vezes."""

    def __init__(self, *titulos: str, com_origem: bool = True) -> None:
        self.colunas = {"Tarefa": "title", **({"Origem": "rich_text"} if com_origem else {})}
        self.linhas: list[dict[str, Any]] = []
        self.leituras = 0
        for titulo in titulos:
            self.criar_pagina(DB, {"Tarefa": p.title(titulo)})

    def get_database(self, database_id: str) -> dict[str, Any]:
        colunas = {nome: {"type": tipo, tipo: {}} for nome, tipo in self.colunas.items()}
        return {"id": database_id, "properties": colunas}

    def consultar_database(
        self, database_id: str, *, buscar_todos: bool = False
    ) -> list[dict[str, Any]]:
        assert buscar_todos, "ler só a primeira página deixaria linhas de fora"
        self.leituras += 1
        return deepcopy(self.linhas)

    def criar_pagina(self, database_id: str, propriedades: dict[str, Any]) -> dict[str, Any]:
        page_id = f"linha-{len(self.linhas) + 1}"
        vazias = {nome: {"type": tipo, tipo: []} for nome, tipo in self.colunas.items()}
        self.linhas.append({"id": page_id, "properties": vazias})
        return self.atualizar_pagina(page_id, propriedades)

    def obter_pagina(self, page_id: str) -> dict[str, Any]:
        return next(linha for linha in self.linhas if linha["id"] == page_id)

    def atualizar_pagina(self, page_id: str, propriedades: dict[str, Any]) -> dict[str, Any]:
        pagina = self.obter_pagina(page_id)
        for nome, valor in propriedades.items():
            pagina["properties"][nome].update(valor)
        return pagina

    def titulos(self) -> list[str]:
        return [ler_title(linha["properties"]["Tarefa"]) for linha in self.linhas]


def _criar(cliente: DatabaseEmMemoria, *argumentos: str) -> dict[str, Any]:
    codigo, saida = cli.executar(
        ["--json", "criar", *argumentos, "--pular-existentes"],
        tasklist_factory=lambda: TaskList(cliente, DB),
        client_factory=lambda: cliente,
    )
    assert codigo == 0, saida
    return saida["dados"]


def _lote(tmp_path: Path, *itens: dict[str, Any]) -> str:
    arquivo = tmp_path / "lote.json"
    arquivo.write_text(json.dumps(itens), encoding="utf-8")
    return str(arquivo)


def _estados(dados: dict[str, Any]) -> list[tuple[str, str | None]]:
    return [(item["estado"], item.get("page_id")) for item in dados["resultados"]]


def test_mesmo_lote_duas_vezes_cria_na_primeira_e_nada_na_segunda(tmp_path: Path):
    cliente = DatabaseEmMemoria("Antiga")
    arquivo = _lote(tmp_path, {"nome": "Uma"}, {"nome": "Outra"})

    primeira = _criar(cliente, "--arquivo", arquivo)
    segunda = _criar(cliente, "--arquivo", arquivo)

    assert _estados(primeira) == [("sucesso", "linha-2"), ("sucesso", "linha-3")]
    assert _estados(segunda) == [("existente", "linha-2"), ("existente", "linha-3")]
    assert (segunda["sucessos"], segunda["existentes"]) == (0, 2)
    assert all(item["ok"] for item in segunda["resultados"])
    assert cliente.titulos() == ["Antiga", "Uma", "Outra"]
    assert cliente.leituras == 2, "o database é lido uma vez por lote, não por linha"


@pytest.mark.parametrize("opcoes", [["--dry-run"], ["--strict"], ["--strict", "--dry-run"]])
def test_lote_com_strict_ou_dry_run_tambem_pula(tmp_path: Path, opcoes: list[str]):
    cliente = DatabaseEmMemoria("Antiga")
    arquivo = _lote(tmp_path, {"nome": "antiga"}, {"nome": "Nova"}, {"nome": "NOVA"})

    dados = _criar(cliente, "--arquivo", arquivo, *opcoes)

    simulado = "--dry-run" in opcoes
    assert _estados(dados) == [
        ("existente", "linha-1"),
        ("planejado", None) if simulado else ("sucesso", "linha-2"),
        ("existente", None if simulado else "linha-2"),
    ]
    assert cliente.titulos() == (["Antiga"] if simulado else ["Antiga", "Nova"])


def test_chave_distingue_titulos_iguais_e_reconhece_titulo_que_mudou(tmp_path: Path):
    cliente = DatabaseEmMemoria()
    _criar(
        cliente,
        "--arquivo",
        _lote(tmp_path, {"nome": "Revisar", "chave": "a"}, {"nome": "Revisar", "chave": "b"}),
    )
    assert cliente.titulos() == ["Revisar", "Revisar"]

    dados = _criar(
        cliente,
        "--arquivo",
        _lote(
            tmp_path,
            {"nome": "Revisar o texto", "chave": "a"},
            {"nome": "Revisar", "chave": "b"},
            {"nome": "Revisar", "chave": "c"},
        ),
    )

    assert _estados(dados) == [
        ("existente", "linha-1"),
        ("existente", "linha-2"),
        ("sucesso", "linha-3"),
    ]


def test_linha_que_ficou_sem_a_chave_nao_e_criada_de_novo(tmp_path: Path):
    """A chave é gravada depois da criação: se essa gravação falha, sobra o título."""

    cliente = DatabaseEmMemoria("Interrompida")

    dados = _criar(
        cliente, "--arquivo", _lote(tmp_path, {"nome": "Interrompida", "chave": "a"})
    )

    assert _estados(dados) == [("existente", "linha-1")]


def test_chave_sem_a_coluna_origem_recusa_antes_de_criar(tmp_path: Path):
    cliente = DatabaseEmMemoria(com_origem=False)

    codigo, saida = cli.executar(
        [
            "--json",
            "criar",
            "--pular-existentes",
            "--arquivo",
            _lote(tmp_path, {"nome": "Sem chave"}, {"nome": "Com chave", "chave": "a"}),
        ],
        tasklist_factory=lambda: TaskList(cliente, DB),
        client_factory=lambda: cliente,
    )

    assert codigo == 2
    assert f"garantir-coluna {DB} Origem texto" in saida["erro"]["mensagem"]
    assert cliente.linhas == []


def test_csv_le_a_coluna_chave_so_com_a_opcao(tmp_path: Path):
    """Sem a opção, ``chave`` continua sendo uma coluna qualquer do database."""

    arquivo = tmp_path / "lote.csv"
    arquivo.write_text("nome,chave\nUma,a\n", encoding="utf-8")
    cliente = DatabaseEmMemoria()

    _criar(cliente, "--arquivo", str(arquivo))

    assert ler_rich_text(cliente.linhas[0]["properties"]["Origem"]) == "a"
    assert cli._ler_csv_lote(arquivo, criar=True) == [
        {"nome": "Uma", "propriedades": {"chave": "a"}}
    ]


def test_criacao_individual_pula_e_diz_o_id():
    cliente = DatabaseEmMemoria("Notion/CLI — Título  Comprido")

    pulada = _criar(cliente, "notion/cli - titulo comprido")
    criada = _criar(cliente, "Outra")

    assert pulada == {
        "id": "linha-1",
        "nome": "notion/cli - titulo comprido",
        "ja_existia": True,
    }
    assert (criada["id"], criada["ja_existia"]) == ("linha-2", False)


def test_saida_humana_diz_o_que_ja_existia(tmp_path: Path):
    cliente = DatabaseEmMemoria("Uma")

    def humano(*argumentos: str) -> str:
        return cli.executar(
            ["criar", *argumentos, "--pular-existentes"],
            tasklist_factory=lambda: TaskList(cliente, DB),
            client_factory=lambda: cliente,
        )[1]

    assert humano("Uma") == "Já existia, nada foi criado: Uma (linha-1)"
    assert "já existiam: 1" in humano("--arquivo", _lote(tmp_path, {"nome": "Uma"}))
