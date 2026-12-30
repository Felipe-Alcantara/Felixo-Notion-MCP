"""Orçamento de contexto: quanto do contexto do modelo as ferramentas ocupam.

Muitos clientes MCP mandam ao modelo o nome, a descrição e o schema de entrada de toda ferramenta,
em toda conversa. O tamanho é medido em caracteres desse JSON (em português, perto de 3,5 por
token). Passou do teto? Encurte a descrição de alguma ferramenta antes de subir o número.
"""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from pathlib import Path

from felixo_notion_mcp.api.mcp.server import mcp
from felixo_notion_mcp.api.operations import OPERACOES

TETO_COMPLETO = 56_000
TETO_ESSENCIAL = 13_000

ESSENCIAIS = {
    "apagar_bloco",
    "blocos",
    "buscar",
    "conteudo",
    "criar",
    "criar_subpagina",
    "editar",
    "editar_bloco",
    "editar_linha",
    "escrever",
    "linhas",
    "listar",
    "opcoes",
    "relacionar",
    "schema",
    "trocar_trecho",
}


def _tamanhos() -> dict[str, int]:
    return {
        ferramenta.name: len(
            json.dumps(
                {
                    "name": ferramenta.name,
                    "description": ferramenta.description,
                    "input_schema": ferramenta.input_schema,
                },
                ensure_ascii=False,
                separators=(",", ":"),
            )
        )
        for ferramenta in asyncio.run(mcp.list_tools())
    }


def test_o_conjunto_completo_cabe_no_orcamento():
    assert sum(_tamanhos().values()) <= TETO_COMPLETO


def test_o_conjunto_essencial_cabe_no_orcamento():
    assert {op.nome for op in OPERACOES if op.essencial} == ESSENCIAIS
    tamanhos = _tamanhos()
    assert sum(tamanhos[nome] for nome in ESSENCIAIS) <= TETO_ESSENCIAL


def test_o_servidor_essencial_anuncia_so_as_essenciais():
    # Em outro processo: a escolha tira ferramentas do servidor, que é um só por processo.
    codigo = """
import asyncio, json
from felixo_notion_mcp.api.mcp import server
server.mcp.run = lambda transport: None
server.main(["--conjunto", "essencial"])
nomes = [t.name for t in asyncio.run(server.mcp.list_tools())]
fora = asyncio.run(server.mcp.call_tool("notion.import_tasks", {}))
print(json.dumps([nomes, json.loads(fora.content[0].text)["erro"]["codigo"]]))
"""
    saida = subprocess.run(
        [sys.executable, "-c", codigo],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    nomes, codigo_de_erro = json.loads(saida.stdout)
    assert set(nomes) == ESSENCIAIS
    assert codigo_de_erro == "uso_invalido"


def test_toda_ferramenta_esta_no_guia():
    guia = (Path(__file__).parents[2] / "docs" / "MCP.md").read_text(encoding="utf-8")
    assert [op.nome for op in OPERACOES if op.mcp and f"| `{op.nome}`" not in guia] == []
