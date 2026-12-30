"""Operações do produto, das quais as bordas são geradas (veja ``registro.py``)."""

from felixo_notion_mcp.api.operations import (  # noqa: F401 - importar o módulo registra
    biblioteca,
    conteudo,
    databases,
    github,
    registro_diario,
    relatorios,
    tarefas,
    workspace,
)
from felixo_notion_mcp.api.operations.registro import (
    OPERACOES,
    Contexto,
    Disponibilidade,
    Efeito,
    Operacao,
)

__all__ = ["OPERACOES", "Contexto", "Disponibilidade", "Efeito", "Operacao"]
