"""Como os segredos vão para o banco: cifrados (os do Notion) ou só como hash (os nossos)."""

from __future__ import annotations

import hashlib
import json
import secrets
from typing import Any

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from django.conf import settings

from felixo_notion_mcp.core.exceptions import NotionSyncError

PREFIXO_CHAVE = "fxn_"
PREFIXO_ACESSO = "fxa_"
PREFIXO_RENOVACAO = "fxr_"
PREFIXO_CODIGO = "fxc_"


class CredencialIlegivelError(NotionSyncError):
    """A chave de cifragem mudou, o texto foi alterado ou é de outra linha."""


def _cofre() -> MultiFernet:
    """A primeira chave cifra; todas decifram. Trocar a chave é pôr a nova na frente."""

    return MultiFernet([Fernet(chave) for chave in settings.CHAVES_DE_CIFRAGEM])


def cifrar(dono: object, segredo: dict[str, Any]) -> str:
    """Cifra o segredo junto do ``dono``, para que não sirva copiado para outra linha."""

    return _cofre().encrypt(json.dumps({"dono": str(dono), **segredo}).encode()).decode()


def decifrar(dono: object, texto: str) -> dict[str, Any]:
    """O segredo de :func:`cifrar`.

    Raises:
        CredencialIlegivelError: Não dá para abrir, ou não é deste ``dono``.
    """

    try:
        dados = json.loads(_cofre().decrypt(texto.encode()))
    except InvalidToken:
        dados = {}
    if dados.pop("dono", None) != str(dono):
        raise CredencialIlegivelError("A credencial guardada desta conexão não pôde ser lida.")
    return dados


def novo_segredo(prefixo: str) -> str:
    """Um token aleatório de 256 bits, com o prefixo que diz o que ele é."""

    return prefixo + secrets.token_urlsafe(32)


def resumo(segredo: str) -> str:
    """O que se guarda de um segredo nosso.

    SHA-256 puro basta: com 256 bits aleatórios não há dicionário nem força bruta que o alcance.
    """

    return hashlib.sha256(segredo.encode()).hexdigest()
