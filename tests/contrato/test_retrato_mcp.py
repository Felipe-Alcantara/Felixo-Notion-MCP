"""Contrato do servidor MCP: cada ferramenta continua com o mesmo nome, entrada e saída.

``retrato_mcp.json`` guarda, por ferramenta, a descrição, os schemas e as anotações que o cliente
recebe em ``tools/list``. Nome, schema ou anotação diferente quebra quem já usa a ferramenta e só
muda com decisão registrada. Ferramenta ou parâmetro opcional novo e redação de descrição são
mudança normal: copie para o arquivo o JSON que a falha mostra.
"""

from __future__ import annotations

import asyncio
import inspect
import json
from pathlib import Path
from typing import Any

import pytest

from felixo_notion_mcp.api.mcp.server import mcp

RETRATO = json.loads((Path(__file__).parent / "retrato_mcp.json").read_text(encoding="utf-8"))


def _retratar() -> dict[str, dict[str, Any]]:
    ferramentas = {}
    for ferramenta in asyncio.run(mcp.list_tools()):
        dados = ferramenta.model_dump(mode="json", by_alias=True, exclude_none=True)
        # O Python 3.13 tira o recuo da docstring ao compilar; os anteriores, não.
        dados["description"] = inspect.cleandoc(dados["description"])
        ferramentas[dados.pop("name")] = dados
    return ferramentas


def test_ferramentas_iguais_ao_retrato():
    atual = _retratar()

    assert sorted(set(RETRATO) - set(atual)) == [], "ferramentas que deixaram de existir"
    diferentes = {nome: dados for nome, dados in atual.items() if RETRATO.get(nome) != dados}
    if diferentes:
        pytest.fail(
            "ferramentas diferentes do retrato (como estão agora):\n"
            + json.dumps(diferentes, ensure_ascii=False, indent=2, sort_keys=True),
            pytrace=False,
        )
