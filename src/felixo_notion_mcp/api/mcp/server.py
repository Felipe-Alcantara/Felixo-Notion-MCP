"""Servidor MCP — expoe as capacidades de Notion como ferramentas MCP.

Cada ferramenta sai de uma operacao de ``api.operations``: nome, descricao, argumentos e
anotacoes estao la.  Um cliente MCP (stdio) usa estas ferramentas
para ler e editar o Notion sem acessa-lo diretamente.  O Felixo-AI-Core nao consome
o servidor por conta propria: ele chega a um agente quando a pessoa o cadastra
no app (Configuracoes > Integracoes) ou na propria CLI.

Guarda-corpos
~~~~~~~~~~~~~
- Ferramentas de escrita sinalizam ``readOnlyHint=False`` e
  ``openWorldHint=True``.  Pedir confirmacao fica por conta do cliente MCP
  (a CLI do agente); em modo sem perguntas (yolo) ninguem pergunta.
- Ferramenta destrutiva (``apagar_bloco``) sinaliza ``destructiveHint=True`` e so
  executa com ``confirmar=true``; o host deve pedir confirmacao antes.
- Os nomes ``notion.*``, de antes da troca, ainda sao aceitos em ``tools/call``, mas
  nao aparecem em ``tools/list`` (a equivalencia esta em ``docs/MCP.md``).
- Segredos (token, database ID) vem do ambiente, nunca hardcoded.

Como cada operacao vira ferramenta esta em ``servidor.py``, que o modo hospedado tambem usa.

O cliente e a ``TaskList`` sao criados do ambiente (sem Django) e chegam as
operacoes no ``Contexto``.

Uso::

    notion-automacoes-mcp                   # stdio (padrao)
    notion-automacoes-mcp --transport streamable-http  # debug HTTP local
    notion-automacoes-mcp --conjunto essencial         # so as ferramentas do dia a dia
    python3 -m felixo_notion_mcp.api.mcp.server        # o mesmo, sem o executavel
"""

from __future__ import annotations

import argparse
import os
from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any, Literal

from felixo_notion_mcp import NotionClient, NotionConfigurationError, TaskList
from felixo_notion_mcp.api.cli.erros import ErroClassificado
from felixo_notion_mcp.api.mcp.servidor import Servidor, ferramenta
from felixo_notion_mcp.api.operations import OPERACOES, Contexto, Operacao
from felixo_notion_mcp.core.config import carregar_env_file

# Carrega ``.env`` (se existir) para resolver token e database ID.
carregar_env_file()

Transport = Literal["stdio", "streamable-http"]

def _criar_notion_client() -> NotionClient:
    """Cria um cliente Notion direto do ambiente (sem Django)."""

    token = os.environ.get("NOTION_TOKEN", "").strip()
    if not token:
        raise NotionConfigurationError(
            "NOTION_TOKEN nao configurado. Defina a variavel de ambiente ou "
            "use o .env na raiz do projeto."
        )
    return NotionClient(token=token)


def _criar_tasklist() -> TaskList:
    """Cria uma ``TaskList`` direto do ambiente (sem Django)."""

    db_id = os.environ.get("NOTION_DATABASE_ID", "").strip()
    if not db_id:
        raise NotionConfigurationError(
            "NOTION_DATABASE_ID nao configurado. Defina a variavel de ambiente "
            "ou use o .env na raiz do projeto."
        )
    return TaskList(_criar_notion_client(), db_id)


def _contexto() -> Contexto:
    return Contexto(
        criar_cliente=_criar_notion_client,
        criar_tasklist=_criar_tasklist,
        database_id=os.environ.get("NOTION_DATABASE_ID", "").strip() or None,
    )


def _ajustar_erro(exc: Exception, erro: ErroClassificado) -> ErroClassificado:
    if not isinstance(exc, NotionConfigurationError):
        return erro
    mensagem = "Servidor MCP não configurado: confira NOTION_TOKEN e NOTION_DATABASE_ID."
    return replace(erro, mensagem=mensagem)


def _ferramenta(operacao: Operacao) -> Callable[..., Any]:
    """A operacao com a credencial do ambiente."""

    return ferramenta(operacao, _contexto, _ajustar_erro)


mcp = Servidor([op for op in OPERACOES if op.mcp], _contexto, ajustar_erro=_ajustar_erro)


# ---------------------------------------------------------------------------
# Ponto de entrada
# ---------------------------------------------------------------------------


def _ler_argumentos(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Le o transporte e o conjunto de ferramentas pedidos na linha de comando."""

    parser = argparse.ArgumentParser(description="Servidor MCP do Notion.")
    parser.add_argument(
        "--transport",
        choices=("stdio", "streamable-http"),
        default="stdio",
        help="Transporte MCP (padrao: stdio).",
    )
    parser.add_argument(
        "--conjunto",
        choices=("completo", "essencial"),
        default="completo",
        help="Ferramentas anunciadas (padrao: completo).",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    """Inicia o servidor no transporte e com o conjunto escolhidos."""

    args = _ler_argumentos(argv)
    if args.conjunto == "essencial":
        for operacao in OPERACOES:
            if operacao.mcp and not operacao.essencial:
                mcp.remove_tool(operacao.nome)
    transporte: Transport = args.transport
    mcp.run(transport=transporte)


if __name__ == "__main__":
    main()
