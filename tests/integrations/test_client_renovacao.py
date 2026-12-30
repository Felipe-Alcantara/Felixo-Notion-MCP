"""Token recusado com 401: o cliente pede um novo a quem o criou e repete uma vez."""

from __future__ import annotations

import pytest
import responses

from felixo_notion_mcp import NotionClient, NotionHTTPError
from felixo_notion_mcp.core.constants import NOTION_BASE_URL

URL = f"{NOTION_BASE_URL}/blocks/b1"


@responses.activate
def test_401_renova_e_repete_com_o_token_novo():
    responses.get(URL, status=401, json={"code": "unauthorized"})
    responses.get(URL, json={"id": "b1"})
    recusados = []

    def renovar(token):
        recusados.append(token)
        return "ntn_novo"

    cliente = NotionClient(token="ntn_velho", renovar_token=renovar)

    assert cliente._request_json(method="GET", path="/blocks/b1", idempotente=True)["id"] == "b1"
    assert recusados == ["ntn_velho"]
    enviados = [c.request.headers["Authorization"] for c in responses.calls]
    assert enviados == ["Bearer ntn_velho", "Bearer ntn_novo"]


@responses.activate
def test_segundo_401_sobe_sem_insistir():
    responses.get(URL, status=401, json={"code": "unauthorized"})
    cliente = NotionClient(token="ntn_velho", renovar_token=lambda _token: "ntn_novo")

    with pytest.raises(NotionHTTPError):
        cliente._request_json(method="GET", path="/blocks/b1", idempotente=True)
    assert len(responses.calls) == 2


@responses.activate
def test_sem_quem_renove_o_401_sobe_na_primeira():
    responses.get(URL, status=401, json={"code": "unauthorized"})

    with pytest.raises(NotionHTTPError):
        NotionClient(token="ntn_velho")._request_json(
            method="GET", path="/blocks/b1", idempotente=True
        )
    assert len(responses.calls) == 1
