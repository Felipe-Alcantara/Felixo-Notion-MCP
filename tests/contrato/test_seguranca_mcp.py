"""O que uma ferramenta não pode fazer calada: ignorar um argumento ou apagar sem confirmação.

As duas provas olham o efeito, isto é, as requisições que saem para o Notion, e valem para toda
ferramenta do registro, inclusive as que vierem depois.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from unittest.mock import Mock

import pytest

from felixo_notion_mcp import NotionClient, TaskList
from felixo_notion_mcp.api.cli import notion_tasks
from felixo_notion_mcp.api.mcp import server
from felixo_notion_mcp.api.operations import OPERACOES, Efeito

FERRAMENTAS = [op for op in OPERACOES if op.mcp]
DESTRUTIVAS = [op for op in FERRAMENTAS if op.efeito is Efeito.DESTRUTIVA]

BLOCO = {"object": "block", "id": "b1", "type": "paragraph", "paragraph": {"rich_text": []}}


class NotionNoFio:
    """Responde a qualquer rota com o mínimo que ela traz e anota o que foi pedido."""

    def __init__(self) -> None:
        self.escritas: list[str] = []

    def __call__(self, method: str, url: str, **_kwargs) -> Mock:
        rota = url.split("/v1", 1)[1].split("?")[0]
        if method != "GET" and rota != "/search" and not rota.endswith("/query"):
            self.escritas.append(f"{method} {rota}")
        colunas = {"Nome": {"type": "title", "title": {}}, "x": {"type": "rich_text"}}
        corpo = {
            "id": "x",
            "properties": colunas,
            "data_sources": [{"id": "ds1", "name": "Fonte"}],
            "results": [],
        }
        if rota.endswith("/children"):
            corpo = {"results": [BLOCO]}
        elif rota.startswith("/blocks/"):
            corpo = dict(BLOCO)
        return Mock(status_code=200, json=lambda: corpo, headers={}, text=json.dumps(corpo))


@pytest.fixture
def notion(monkeypatch):
    fio = NotionNoFio()
    monkeypatch.setattr("felixo_notion_mcp.integrations.notion_client.requests.request", fio)
    cliente = NotionClient(token="ntn_teste")
    monkeypatch.setattr(server, "_criar_notion_client", lambda: cliente)
    monkeypatch.setattr(server, "_criar_tasklist", lambda: TaskList(cliente, "db"))
    return fio


def _chamar(nome: str, argumentos: dict):
    return asyncio.run(server.mcp.call_tool(nome, argumentos))


def _obrigatorios(operacao) -> dict:
    valores = {str: "x", list[str]: ["x"], int: 1}
    return {
        nome: valores[p.annotation]
        for nome, p in operacao.assinatura.parameters.items()
        if p.default is p.empty
    }


@pytest.mark.parametrize("operacao", DESTRUTIVAS, ids=lambda op: op.nome)
def test_destrutiva_sem_confirmar_nao_escreve_nada(operacao, notion):
    argumentos = _obrigatorios(operacao)

    for extra in ({}, {"confirmar": False}):
        recusa = _chamar(operacao.nome, {**argumentos, **extra})
        assert recusa.is_error
        assert "confirmar=true" in json.loads(recusa.content[0].text)["erro"]["mensagem"]
    assert notion.escritas == []

    # A contraprova: com a confirmação, a mesma chamada escreve. Sem isto, o teste acima
    # passaria também com uma ferramenta que parasse por outro motivo.
    resposta = _chamar(operacao.nome, {**argumentos, "confirmar": True})
    assert not resposta.is_error, resposta.content[0].text
    assert notion.escritas != []


@pytest.mark.parametrize("operacao", FERRAMENTAS, ids=lambda op: op.nome)
def test_argumento_desconhecido_e_recusado(operacao, notion):
    for nome in filter(None, (operacao.nome, operacao.antigo)):
        resposta = _chamar(nome, {**_obrigatorios(operacao), "nao_existe": True})

        assert resposta.is_error
        erro = json.loads(resposta.content[0].text)["erro"]
        assert erro["codigo"] == "uso_invalido"
        assert "'nao_existe'" in erro["mensagem"]
        for argumento in operacao.assinatura.parameters:
            assert argumento in erro["mensagem"]
    assert notion.escritas == []


def test_o_schema_diz_que_nao_ha_outros_argumentos():
    for ferramenta in asyncio.run(server.mcp.list_tools()):
        assert ferramenta.input_schema["additionalProperties"] is False, ferramenta.name


def _opcoes_da_cli(comando: str) -> set[str]:
    parser = notion_tasks.construir_parser()
    for parte in comando.split():
        subs = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
        parser = subs.choices[parte]
    return {acao.dest for acao in parser._actions}


@pytest.mark.parametrize(
    "operacao", [op for op in FERRAMENTAS if op.cli], ids=lambda op: op.nome
)
def test_quem_simula_na_cli_simula_no_mcp(operacao):
    if "dry_run" in _opcoes_da_cli(operacao.cli):
        assert "dry_run" in operacao.assinatura.parameters


def test_criar_com_dry_run_mostra_o_plano_e_nao_cria(notion):
    resposta = _chamar(
        "criar", {"nome": "Teste", "propriedades": {"x": "1"}, "conteudo": "a", "dry_run": True}
    )

    assert not resposta.is_error, resposta.content[0].text
    plano = resposta.structured_content
    assert (plano["nome"], plano["dry_run"], plano["escrever"]) == ("Teste", True, False)
    assert plano["propriedades_planejadas"] == {"x": "1"}
    assert plano["conteudo_planejado"] is True
    assert notion.escritas == []


def test_criar_com_dry_run_recusa_o_que_a_criacao_recusaria(notion):
    resposta = _chamar("criar", {"nome": "Teste", "status": "Entrada", "dry_run": True})

    assert resposta.is_error
    assert notion.escritas == []


def test_consulta_cortada_chega_ao_modelo_como_aviso(notion, monkeypatch):
    linha = {"object": "page", "id": "l1", "url": "u", "properties": {}}
    cortada = {
        "results": [linha],
        "has_more": False,
        "request_status": {
            "type": "incomplete",
            "incomplete_reason": "query_result_limit_reached",
        },
    }

    def responder(method, url, **kwargs):
        if url.endswith("/query"):
            return Mock(status_code=200, json=lambda: cortada, headers={}, text="")
        return notion(method, url, **kwargs)

    monkeypatch.setattr(
        "felixo_notion_mcp.integrations.notion_client.requests.request", responder
    )

    for nome, argumentos in (("linhas", {"database_id": "db"}), ("listar", {})):
        resposta = _chamar(nome, argumentos)
        assert not resposta.is_error
        (aviso,) = resposta.structured_content["avisos"]
        assert "10.000" in aviso
        assert aviso in resposta.content[-1].text
    # A chamada seguinte não herda o aviso.
    assert "avisos" not in _chamar("databases", {}).structured_content
