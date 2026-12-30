"""O servidor de autorização: o que o Claude exige e o que um atacante tentaria."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from django.db import connections
from django.utils import timezone
from tests.hospedado.fluxo import CLAUDE, autorizar, consentir, registrar, renovar, trocar

from felixo_notion_mcp.api.hospedado.oauth import Pedido, aprovar
from felixo_notion_mcp.repositories.hospedado import autorizacoes
from felixo_notion_mcp.repositories.hospedado.models import Autorizacao, ClienteOAuth, TokenOAuth


@pytest.fixture
def cliente(http) -> str:
    return registrar(http).json()["client_id"]


@pytest.fixture
def codigo(http, config, cliente, ana) -> str:
    return consentir(config, autorizar(http, cliente), ana)["code"]


@pytest.fixture
def tokens(http, cliente, codigo) -> dict:
    return trocar(http, cliente, codigo).json()


# -- O que o claude.ai exige -------------------------------------------------------------


def test_sem_credencial_401_aponta_a_descoberta(mcp):
    resposta = mcp(None, "tools/list")

    assert resposta.status_code == 401
    assert (
        'resource_metadata="https://mcp.exemplo.com/.well-known/oauth-protected-resource/mcp"'
        in resposta.headers["www-authenticate"]
    )
    assert resposta.headers["www-authenticate"].startswith("Bearer ")


@pytest.mark.parametrize("sufixo", ["", "/mcp"])
def test_descoberta_do_recurso(http, sufixo):
    dados = http.get(f"/.well-known/oauth-protected-resource{sufixo}").json()

    assert dados["resource"] == "https://mcp.exemplo.com/mcp"
    assert dados["authorization_servers"] == ["https://mcp.exemplo.com"]


def test_descoberta_do_servidor_de_autorizacao(http):
    dados = http.get("/.well-known/oauth-authorization-server").json()

    assert dados["issuer"] == "https://mcp.exemplo.com"
    assert dados["code_challenge_methods_supported"] == ["S256"]
    assert dados["token_endpoint_auth_methods_supported"] == ["none"]
    assert dados["registration_endpoint"] == "https://mcp.exemplo.com/register"
    assert dados["authorization_response_iss_parameter_supported"] is True


def test_fluxo_inteiro_ate_a_ferramenta(http, config, cliente, ana, chamar, api_do_notion):
    volta = consentir(config, autorizar(http, cliente), ana)
    assert volta["state"] == "estado-do-cliente"
    assert volta["iss"] == "https://mcp.exemplo.com"

    resposta = trocar(http, cliente, volta["code"])
    assert resposta.headers["cache-control"] == "no-store"
    dados = resposta.json()
    assert dados["token_type"] == "Bearer" and dados["expires_in"] == 3600

    chamar(dados["access_token"], "schema", database_id="db")
    assert api_do_notion.tokens() == {"ntn_acesso_ana"}


def test_refresh_devolve_um_par_novo_que_funciona(http, cliente, tokens, mcp):
    novos = renovar(http, cliente, tokens["refresh_token"]).json()

    assert novos["refresh_token"] != tokens["refresh_token"]
    assert mcp(novos["access_token"], "tools/list").status_code == 200


def test_cliente_pede_segredo_e_recebe_registro_publico(http):
    dados = registrar(http, token_endpoint_auth_method="client_secret_post").json()

    assert dados["token_endpoint_auth_method"] == "none"
    assert "client_secret" not in dados and "client_secret_expires_at" not in dados


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "[::1]"])
def test_loopback_do_claude_code_vale_em_qualquer_porta(http, config, ana, host):
    cliente = registrar(http, f"http://{host}/callback").json()["client_id"]

    resposta = autorizar(http, cliente, f"http://{host}:3118/callback")
    volta = consentir(config, resposta, ana)
    troca = trocar(http, cliente, volta["code"], redirect_uri=f"http://{host}:3118/callback")
    assert troca.status_code == 200


# -- Redirect aberto ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "destino",
    [
        "https://mal.exemplo/callback",
        "https://claude.ai.mal.exemplo/api/mcp/auth_callback",
        "https://claude.ai/api/mcp/auth_callback/../../../outra",
        "https://claude.ai/api/mcp/auth_callback?x=1",
        "https://claude.ai@mal.exemplo/api/mcp/auth_callback",
        "http://claude.ai/api/mcp/auth_callback",
        "http://localhost@mal.exemplo/callback",
        "http://localhost:80@mal.exemplo/callback",
        "http://localhost.mal.exemplo/callback",
        "http://127.0.0.1.mal.exemplo/callback",
        "https://localhost/callback",
        "http://10.0.0.1/callback",
        "javascript:alert(1)",
    ],
)
def test_registro_so_aceita_destino_conhecido(http, destino):
    resposta = registrar(http, destino)

    assert resposta.status_code == 400
    assert ClienteOAuth.objects.count() == 0


def test_destino_bom_nao_leva_o_ruim_junto(http):
    assert registrar(http, CLAUDE, "https://mal.exemplo/cb").status_code == 400


def test_autorizar_com_destino_nao_registrado_nao_redireciona(http, cliente):
    resposta = autorizar(http, cliente, "http://localhost:3118/callback")

    assert resposta.status_code == 400
    assert "location" not in resposta.headers


def test_loopback_nao_troca_de_caminho_nem_de_host(http):
    cliente = registrar(http, "http://localhost/callback").json()["client_id"]

    for outro in ("http://localhost:1/outro", "http://127.0.0.1:1/callback"):
        assert autorizar(http, cliente, outro).status_code == 400


def test_destino_tirado_da_lista_para_de_valer(http, config, cliente, ana):
    resposta = autorizar(http, cliente)
    assinado = parse_qs(urlsplit(resposta.headers["location"]).query)["pedido"][0]

    sem_claude = replace(config, redirects=())
    assert aprovar(sem_claude, Pedido.ler(assinado), ana[0], str(ana[1].pk)) is None


# -- Código ------------------------------------------------------------------------------


def test_codigo_vale_uma_vez_e_o_segundo_uso_derruba_os_tokens(
    http, cliente, codigo, tokens, mcp
):
    assert mcp(tokens["access_token"], "tools/list").status_code == 200

    repetido = trocar(http, cliente, codigo)
    assert (repetido.status_code, repetido.json()["error"]) == (400, "invalid_grant")
    assert mcp(tokens["access_token"], "tools/list").status_code == 401


def _ao_mesmo_tempo(funcao, texto) -> list:
    """O que quatro pedidos simultâneos com o mesmo segredo recebem."""

    def uma(_):
        try:
            return funcao(texto)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(4) as varias:
        return [par for par in varias.map(uma, range(4)) if par]


def test_codigo_e_refresh_em_corrida_valem_uma_vez_e_derrubam_tudo(http, config, cliente, ana):
    for _ in range(5):
        codigo = consentir(config, autorizar(http, cliente), ana)["code"]
        assert len(_ao_mesmo_tempo(autorizacoes.trocar_codigo, codigo)) == 1
        assert Autorizacao.objects.count() == 0

        outro = consentir(config, autorizar(http, cliente), ana)["code"]
        refresh = autorizacoes.trocar_codigo(outro).renovacao
        assert len(_ao_mesmo_tempo(autorizacoes.renovar, refresh)) == 1
        assert Autorizacao.objects.count() == 0


def test_codigo_vencido(http, cliente, codigo):
    Autorizacao.objects.update(codigo_expira_em=timezone.now() - timedelta(seconds=1))

    assert trocar(http, cliente, codigo).json()["error"] == "invalid_grant"
    assert TokenOAuth.objects.count() == 0


def test_codigo_interceptado_nao_serve_sem_o_verificador(http, cliente, codigo):
    assert trocar(http, cliente, codigo, code_verifier="x" * 64).json()["error"] == "invalid_grant"
    assert trocar(http, cliente, codigo, code_verifier=None).status_code == 400
    assert TokenOAuth.objects.count() == 0


def test_codigo_nao_serve_a_outro_cliente(http, codigo):
    outro = registrar(http).json()["client_id"]

    assert trocar(http, outro, codigo).json()["error"] == "invalid_grant"
    # Nem queima o código do cliente certo.
    assert Autorizacao.objects.filter(codigo_usado=False).count() == 1


def test_codigo_com_outro_redirect(http, cliente, codigo):
    outro = trocar(http, cliente, codigo, redirect_uri="http://localhost/callback")

    assert outro.status_code == 400


@pytest.mark.parametrize(
    "mudanca",
    [{"code_challenge_method": "plain"}, {"code_challenge": None}, {"code_challenge": "curto"}],
)
def test_sem_pkce_s256_nao_ha_consentimento(http, cliente, mudanca):
    destino = autorizar(http, cliente, **mudanca).headers["location"]

    assert destino.startswith(CLAUDE) and "error=invalid_request" in destino
    assert "iss=https" in destino


def test_token_nao_se_pede_para_outro_servidor(http, cliente):
    resposta = autorizar(http, cliente, resource="https://outro.exemplo/mcp")

    assert "error=invalid_target" in resposta.headers["location"]


# -- Refresh -----------------------------------------------------------------------------


def test_refresh_repetido_derruba_a_autorizacao_inteira(http, cliente, tokens, mcp):
    novos = renovar(http, cliente, tokens["refresh_token"]).json()

    repetido = renovar(http, cliente, tokens["refresh_token"])
    assert (repetido.status_code, repetido.json()["error"]) == (400, "invalid_grant")
    # Nem quem copiou nem o dono seguem: a pessoa consente de novo.
    assert mcp(novos["access_token"], "tools/list").status_code == 401
    assert renovar(http, cliente, novos["refresh_token"]).json()["error"] == "invalid_grant"


def test_refresh_vencido_e_invalid_grant(http, cliente, tokens):
    TokenOAuth.objects.update(expira_em=timezone.now() - timedelta(seconds=1))

    assert renovar(http, cliente, tokens["refresh_token"]).json()["error"] == "invalid_grant"


def test_refresh_nao_serve_a_outro_cliente(http, tokens):
    outro = registrar(http).json()["client_id"]

    assert renovar(http, outro, tokens["refresh_token"]).json()["error"] == "invalid_grant"
    assert Autorizacao.objects.count() == 1


def test_acesso_vence(tokens, mcp):
    TokenOAuth.objects.update(expira_em=timezone.now() - timedelta(seconds=1))

    assert mcp(tokens["access_token"], "tools/list").status_code == 401


@pytest.mark.parametrize("qual", ["access_token", "refresh_token"])
def test_revogar_derruba_acesso_e_refresh(http, cliente, tokens, mcp, qual):
    outro = registrar(http).json()["client_id"]
    assert http.post("/revoke", data={"client_id": outro, "token": tokens[qual]}).is_success
    assert mcp(tokens["access_token"], "tools/list").status_code == 200

    assert http.post("/revoke", data={"client_id": cliente, "token": tokens[qual]}).is_success
    assert mcp(tokens["access_token"], "tools/list").status_code == 401
    assert renovar(http, cliente, tokens["refresh_token"]).status_code == 400


def test_revogar_token_desconhecido_e_200_e_sem_token_e_400(http, cliente):
    assert http.post("/revoke", data={"client_id": cliente, "token": "fxa_x"}).status_code == 200
    assert http.post("/revoke", data={"client_id": cliente}).status_code == 400


def test_refresh_nao_abre_o_mcp(tokens, mcp):
    assert mcp(tokens["refresh_token"], "tools/list").status_code == 401


# -- Consentimento -----------------------------------------------------------------------


def test_pedido_alterado_ou_velho_nao_se_le(http, cliente, monkeypatch):
    destino = autorizar(http, cliente).headers["location"]
    assinado = parse_qs(urlsplit(destino).query)["pedido"][0]

    assert Pedido.ler(assinado).destino == "claude.ai"
    assert Pedido.ler(assinado[:-2] + "xx") is None
    monkeypatch.setattr("felixo_notion_mcp.api.hospedado.oauth.PEDIDO_VALE_S", -1)
    assert Pedido.ler(assinado) is None


def test_bia_nao_consente_com_a_conexao_da_ana(http, config, cliente, ana, bia):
    destino = autorizar(http, cliente).headers["location"]
    pedido = Pedido.ler(parse_qs(urlsplit(destino).query)["pedido"][0])

    assert aprovar(config, pedido, bia[0], str(ana[1].pk)) is None
    assert Autorizacao.objects.count() == 0


# -- Registro em massa -------------------------------------------------------------------


def test_registro_tem_limite_por_ip(http):
    respostas = [registrar(http).status_code for _ in range(31)]

    assert respostas == [201] * 30 + [429]


def test_registro_grande_e_recusado_antes_de_ler(http):
    assert registrar(http, client_name="x" * 70_000).status_code == 413
    assert registrar(http, *[f"http://localhost/{i}" for i in range(6)]).status_code == 400


def test_nome_do_cliente_e_guardado_curto_e_sem_controle(http):
    registrar(http, client_name="Claude\n\x1b[31m" + "x" * 500)

    nome = ClienteOAuth.objects.get().nome
    assert len(nome) <= 100 and nome.isprintable()


def test_cliente_sem_uso_some_e_o_autorizado_fica(http, tokens):
    usado = ClienteOAuth.objects.get()
    parado = registrar(http).json()["client_id"]
    ClienteOAuth.objects.update(criado_em=timezone.now() - timedelta(days=2))

    autorizacoes.limpar_vencidos()

    assert list(ClienteOAuth.objects.values_list("pk", flat=True)) == [usado.pk]
    assert parado != usado.pk
