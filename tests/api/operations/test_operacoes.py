"""O que as operações decidem sozinhas, sem depender da CLI (a borda dela tem os próprios testes).

Os serviços por trás já são testados em ``tests/services``; aqui, a composição: criar uma linha
completa, e a recusa que chega ao cliente MCP.
"""

from __future__ import annotations

import asyncio
import json
from unittest.mock import Mock, call

import pytest

from felixo_notion_mcp import NotionClient, TaskList
from felixo_notion_mcp.api.mcp import server
from felixo_notion_mcp.api.operations import (
    OPERACOES,
    Contexto,
    conteudo,
    databases,
    entrada,
    tarefas,
)
from felixo_notion_mcp.core.exceptions import CriacaoIncompletaError

SCHEMA = {
    "properties": {
        "Nome": {"type": "title", "title": {}},
        "Nota": {"type": "number", "number": {}},
        "Link": {"type": "url", "url": {}},
        "Status": {"type": "select", "select": {"options": [{"name": "Publicado"}]}},
    }
}


def _pagina(**extras):
    colunas = {
        "Nome": {"type": "title", "title": [{"plain_text": "Dom Casmurro"}]},
        "Nota": {"type": "number", "number": None},
    }
    return {"id": "l1", "url": "u1", "properties": colunas, **extras}


@pytest.fixture
def cliente():
    dupla = Mock(spec=NotionClient)
    dupla.get_database.return_value = SCHEMA
    dupla.criar_pagina.return_value = _pagina()
    dupla.obter_pagina.return_value = _pagina(parent={"type": "database_id", "database_id": "db9"})
    dupla.atualizar_pagina.return_value = _pagina()
    return dupla


@pytest.fixture
def contexto(cliente):
    def sem_tasklist() -> TaskList:
        raise AssertionError("usou o database de tarefas")

    return Contexto(lambda: cliente, sem_tasklist)


def test_criar_em_qualquer_database_com_colunas_e_corpo(contexto, cliente, monkeypatch):
    escritos = []
    monkeypatch.setattr(
        "felixo_notion_mcp.services.linhas.escrever_corpo_novo",
        lambda page_id, texto, *, cliente: escritos.append((page_id, texto)) or {"blocos": 1},
    )

    criada = tarefas.criar(
        contexto, " Dom Casmurro ", database_id="db9", propriedades={"Nota": "9"}, conteudo="  a"
    )

    assert (criada["id"], criada["nome"]) == ("l1", "Dom Casmurro")
    assert "Nota" in criada["propriedades"]
    assert cliente.atualizar_pagina.mock_calls == [call("l1", {"Nota": {"number": 9}})]
    assert cliente.criar_pagina.call_args.args[0] == "db9"
    assert escritos == [("l1", "  a")]


def test_criar_que_para_no_meio_devolve_o_id_da_linha(contexto, monkeypatch):
    monkeypatch.setattr(
        "felixo_notion_mcp.services.propriedades.editar_linha",
        Mock(side_effect=ValueError("Coluna 'Notta' não existe")),
    )
    with pytest.raises(CriacaoIncompletaError) as erro:
        tarefas.criar(contexto, "A", database_id="db9", propriedades={"Notta": "9"})
    assert erro.value.page_id == "l1"


def test_criar_pula_a_linha_que_ja_existe(contexto, cliente, monkeypatch):
    existentes = Mock()
    existentes.localizar.return_value = "l7"
    monkeypatch.setattr(
        "felixo_notion_mcp.services.tarefas.ler_linhas_existentes",
        Mock(return_value=existentes),
    )

    saida = tarefas.criar(contexto, "A", database_id="db9", pular_existente=True)

    assert saida == {"id": "l7", "nome": "A", "ja_existia": True}
    cliente.criar_pagina.assert_not_called()


def test_relacionar_recusa_a_mesma_pagina(contexto, cliente):
    with pytest.raises(ValueError, match="mesma página"):
        databases.relacionar(contexto, "3e691f95497e816bb57ee8ae6be6d500", LINHA, "Bloqueia")
    assert cliente.mock_calls == []


LINHA = "3e691f95-497e-816b-b57e-e8ae6be6d500"


def test_registrar_publicacao_grava_a_url_e_o_status(contexto, cliente):
    saida = conteudo.registrar_publicacao(contexto, "l1", "https://b.dev/a")

    assert (saida["coluna_url"], saida["status"]) == ("Link", "Publicado")
    assert cliente.atualizar_pagina.mock_calls == [
        call(
            "l1",
            {"Link": {"url": "https://b.dev/a"}, "Status": {"select": {"name": "Publicado"}}},
        )
    ]


@pytest.mark.parametrize(
    "operacao",
    [
        op
        for op in OPERACOES
        if op.mcp and any(p.default is p.empty for p in op.assinatura.parameters.values())
    ],
    ids=lambda op: op.nome,
)
def test_entrada_em_branco_e_recusada_sem_falar_com_o_notion(operacao, cliente, monkeypatch):
    monkeypatch.setattr(server, "_criar_notion_client", lambda: cliente)
    monkeypatch.setattr(server, "_criar_tasklist", lambda: TaskList(cliente, "db"))
    vazios = {str: " ", list[str]: [], int: 0}
    argumentos = {
        nome: vazios[p.annotation]
        for nome, p in operacao.assinatura.parameters.items()
        if p.default is p.empty
    }

    resposta = asyncio.run(server.mcp.call_tool(operacao.nome, argumentos))

    assert resposta.is_error
    assert json.loads(resposta.content[0].text)["erro"]["codigo"] == "validacao"
    assert cliente.mock_calls == []


def test_arquivo_local_que_nao_existe_diz_qual():
    resposta = asyncio.run(
        server.mcp.call_tool(
            "artigo_pdf",
            {
                "caminho_markdown": "nao-existe.md",
                "saida_pdf": "a.pdf",
                "url_original": "u",
                "autor": "eu",
            },
        )
    )
    erro = json.loads(resposta.content[0].text)["erro"]
    assert erro["codigo"] == "validacao"
    assert "nao-existe.md" in erro["mensagem"]


def test_markdown_acima_do_teto_e_recusado_sem_falar_com_o_notion(contexto, cliente):
    with pytest.raises(ValueError, match="divida o texto"):
        conteudo.escrever(contexto, "p1", "a" * (entrada.MAXIMO_DE_MARKDOWN + 1))
    assert cliente.mock_calls == []
