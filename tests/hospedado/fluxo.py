"""Os passos do OAuth, como um cliente MCP e a pessoa os fariam."""

from __future__ import annotations

import base64
import hashlib
from urllib.parse import parse_qs, parse_qsl, urlsplit

from felixo_notion_mcp.api.hospedado.oauth import Pedido, aprovar

CLAUDE = "https://claude.ai/api/mcp/auth_callback"
VERIFICADOR = "v" * 64
DESAFIO = (
    base64.urlsafe_b64encode(hashlib.sha256(VERIFICADOR.encode()).digest()).decode().rstrip("=")
)


def registrar(http, *redirects, **mais):
    corpo = {"client_name": "Claude", "redirect_uris": list(redirects or [CLAUDE]), **mais}
    return http.post("/register", json=corpo)


def autorizar(http, client_id, redirect=CLAUDE, **mais):
    parametros = {
        "client_id": client_id,
        "redirect_uri": redirect,
        "response_type": "code",
        "code_challenge": DESAFIO,
        "code_challenge_method": "S256",
        "state": "estado-do-cliente",
        "resource": "https://mcp.exemplo.com/mcp",
        **mais,
    }
    return http.get("/authorize", params={k: v for k, v in parametros.items() if v is not None})


def consentir(config, resposta, dono) -> dict[str, str]:
    """A pessoa aprova na tela; devolve o que o cliente recebe no redirect."""

    assinado = parse_qs(urlsplit(resposta.headers["location"]).query)["pedido"][0]
    volta = aprovar(config, Pedido.ler(assinado), dono[0], str(dono[1].pk))
    return dict(parse_qsl(urlsplit(volta).query))


def trocar(http, client_id, codigo, **mais):
    corpo = {
        "grant_type": "authorization_code",
        "client_id": client_id,
        "code": codigo,
        "redirect_uri": CLAUDE,
        "code_verifier": VERIFICADOR,
        **mais,
    }
    return http.post("/token", data=corpo)


def renovar(http, client_id, token):
    corpo = {"grant_type": "refresh_token", "client_id": client_id, "refresh_token": token}
    return http.post("/token", data=corpo)
