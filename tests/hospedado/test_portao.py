"""O portão: host, credencial na URL, ritmo por IP, corpo e cabeçalhos."""

from __future__ import annotations

import pytest

from felixo_notion_mcp.api.hospedado import limites, portao


def test_saude_responde_ate_para_outro_host(http):
    resposta = http.get("/saude", headers={"host": "healthcheck.railway.app"})

    assert (resposta.status_code, resposta.json()) == (200, {"status": "ok"})


@pytest.mark.parametrize("rota", ["/", "/mcp", "/authorize", "/token"])
def test_host_forjado_e_recusado(http, rota):
    assert http.get(rota, headers={"host": "mal.exemplo"}).status_code == 400


@pytest.mark.parametrize(
    "query",
    [
        "token=abc",
        "Token=abc",
        "access_token=x",
        "api_key=x",
        "apiKey=x",
        "authorization=Bearer%20x",
        "qualquer=ntn_1234567890abcdef",
        "x=fxn_1234567890abcdef",
        "token",
    ],
)
def test_credencial_na_url_e_recusada_mesmo_com_cabecalho_bom(http, query):
    resposta = http.post(
        f"/mcp?{query}", headers={"authorization": "Bearer ntn_de_quem_nao_tem_conta"}, json={}
    )

    assert resposta.status_code == 400
    assert "URL" in resposta.json()["error_description"]


def test_query_do_oauth_nao_e_confundida_com_credencial(http):
    # ``sk-`` no meio de um desafio aleatório é coincidência.
    resposta = http.get("/authorize?code_challenge=abc-sk-abcdefghij&state=ntn_1234567890&code=1")

    assert "Credencial" not in resposta.text


def test_ritmo_por_ip(http, monkeypatch):
    respostas = [http.get("/authorize").status_code for _ in range(241)]

    assert 429 not in respostas[:240]
    assert respostas[240] == 429
    # O limite de uma parte não fecha a outra.
    assert http.get("/saude").status_code == 200
    assert http.get("/.well-known/oauth-authorization-server").status_code == 200


def test_repasse_tem_limite_por_ip_mesmo_trocando_de_chave(http):
    def pedir(n):
        cabecalhos = {"authorization": f"Bearer ntn_chave_numero_{n:04}"}
        return http.post("/mcp", headers=cabecalhos, json={}).status_code

    respostas = [pedir(n) for n in range(61)]
    assert 429 not in respostas[:60] and respostas[60] == 429
    # Quem usa conta não paga pelo repasse.
    assert http.post("/mcp", headers={"authorization": "Bearer fxn_x"}, json={}).status_code == 401


def test_repasse_tem_limite_no_total_mesmo_trocando_de_ip(http, monkeypatch):
    monkeypatch.setenv("RAILWAY_ENVIRONMENT_NAME", "production")

    def pedir(n):
        cabecalhos = {
            "authorization": "Bearer ntn_uma_chave_qualquer",
            "x-real-ip": f"192.0.2.{n % 250}",
        }
        return http.post("/mcp", headers=cabecalhos, json={}).status_code

    respostas = [pedir(n) for n in range(301)]
    assert 429 not in respostas[:300] and respostas[300] == 429


def test_corpo_grande_fora_do_mcp_e_recusado(http):
    assert http.post("/token", content=b"x" * 70_000).status_code == 413


def test_cabecalhos_de_seguranca_em_tudo(http):
    for rota in ("/saude", "/mcp", "/nao-existe", "/.well-known/oauth-authorization-server"):
        cabecalhos = http.get(rota).headers
        assert "frame-ancestors 'none'" in cabecalhos["content-security-policy"]
        assert cabecalhos["x-content-type-options"] == "nosniff"
        assert "cache-control" in cabecalhos


@pytest.mark.parametrize("no_railway", [True, False])
def test_ip_do_cabecalho_so_vale_atras_da_borda(monkeypatch, no_railway):
    if no_railway:
        monkeypatch.setenv("RAILWAY_ENVIRONMENT_NAME", "production")
    else:
        monkeypatch.delenv("RAILWAY_ENVIRONMENT_NAME", raising=False)
    scope = {
        "type": "http",
        "client": ("198.51.100.1", 1),
        "headers": [(b"x-real-ip", b"203.0.113.9"), (b"x-forwarded-for", b"192.0.2.1")],
    }

    assert portao.ip_de(scope) == ("203.0.113.9" if no_railway else "198.51.100.1")


def test_ipv6_conta_pela_rede_da_pessoa():
    def ip(endereco):
        return portao.ip_de({"type": "http", "client": (endereco, 1), "headers": []})

    assert ip("2001:db8:1:2::1") == ip("2001:db8:1:2:ffff::9") != ip("2001:db8:1:3::1")
    assert ip("lixo") == "desconhecido"


def test_ritmo_esquece_a_janela_velha(monkeypatch):
    agora = [0.0]
    monkeypatch.setattr(limites.time, "monotonic", lambda: agora[0])
    ritmo = limites.Ritmo(1)

    assert ritmo.permite("a") and not ritmo.permite("a") and ritmo.permite("b")
    agora[0] = 60.0
    assert ritmo.permite("a")
    assert len(ritmo._usos) == 1
