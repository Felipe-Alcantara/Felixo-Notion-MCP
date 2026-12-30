"""OAuth da integração pública do Notion: autorizar, trocar o código, renovar e revogar.

https://developers.notion.com/docs/authorization, conferida em 30/12/2026. As rotas de OAuth pedem
``Notion-Version`` ``2026-03-11`` ou mais nova.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlencode

import requests

from felixo_notion_mcp.core.constants import NOTION_BASE_URL
from felixo_notion_mcp.core.exceptions import NotionAPIError, NotionConnectionError

_VERSAO = "2026-03-11"
#: Quem espera é uma pessoa no navegador, ou o cliente MCP com o próprio limite.
_TIMEOUT_S = 8


class OAuthRecusadoError(NotionAPIError):
    """O Notion recusou o pedido de OAuth. ``codigo`` é o do padrão (``invalid_grant``...)."""

    def __init__(self, codigo: str) -> None:
        super().__init__(f"O Notion recusou a autorização ({codigo}).")
        self.codigo = codigo


@dataclass(frozen=True)
class AppNotion:
    """As credenciais da integração pública."""

    client_id: str
    client_secret: str = field(repr=False)

    def url_de_autorizacao(self, redirect_uri: str, state: str) -> str:
        """Para onde mandar a pessoa, que escolhe no Notion as páginas liberadas."""

        parametros = {
            "client_id": self.client_id,
            "response_type": "code",
            "owner": "user",
            "redirect_uri": redirect_uri,
            "state": state,
        }
        return f"{NOTION_BASE_URL}/oauth/authorize?{urlencode(parametros)}"

    def trocar_codigo(self, codigo: str, redirect_uri: str) -> dict[str, Any]:
        """``access_token``, ``refresh_token``, ``bot_id``, ``workspace_name`` e ``owner``."""

        return self._postar(
            "/oauth/token",
            {"grant_type": "authorization_code", "code": codigo, "redirect_uri": redirect_uri},
        )

    def renovar(self, refresh_token: str) -> dict[str, Any]:
        """Um par novo de tokens. O antigo não deve mais ser usado."""

        return self._postar(
            "/oauth/token", {"grant_type": "refresh_token", "refresh_token": refresh_token}
        )

    def revogar(self, token: str) -> None:
        """Desfaz a autorização no Notion."""

        self._postar("/oauth/revoke", {"token": token})

    def _postar(self, rota: str, corpo: dict[str, str]) -> dict[str, Any]:
        """Uma tentativa só: o código e o refresh são de uso único.

        O corpo da resposta não vai para a exceção, porque pode trazer token.
        """

        try:
            resposta = requests.post(
                f"{NOTION_BASE_URL}{rota}",
                json=corpo,
                auth=(self.client_id, self.client_secret),
                headers={"Notion-Version": _VERSAO, "Accept": "application/json"},
                timeout=_TIMEOUT_S,
            )
            dados = resposta.json()
        except requests.RequestException:
            raise NotionConnectionError("Falha ao falar com o Notion.") from None
        if resposta.status_code >= 500:
            raise NotionConnectionError("O Notion está indisponível.")
        if resposta.status_code >= 400:
            # O padrão usa ``error``; a referência da API mostra ``code``.
            raise OAuthRecusadoError(str(dados.get("error") or dados.get("code") or "erro")[:40])
        return dados
