"""Avisos que precisam chegar a quem pediu, e não só ao log.

Um aviso nasce fundo (o cliente do Notion vê que a consulta foi cortada) e interessa a quem lê a
resposta (a CLI, o modelo atrás do MCP). A borda abre :func:`coletar_avisos` em volta da chamada, e
o que for avisado ali dentro cai na lista dela. Sem ninguém coletando, sobra o log.

shortcut: thread aberta pelo serviço não herda a coleta, e o aviso dela fica só no log; copie o
contexto (``contextvars.copy_context``) quando uma dessas precisar avisar.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from felixo_notion_mcp.core.logging import get_logger

_coleta: ContextVar[list[str] | None] = ContextVar("avisos", default=None)


@contextmanager
def coletar_avisos() -> Iterator[list[str]]:
    """Junta os avisos dados dentro do bloco, sem repetir."""

    avisos: list[str] = []
    ficha = _coleta.set(avisos)
    try:
        yield avisos
    finally:
        _coleta.reset(ficha)


def avisar(texto: str) -> None:
    """Registra no log e entrega a quem estiver coletando."""

    get_logger().warning(texto)
    avisos = _coleta.get()
    if avisos is not None and texto not in avisos:
        avisos.append(texto)
