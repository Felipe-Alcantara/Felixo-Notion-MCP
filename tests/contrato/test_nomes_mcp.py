"""Contrato dos nomes do MCP: os de hoje seguem uma regra e os ``notion.*`` continuam valendo.

``nomes_antigos_mcp.json`` guarda as 31 ferramentas que existiam antes da troca de nomes, com os
argumentos de cada uma. Enquanto durar a transição, uma chamada que valia com o nome antigo
continua valendo. O arquivo só diminui, e só com a decisão de encerrar a transição.
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from felixo_notion_mcp import NotionClient
from felixo_notion_mcp.api.mcp import server
from felixo_notion_mcp.api.operations import OPERACOES, Efeito

ANTIGOS = json.loads(
    (Path(__file__).parent / "nomes_antigos_mcp.json").read_text(encoding="utf-8")
)

#: Ferramentas que na CLI são uma opção: ``editar-bloco --trocar`` e ``escrever --substituir``.
OUTRO_NOME_NA_CLI = {"trocar_trecho", "substituir_conteudo"}


@pytest.mark.parametrize("operacao", OPERACOES, ids=lambda op: op.nome)
def test_o_nome_e_o_do_comando_e_cabe_na_api_do_claude(operacao):
    assert re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", operacao.nome)
    if operacao.cli and operacao.nome not in OUTRO_NOME_NA_CLI:
        assert operacao.nome == re.sub("[- ]", "_", operacao.cli)


def test_toda_destrutiva_pede_confirmar():
    for operacao in OPERACOES:
        confirmar = operacao.assinatura.parameters.get("confirmar")
        assert (confirmar is not None) == (operacao.efeito is Efeito.DESTRUTIVA), operacao.nome
        assert confirmar is None or confirmar.default is False


def test_os_nomes_antigos_respondem_sem_aparecer_na_lista():
    assert {op.antigo: op.nome for op in OPERACOES if op.antigo} == {
        antigo: dados["nome"] for antigo, dados in ANTIGOS.items()
    }
    listadas = {ferramenta.name for ferramenta in asyncio.run(server.mcp.list_tools())}
    assert not listadas & set(ANTIGOS)


@pytest.mark.parametrize("antigo", ANTIGOS)
def test_chamada_com_o_nome_antigo_continua_valida(antigo):
    parametros = next(op for op in OPERACOES if op.antigo == antigo).assinatura.parameters
    obrigatorios = {nome for nome, p in parametros.items() if p.default is p.empty}

    assert obrigatorios <= set(ANTIGOS[antigo]["obrigatorios"])
    assert set(ANTIGOS[antigo]["obrigatorios"]) <= set(parametros)
    for nome, padrao in ANTIGOS[antigo]["opcionais"].items():
        assert parametros[nome].default == padrao, nome


@pytest.fixture
def cliente(monkeypatch):
    dupla = Mock(spec=NotionClient)
    dupla.buscar.return_value = []
    monkeypatch.setattr(server, "_criar_notion_client", lambda: dupla)
    return dupla


@pytest.mark.parametrize("nome", ["buscar", "notion.search"])
def test_o_nome_antigo_chama_a_mesma_operacao(nome, cliente):
    resposta = asyncio.run(server.mcp.call_tool(nome, {"query": "Ler"}))

    assert resposta.structured_content == {"result": []}
    cliente.buscar.assert_called_once_with(query="Ler", buscar_todos=True)


def test_apagar_so_dispensa_confirmar_pelo_nome_antigo(cliente):
    recusa = asyncio.run(server.mcp.call_tool("apagar_bloco", {"block_id": "b1"}))
    assert recusa.is_error
    assert "confirmar=true" in json.loads(recusa.content[0].text)["erro"]["mensagem"]
    assert cliente.mock_calls == []

    cliente.obter_bloco.return_value = {"id": "b1", "type": "divider", "divider": {}}
    resposta = asyncio.run(server.mcp.call_tool("notion.delete_block", {"block_id": "b1"}))
    assert not resposta.is_error
    assert resposta.structured_content["apagado"] is True
