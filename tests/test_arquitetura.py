"""As camadas só dependem de quem está abaixo delas (``docs/ARQUITETURA.md``).

Lê os imports do código-fonte, inclusive os que ficam dentro de funções. O que está sob
``if TYPE_CHECKING:`` não roda e não conta.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path

import pytest

import felixo_notion_mcp

PACOTE = Path(felixo_notion_mcp.__file__).parent

#: Camada -> camadas do pacote que ela pode importar, além da própria.
PERMITIDAS = {
    "core": set(),
    "domain": {"core"},
    "integrations": {"core", "domain"},
    "services": {"core", "domain", "integrations"},
    "repositories": {"core"},
}

#: Bibliotecas de borda e de rede, que ``domain/`` e ``services/`` não conhecem.
PROIBIDAS = ("django", "mcp", "argparse", "requests", "httpx", "http.client", "urllib.request")


def _nos_que_rodam(no: ast.AST) -> Iterator[ast.AST]:
    yield no
    for filho in ast.iter_child_nodes(no):
        if isinstance(no, ast.If) and ast.unparse(no.test).endswith("TYPE_CHECKING"):
            if filho not in no.orelse:
                continue
        yield from _nos_que_rodam(filho)


def _nomes_importados(arvore: ast.AST) -> Iterator[str]:
    """Caminho completo de cada nome importado (``pacote.modulo.nome``)."""

    for no in _nos_que_rodam(arvore):
        if isinstance(no, ast.Import):
            yield from (apelido.name for apelido in no.names)
        elif isinstance(no, ast.ImportFrom):
            for apelido in no.names:
                # A raiz reexporta a API pública: vale a camada de onde o nome vem.
                origem = felixo_notion_mcp._ORIGEM.get(apelido.name)
                if no.module == "felixo_notion_mcp" and origem:
                    yield origem
                else:
                    yield f"{no.module}.{apelido.name}"


def _arvores(*camadas: str) -> Iterator[tuple[str, ast.AST]]:
    for camada in camadas:
        for arquivo in sorted((PACOTE / camada).rglob("*.py")):
            nome = arquivo.relative_to(PACOTE).as_posix()
            yield nome, ast.parse(arquivo.read_text(encoding="utf-8"))


def _camada(importado: str) -> str | None:
    partes = importado.split(".")
    return partes[1] if partes[0] == "felixo_notion_mcp" and len(partes) > 1 else None


@pytest.mark.parametrize("camada", PERMITIDAS)
def test_camada_so_importa_as_de_baixo(camada):
    conhecidas = {*PERMITIDAS, "api"}
    fora = [
        f"{arquivo} importa {nome}"
        for arquivo, arvore in _arvores(camada)
        for nome in _nomes_importados(arvore)
        if _camada(nome) in conhecidas - PERMITIDAS[camada] - {camada}
    ]
    assert fora == []


def test_dominio_e_servicos_nao_conhecem_borda_nem_rede():
    fora = [
        f"{arquivo} importa {nome}"
        for arquivo, arvore in _arvores("domain", "services")
        for nome in _nomes_importados(arvore)
        if any(f"{nome}.".startswith(f"{proibida}.") for proibida in PROIBIDAS)
    ]
    assert fora == []


def test_dominio_e_servicos_nao_leem_o_ambiente():
    # `environ` e `getenv` só existem em `os`: o nome basta, seja `os.environ` ou `from os import`.
    fora = [
        f"{arquivo}: {ast.unparse(no)}"
        for arquivo, arvore in _arvores("domain", "services")
        for no in _nos_que_rodam(arvore)
        if (isinstance(no, ast.Attribute) and no.attr in {"environ", "getenv"})
        or (isinstance(no, ast.alias) and no.name in {"environ", "getenv"})
    ]
    assert fora == []


def test_servicos_recebem_o_cliente_do_notion_de_quem_chama():
    # Um cliente criado aqui usaria a credencial da máquina para qualquer pessoa.
    fora = [
        f"{arquivo} importa {nome}"
        for arquivo, arvore in _arvores("domain", "services")
        for nome in _nomes_importados(arvore)
        if f"{nome}.".startswith("felixo_notion_mcp.integrations.notion.")
    ] + [
        f"{arquivo}: {ast.unparse(no)}"
        for arquivo, arvore in _arvores("domain", "services")
        for no in _nos_que_rodam(arvore)
        if isinstance(no, ast.Call) and ast.unparse(no.func).split(".")[-1] == "NotionClient"
    ]
    assert fora == []


def test_operacoes_nao_dependem_de_uma_borda_nem_do_ambiente():
    # Quem monta a credencial e o database é a borda, no `Contexto`.
    fora = [
        f"{arquivo}: {nome}"
        for arquivo, arvore in _arvores("api/operations")
        for nome in _nomes_importados(arvore)
        if nome.startswith(("django.", "mcp.", "argparse", "os", "felixo_notion_mcp.core.config"))
        or f"{nome}.".startswith("felixo_notion_mcp.integrations.notion.")
        or (_camada(nome) == "api" and ".operations" not in nome)
    ]
    assert fora == []


def test_rest_so_chega_aos_servicos_pelas_operacoes():
    fora = [
        f"{arquivo} importa {nome}"
        for arquivo, arvore in _arvores("api/http/rest")
        for nome in _nomes_importados(arvore)
        if _camada(nome) in {"services", "domain"}
    ]
    assert fora == []


def test_so_o_cliente_conhece_o_endereco_da_api_do_notion():
    camadas = ("domain", "services", "integrations", "repositories", "api")
    quem = [
        arquivo
        for arquivo, arvore in _arvores(*camadas)
        if any(nome.endswith(".NOTION_BASE_URL") for nome in _nomes_importados(arvore))
    ]
    assert quem == ["integrations/notion_client.py", "integrations/notion_oauth.py"]
