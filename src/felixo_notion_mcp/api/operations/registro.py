"""Registro único de operações: cada uma declarada uma vez, para todas as bordas.

Uma operação valida a entrada, chama o caso de uso e devolve dados prontos para JSON. Ela não
sabe quem a chamou nem de quem é a credencial: isso chega no :class:`Contexto`. Os argumentos
depois do ``contexto``, com os tipos, são o contrato de entrada; a docstring é o texto que a IA lê.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from functools import cached_property
from typing import Any, TypeVar

from felixo_notion_mcp import NotionClient, TaskList

_F = TypeVar("_F", bound=Callable[..., Any])


@dataclass(frozen=True)
class Contexto:
    """Em nome de quem a operação roda. A borda monta um por chamada.

    O cliente e a tasklist só são criados no primeiro uso: uma entrada inválida é recusada sem
    exigir credencial.
    """

    criar_cliente: Callable[[], NotionClient]
    criar_tasklist: Callable[[], TaskList]
    database_id: str | None = None

    @cached_property
    def cliente(self) -> NotionClient:
        return self.criar_cliente()

    @cached_property
    def tasklist(self) -> TaskList:
        return self.criar_tasklist()


class Efeito(Enum):
    """O que a operação faz com os dados. ``ALTERACAO`` e ``DESTRUTIVA`` são idempotentes."""

    LEITURA = "leitura"
    CRIACAO = "criacao"
    ALTERACAO = "alteracao"
    DESTRUTIVA = "destrutiva"


@dataclass(frozen=True)
class Operacao:
    """Uma operação e como cada borda a chama.

    ``mcp`` é o nome da ferramenta, ou ``None`` enquanto a operação não tem uma. ``cli`` é o
    comando equivalente da CLI, ou ``None`` quando não há.
    """

    mcp: str | None
    efeito: Efeito
    cli: str | None
    executar: Callable[..., Any]

    @property
    def assinatura(self) -> inspect.Signature:
        """Entrada e saída, sem o ``contexto`` e com os tipos já resolvidos."""

        completa = inspect.signature(self.executar, eval_str=True)
        return completa.replace(parameters=list(completa.parameters.values())[1:])


OPERACOES: list[Operacao] = []


def operacao(mcp: str | None, efeito: Efeito, *, cli: str | None) -> Callable[[_F], _F]:
    """Registra a função decorada, que recebe o ``Contexto`` como primeiro argumento."""

    def registrar(executar: _F) -> _F:
        OPERACOES.append(Operacao(mcp, efeito, cli, executar))
        return executar

    return registrar
