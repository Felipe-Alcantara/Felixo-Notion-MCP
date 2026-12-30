"""Registro único de operações: cada uma declarada uma vez, para todas as bordas.

Uma operação valida a entrada, chama o caso de uso e devolve dados prontos para JSON. Ela não
sabe quem a chamou nem de quem é a credencial: isso chega no :class:`Contexto`. Os argumentos
depois do ``contexto``, com os tipos, são o contrato de entrada; a docstring é o texto que a IA
lê, e o nome da função é o da ferramenta MCP.
"""

from __future__ import annotations

import functools
import inspect
from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import Enum
from functools import cached_property
from typing import TYPE_CHECKING, Any, TypeVar

from felixo_notion_mcp import NotionClient, TaskList

if TYPE_CHECKING:
    from felixo_notion_mcp.integrations.github import GitHubClient

_F = TypeVar("_F", bound=Callable[..., Any])


def _github_do_ambiente() -> GitHubClient:
    from felixo_notion_mcp.integrations.github import GitHubClient

    return GitHubClient()


@dataclass(frozen=True)
class Contexto:
    """Em nome de quem a operação roda. A borda monta um por chamada.

    Os clientes e a tasklist só são criados no primeiro uso: uma entrada inválida é recusada sem
    exigir credencial. ``progresso`` recebe ``(feitos, total)`` das operações demoradas. Com
    ``disco=False`` quem chama não é o dono da máquina, e a operação recusa caminho de arquivo.
    """

    criar_cliente: Callable[[], NotionClient]
    criar_tasklist: Callable[[], TaskList]
    database_id: str | None = None
    criar_github: Callable[[], GitHubClient] = _github_do_ambiente
    progresso: Callable[[int, int], None] | None = None
    disco: bool = True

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


class Disponibilidade(Enum):
    """Onde a operação existe.

    ``LOCAL`` é a que lê ou grava no disco, usa uma credencial da máquina (GitHub, OpenRouter) ou
    busca um link que a pessoa informou. O servidor hospedado não a oferece.
    """

    AMBOS = "ambos"
    LOCAL = "local"


@dataclass(frozen=True)
class Operacao:
    """Uma operação e como cada borda a chama.

    ``cli`` é o comando equivalente da CLI, ou ``None`` quando não há. ``antigo`` é o nome
    ``notion.*`` que a ferramenta tinha: o servidor MCP ainda o aceita, sem o listar. Com
    ``mcp=False`` a operação serve outra borda e não tem ferramenta. ``essencial`` a põe no
    conjunto pequeno de ferramentas, para o cliente que carrega todas no contexto do modelo.
    ``so_local`` são os argumentos de disco de uma operação que, sem eles, serve aos dois modos.
    """

    efeito: Efeito
    cli: str | None
    executar: Callable[..., Any]
    antigo: str | None = None
    mcp: bool = True
    essencial: bool = False
    disponibilidade: Disponibilidade = Disponibilidade.AMBOS
    so_local: tuple[str, ...] = ()

    @property
    def nome(self) -> str:
        """Nome da ferramenta MCP: o da função, igual ao comando da CLI com ``_``."""

        return self.executar.__name__

    @property
    def assinatura(self) -> inspect.Signature:
        """Entrada e saída, sem o ``contexto`` e com os tipos já resolvidos."""

        completa = inspect.signature(self.executar, eval_str=True)
        return completa.replace(parameters=list(completa.parameters.values())[1:])

    def hospedada(self) -> Operacao:
        """A mesma operação sem os argumentos ``so_local``, que a assinatura deixa de ter."""

        if not self.so_local:
            return self
        original = self.executar

        @functools.wraps(original)
        def executar(*args: Any, **kwargs: Any) -> Any:
            return original(*args, **kwargs)

        completa = inspect.signature(original, eval_str=True)
        executar.__signature__ = completa.replace(
            parameters=[p for p in completa.parameters.values() if p.name not in self.so_local]
        )
        executar.__doc__ = (
            f"{inspect.cleandoc(original.__doc__ or '')}\n\n"
            f"Este servidor não tem: {', '.join(self.so_local)}."
        )
        return replace(self, executar=executar, so_local=())


OPERACOES: list[Operacao] = []


def operacao(
    efeito: Efeito,
    *,
    cli: str | None,
    antigo: str | None = None,
    mcp: bool = True,
    essencial: bool = False,
    disponibilidade: Disponibilidade = Disponibilidade.AMBOS,
    so_local: tuple[str, ...] = (),
) -> Callable[[_F], _F]:
    """Registra a função decorada, que recebe o ``Contexto`` como primeiro argumento."""

    def registrar(executar: _F) -> _F:
        OPERACOES.append(
            Operacao(efeito, cli, executar, antigo, mcp, essencial, disponibilidade, so_local)
        )
        return executar

    return registrar
