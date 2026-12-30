"""O log do servidor hospedado: operação, conta e duração. Nunca token, argumento nem conteúdo.

A primeira defesa é não escrever o que não deve: ninguém registra query string, argumento ou
resposta, e o traceback sai sem o texto da exceção, que pode citar o conteúdo de uma página. O
filtro de formatos de token é a segunda, para o que uma biblioteca escrever por conta própria.
"""

from __future__ import annotations

import logging
import re
import sys
import traceback
from pathlib import Path

#: O log do servidor. Quem o usa passa só operação, conta e números.
log = logging.getLogger("felixo_notion_mcp.hospedado")

_SEGREDO = re.compile(
    r"\b(?:ntn|nrt|secret|fx[acnr]|gh[a-z]|sk)[_-][\w-]{6,}"
    r"|\b(?:bearer|basic)\s+[\w.~+/=-]{6,}"
    r"|\b(?:code|state|pedido|token|code_verifier|refresh_token|access_token)=[^&\s\"']+",
    re.IGNORECASE,
)


def sem_segredos(texto: str) -> str:
    return _SEGREDO.sub("[removido]", texto)


def _onde(exc: BaseException, vistas: set[int]) -> list[str]:
    """Tipo e linhas de cada exceção da cadeia, sem a mensagem."""

    if id(exc) in vistas:
        return []
    vistas.add(id(exc))
    quadros = " > ".join(
        f"{Path(q.filename).name}:{q.lineno}:{q.name}"
        for q in traceback.extract_tb(exc.__traceback__)[-8:]
    )
    linhas = [f"  {type(exc).__name__} em {quadros or '?'}"]
    seguintes = list(exc.exceptions) if isinstance(exc, BaseExceptionGroup) else []
    for outra in [*seguintes, exc.__cause__ or exc.__context__]:
        if outra is not None:
            linhas.extend(_onde(outra, vistas))
    return linhas


class SemSegredo(logging.Formatter):
    """Formata sem o texto das exceções e apaga o que parecer token."""

    def formatException(self, ei) -> str:  # noqa: N802 - nome do logging
        return "\n".join(_onde(ei[1], set())) if ei[1] else ""

    def format(self, record: logging.LogRecord) -> str:
        return sem_segredos(super().format(record))


def configurar() -> None:
    """Manda todo log do processo para a saída padrão, por este formato."""

    saida = logging.StreamHandler(sys.stdout)
    saida.setFormatter(SemSegredo("%(asctime)s %(levelname)s %(name)s %(message)s"))
    logging.basicConfig(level=logging.WARNING, handlers=[saida], force=True)
    # A biblioteca avisa citando títulos do Notion; no servidor, só os erros dela, que não citam.
    logging.getLogger("felixo_notion_mcp").setLevel(logging.ERROR)
    log.setLevel(logging.INFO)
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)
    # A linha de acesso traz a URL inteira, com o código do OAuth.
    logging.getLogger("uvicorn.access").disabled = True
