"""Paridade entre MCP e CLI, medida pelo registro de operações.

As ferramentas MCP e as rotas REST saem do registro; a CLI, só em parte. Cada operação diz qual é
o comando equivalente, e a lista abaixo guarda o que falta: comando novo entra como operação com
ferramenta, não aqui.
"""

from __future__ import annotations

import argparse

import pytest

from felixo_notion_mcp.api.cli import notion_tasks
from felixo_notion_mcp.api.operations import OPERACOES

#: Configuração e ajuda da própria CLI: nunca viram operação.
SO_DA_CLI = {"perfis", "guia", "escolher-database"}

#: Comandos sem ferramenta MCP, mesmo que o REST já use a operação deles. Só pode diminuir.
FALTAM = {
    "ajustar-imagem",
    "baixar-corpos",
    "blocos",
    "blog-para-biblioteca",
    "buscar-conteudo",
    "clonar-estrutura",
    "copiar-corpo",
    "criar-subpagina",
    "database-atual",
    "databases",
    "editar",
    "editar-linha",
    "exemplo",
    "exportar-docx",
    "garantir-coluna",
    "inspecionar-estrutura",
    "inventario",
    "ler",
    "ler-bloco",
    "limpar",
    "mapear",
    "modelos",
    "montar-estrutura-projeto",
    "normalizar-nomes",
    "opcoes",
    "relacionar",
    "relatorio-do-dia",
    "relatorios-do-git",
    "remover-coluna",
    "renomear-coluna",
    "renomear-database",
    "reordenar-bloco",
    "restaurar-bloco",
    "schema",
    "sinopses-gravar",
    "sinopses-pendentes",
    "sinopses-validar",
}


def _subcomandos(parser: argparse.ArgumentParser) -> dict[str, argparse.ArgumentParser]:
    for acao in parser._actions:
        if isinstance(acao, argparse._SubParsersAction):
            return dict(acao.choices)
    return {}


@pytest.mark.parametrize(
    "operacao", [op for op in OPERACOES if op.cli], ids=lambda op: op.executar.__name__
)
def test_comando_equivalente_existe(operacao):
    parser = notion_tasks.construir_parser()
    for parte in operacao.cli.split():
        parser = _subcomandos(parser)[parte]


def test_todo_comando_tem_ferramenta_ou_esta_na_lista_do_que_falta():
    com_ferramenta = {op.cli.split()[0] for op in OPERACOES if op.cli and op.mcp}
    comandos = set(_subcomandos(notion_tasks.construir_parser()))

    assert comandos - com_ferramenta - SO_DA_CLI == FALTAM


def test_nomes_de_ferramenta_nao_se_repetem():
    nomes = [op.mcp for op in OPERACOES if op.mcp]
    assert len(nomes) == len(set(nomes))
