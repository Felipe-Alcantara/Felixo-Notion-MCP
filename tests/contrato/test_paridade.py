"""Paridade entre MCP e CLI, medida pelo registro de operações.

Cada operação diz qual é o comando equivalente. Comando novo entra como operação com ferramenta.
"""

from __future__ import annotations

import argparse

import pytest

from felixo_notion_mcp.api.cli import notion_tasks
from felixo_notion_mcp.api.operations import OPERACOES

#: Configuração e ajuda da própria CLI: nunca viram operação.
SO_DA_CLI = {"perfis", "guia", "escolher-database"}

#: Ferramentas sem comando: a CLI tem o `atualizar-github`, que lê os metadados sozinho.
SO_DO_MCP = {"atualizar_pagina_projeto"}


def _subcomandos(parser: argparse.ArgumentParser) -> dict[str, argparse.ArgumentParser]:
    for acao in parser._actions:
        if isinstance(acao, argparse._SubParsersAction):
            return dict(acao.choices)
    return {}


@pytest.mark.parametrize(
    "operacao", [op for op in OPERACOES if op.cli], ids=lambda op: op.nome
)
def test_comando_equivalente_existe(operacao):
    parser = notion_tasks.construir_parser()
    for parte in operacao.cli.split():
        parser = _subcomandos(parser)[parte]


def _comandos(parser: argparse.ArgumentParser) -> set[str]:
    """Todo comando, com o subcomando quando há (``registro-diario garantir``)."""

    comandos = set()
    for nome, sub in _subcomandos(parser).items():
        comandos |= {f"{nome} {filho}" for filho in _subcomandos(sub)} or {nome}
    return comandos


def test_todo_comando_tem_ferramenta():
    com_ferramenta = {op.cli for op in OPERACOES if op.mcp}
    comandos = {
        comando
        for comando in _comandos(notion_tasks.construir_parser())
        if comando.split()[0] not in SO_DA_CLI
    }

    assert comandos - com_ferramenta == set()


def test_toda_ferramenta_tem_comando():
    assert {op.nome for op in OPERACOES if op.mcp and not op.cli} == SO_DO_MCP


def test_nomes_de_operacao_nao_se_repetem():
    nomes = [op.nome for op in OPERACOES]
    assert len(nomes) == len(set(nomes))
