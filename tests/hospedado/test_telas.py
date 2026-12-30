"""As telas: quem entra, quem vê o quê e o que um site de fora não consegue fazer."""

from __future__ import annotations

import re
from dataclasses import replace
from html import unescape
from urllib.parse import parse_qs, parse_qsl, urlsplit

import pytest
from django.conf import settings
from django.test import Client, override_settings
from tests.hospedado.fluxo import autorizar, registrar, trocar

from felixo_notion_mcp.repositories.hospedado import cifra, contas
from felixo_notion_mcp.repositories.hospedado.models import (
    Autorizacao,
    ChavePessoal,
    Conexao,
    Conta,
)

SITE = "https://mcp.exemplo.com"


class Navegador:
    """Um navegador com cookies, que preenche o CSRF como a página faria."""

    def __init__(self) -> None:
        self.http = Client(
            enforce_csrf_checks=True,
            HTTP_HOST="mcp.exemplo.com",
            HTTP_X_FORWARDED_PROTO="https",
        )

    def abrir(self, url: str):
        return self.http.get(url)

    def enviar(self, url: str, dados: dict | None = None):
        inicio = self.http.get("/").content.decode()
        token = re.search(r'csrfmiddlewaretoken" value="([^"]+)"', inicio)[1]
        return self.http.post(
            url, {**(dados or {}), "csrfmiddlewaretoken": token}, HTTP_ORIGIN=SITE
        )

    def entrar(self, pessoa: str, proximo: str = "/conexoes"):
        ida = self.enviar("/entrar", {"proximo": proximo})
        state = parse_qs(urlsplit(ida["Location"]).query)["state"][0]
        return self.abrir(f"/notion/retorno?code={pessoa}&state={state}")


@pytest.fixture
def navegador(notion):
    return Navegador


@pytest.fixture
def da_ana(navegador):
    aba = navegador()
    assert aba.entrar("ana")["Location"] == "/conexoes"
    return aba


@pytest.fixture
def da_bia(navegador):
    aba = navegador()
    aba.entrar("bia")
    return aba


# -- Entrar ------------------------------------------------------------------------------


def test_entrar_manda_ao_notion_com_o_que_ele_exige(navegador):
    destino = navegador().enviar("/entrar")["Location"]

    assert destino.startswith("https://api.notion.com/v1/oauth/authorize?")
    parametros = dict(parse_qsl(urlsplit(destino).query))
    assert parametros.pop("state")
    assert parametros == {
        "client_id": "cliente-notion",
        "response_type": "code",
        "owner": "user",
        "redirect_uri": f"{SITE}/notion/retorno",
    }


def test_estranho_ve_que_e_por_convite_e_nada_fica(navegador):
    resposta = navegador().entrar("carlos")

    assert resposta.status_code == 403
    assert "só aceita convidados" in resposta.content.decode()
    assert Conta.objects.count() == 0


@pytest.mark.parametrize("state", ["", "inventado"])
def test_retorno_sem_o_state_da_sessao_nao_entra(navegador, notion, state):
    aba = navegador()
    aba.enviar("/entrar")

    assert aba.abrir(f"/notion/retorno?code=ana&state={state}").status_code == 400
    assert notion.pedidos == []


def test_state_de_uma_sessao_nao_serve_em_outra_nem_duas_vezes(navegador):
    ana, vitima = navegador(), navegador()
    ida = ana.enviar("/entrar")
    state = parse_qs(urlsplit(ida["Location"]).query)["state"][0]
    volta = f"/notion/retorno?code=ana&state={state}"

    assert vitima.abrir(volta).status_code == 400
    assert ana.abrir(volta).status_code == 302
    assert ana.abrir(volta).status_code == 400


def test_cancelar_no_notion_volta_com_aviso(navegador, notion):
    aba = navegador()
    state = parse_qs(urlsplit(aba.enviar("/entrar")["Location"]).query)["state"][0]

    resposta = aba.abrir(f"/notion/retorno?error=access_denied&state={state}")
    assert "não autorizou" in resposta.content.decode()
    assert notion.pedidos == []


@pytest.mark.parametrize(
    "destino",
    ["https://mal.exemplo", "//mal.exemplo", "/\\mal.exemplo", "javascript:alert(1)", "mal", ""],
)
def test_proximo_de_fora_do_site_e_ignorado(navegador, destino):
    assert navegador().entrar("ana", destino)["Location"] == "/conexoes"


def test_sem_integracao_configurada_a_entrada_explica(navegador):
    with override_settings(HOSPEDADO=replace(settings.HOSPEDADO, notion_client_id="")):
        assert navegador().enviar("/entrar").status_code == 503


# -- Sessão ------------------------------------------------------------------------------


@pytest.mark.parametrize("tela", ["/conexoes", "/chaves"])
def test_tela_da_conta_pede_para_entrar(navegador, tela):
    resposta = navegador().abrir(tela)

    assert resposta.status_code == 302
    assert resposta["Location"] == f"/?proximo=%2F{tela[1:]}"


def test_cookie_de_sessao_protegido(da_ana):
    cookie = da_ana.http.cookies["__Host-sessao"]

    assert cookie["secure"] and cookie["httponly"] and cookie["samesite"] == "Lax"
    assert cookie["path"] == "/" and not cookie["domain"]


def test_sair_derruba_tambem_a_copia_do_cookie(da_ana, navegador):
    copia = navegador()
    copia.http.cookies["__Host-sessao"] = da_ana.http.cookies["__Host-sessao"].value
    assert copia.abrir("/conexoes").status_code == 200

    da_ana.enviar("/sair")
    assert copia.abrir("/conexoes").status_code == 302


def test_sair_da_lista_de_convidados_fecha_a_sessao(da_ana):
    with override_settings(
        HOSPEDADO=replace(settings.HOSPEDADO, convidados=frozenset({"bia@exemplo.com"}))
    ):
        assert da_ana.abrir("/conexoes").status_code == 302


@pytest.mark.parametrize(
    "rota", ["/entrar", "/sair", "/chaves", "/conexoes/chave", "/conta/apagar"]
)
def test_post_de_outro_site_e_recusado(da_ana, rota):
    resposta = da_ana.http.post(rota, {"confirmo": "sim"}, HTTP_ORIGIN="https://mal.exemplo")

    assert resposta.status_code == 403
    assert Conta.objects.count() == 1


# -- Uma pessoa não alcança a outra --------------------------------------------------------


def test_bia_nao_ve_nem_mexe_no_que_e_da_ana(da_ana, da_bia, notion):
    conta = Conta.objects.get(email="ana@exemplo.com")
    conexao = conta.conexoes.get()
    chave, _ = contas.criar_chave(conta, conexao.pk, "Claude Code")

    for tela in ("/conexoes", "/chaves"):
        texto = da_bia.abrir(tela).content.decode()
        assert "Workspace de ana" not in texto and str(conexao.pk) not in texto
    da_bia.enviar(f"/conexoes/{conexao.pk}/desconectar")
    da_bia.enviar(f"/conexoes/{conexao.pk}/database", {"database": "a" * 32})
    da_bia.enviar(f"/chaves/{chave.pk}/revogar")
    assert da_bia.enviar("/chaves", {"conexao": conexao.pk, "nome": "x"}).status_code == 400

    conexao.refresh_from_db()
    assert conexao.database_tarefas == ""
    assert list(ChavePessoal.objects.values_list("pk", flat=True)) == [chave.pk]


# -- Conexões e chaves ---------------------------------------------------------------------


def test_chave_nova_aparece_uma_vez_e_funciona(da_ana, chamar, api_do_notion):
    conexao = Conexao.objects.get()
    resposta = da_ana.enviar("/chaves", {"conexao": conexao.pk, "nome": "Claude Code"})

    chave = re.search(r"fxn_[\w-]{40,}", resposta.content.decode())[0]
    assert chave not in da_ana.abrir("/chaves").content.decode()
    assert not chamar(chave, "schema", database_id="db").get("isError")


def test_colar_chave_de_integracao(da_ana, monkeypatch):
    bot = {"id": "bot-interno", "bot": {"workspace_name": "Empresa <b>"}}
    monkeypatch.setattr(
        "felixo_notion_mcp.api.hospedado.credenciais.ClienteHospedado.quem_sou", lambda _s: bot
    )
    da_ana.enviar("/conexoes/chave", {"chave": " ntn_interna_123 "})

    texto = da_ana.abrir("/conexoes").content.decode()
    assert "Empresa &lt;b&gt;" in texto and "Empresa <b>" not in texto
    guardada = Conexao.objects.get(tipo="chave")
    assert cifra.decifrar(guardada.pk, guardada.credencial) == {"access_token": "ntn_interna_123"}


def test_chave_ruim_volta_com_o_motivo_e_sem_a_chave(da_ana):
    resposta = da_ana.enviar("/conexoes/chave", {"chave": "secret_minha_chave"})

    assert resposta.status_code == 400
    assert "começa com ntn_" in resposta.content.decode()
    assert "secret_minha_chave" not in resposta.content.decode()


def test_database_de_tarefas_aceita_link(da_ana):
    conexao = Conexao.objects.get()
    link = "https://www.notion.so/eu/Tarefas-30296e2dcd394cf38bbd3fb2f53c0195?v=1"
    da_ana.enviar(f"/conexoes/{conexao.pk}/database", {"database": link})

    conexao.refresh_from_db()
    assert conexao.database_tarefas == "30296e2d-cd39-4cf3-8bbd-3fb2f53c0195"
    ruim = da_ana.enviar(f"/conexoes/{conexao.pk}/database", {"database": "nada"})
    assert ruim.status_code == 400


def test_apagar_a_conta_exige_a_confirmacao(da_ana):
    assert da_ana.enviar("/conta/apagar").status_code == 400
    assert da_ana.enviar("/conta/apagar", {"confirmo": "sim"}).status_code == 200
    assert Conta.objects.count() == 0
    assert da_ana.abrir("/conexoes").status_code == 302


# -- Consentimento -------------------------------------------------------------------------


def _pedido(http, *redirects, **mais) -> tuple[str, str]:
    """O cliente registrado e o caminho da tela para onde ele manda a pessoa."""

    cliente = registrar(http, *redirects, **mais).json()["client_id"]
    destino = autorizar(http, cliente, *(redirects[:1] or ())).headers["location"]
    return cliente, destino.removeprefix(SITE)


def test_do_claude_ao_token_passando_pela_tela(http, navegador, mcp):
    cliente, tela = _pedido(http)
    aba = navegador()
    antes = aba.abrir(tela).content.decode()
    assert "claude.ai" in antes and "Entrar com o Notion" in antes
    assert Autorizacao.objects.count() == 0

    volta = aba.entrar("ana", tela)
    assert volta["Location"] == tela  # entrar não autoriza nada sozinho
    pagina = aba.abrir(tela).content.decode()
    assert 'class="destino">claude.ai<' in pagina and "Workspace de ana" in pagina

    conexao = Conexao.objects.get()
    resposta = aba.enviar(tela, {"decisao": "autorizar", "conexao": conexao.pk})
    assert resposta.status_code == 303
    assert resposta["Location"].startswith("https://claude.ai/api/mcp/auth_callback?")
    codigo = parse_qs(urlsplit(resposta["Location"]).query)["code"][0]
    tokens = trocar(http, cliente, codigo).json()
    assert mcp(tokens["access_token"], "tools/list").status_code == 200

    # A pessoa vê quem tem acesso e tira.
    assert "Claude" in aba.abrir("/conexoes").content.decode()
    aba.enviar(f"/autorizacoes/{Autorizacao.objects.get().pk}/revogar")
    assert mcp(tokens["access_token"], "tools/list").status_code == 401


def test_bia_nao_tira_o_acesso_que_a_ana_deu(http, da_ana, da_bia):
    cliente, tela = _pedido(http)
    conexao = Conexao.objects.get(conta__email="ana@exemplo.com")
    volta = da_ana.enviar(tela, {"decisao": "autorizar", "conexao": conexao.pk})["Location"]
    trocar(http, cliente, parse_qs(urlsplit(volta).query)["code"][0])
    rota = f"/autorizacoes/{Autorizacao.objects.get().pk}/revogar"

    da_bia.enviar(rota)
    assert Autorizacao.objects.count() == 1
    da_ana.enviar(rota)
    assert Autorizacao.objects.count() == 0


def test_recusar_avisa_o_cliente(http, da_ana):
    _, tela = _pedido(http)
    resposta = da_ana.enviar(tela, {"decisao": "recusar"})

    parametros = dict(parse_qsl(urlsplit(resposta["Location"]).query))
    assert parametros == {"error": "access_denied", "state": "estado-do-cliente", "iss": SITE}
    assert Autorizacao.objects.count() == 0


def test_consentir_com_a_conexao_de_outra_pessoa_nao_autoriza(http, da_ana, da_bia):
    _, tela = _pedido(http)
    da_outra = Conexao.objects.get(conta__email="ana@exemplo.com")

    resposta = da_bia.enviar(tela, {"decisao": "autorizar", "conexao": da_outra.pk})
    assert resposta.status_code == 200
    assert Autorizacao.objects.count() == 0


def test_consentir_por_outro_site_e_recusado(http, da_ana):
    _, tela = _pedido(http)
    dados = {"decisao": "autorizar", "conexao": Conexao.objects.get().pk}

    assert da_ana.http.post(tela, dados, HTTP_ORIGIN="https://mal.exemplo").status_code == 403
    assert da_ana.http.post(tela, dados, HTTP_ORIGIN=SITE).status_code == 403
    assert Autorizacao.objects.count() == 0


def test_nome_do_cliente_nao_vira_html(http, da_ana):
    _, tela = _pedido(http, client_name="<script>alert(1)</script>")
    pagina = da_ana.abrir(tela).content.decode()

    assert "<script>" not in pagina and "<script>alert(1)</script>" in unescape(pagina)


def test_destino_na_propria_maquina_leva_aviso(http, da_ana):
    _, tela = _pedido(http, "http://localhost:3118/callback")
    pagina = da_ana.abrir(tela).content.decode()

    assert "localhost:3118" in pagina and "programa neste computador" in pagina


def test_pedido_adulterado_nao_mostra_tela_de_consentimento(http, da_ana):
    _, tela = _pedido(http)

    assert da_ana.abrir(tela[:-3] + "abc").status_code == 400
    assert da_ana.abrir("/consentimento").status_code == 400


# -- Pelo portão ---------------------------------------------------------------------------


def test_telas_pelo_servidor_inteiro_saem_sem_iframe_e_sem_cache(http):
    resposta = http.get("/", headers={"x-forwarded-proto": "https"})

    assert resposta.status_code == 200
    assert "frame-ancestors 'none'" in resposta.headers["content-security-policy"]
    assert resposta.headers["cache-control"] == "no-store"
    assert http.get("/estilo.css").headers["content-type"].startswith("text/css")


@pytest.mark.parametrize("ligado", [True, False])
def test_textos_so_falam_do_repasse_quando_ele_existe(navegador, ligado):
    with override_settings(HOSPEDADO=replace(settings.HOSPEDADO, repasse=ligado)):
        trechos = {"/": "ntn_", "/privacidade": "ntn_", "/termos": "mandar uma chave"}
        for rota, trecho in trechos.items():
            assert (trecho in navegador().abrir(rota).content.decode()) is ligado, rota


@pytest.mark.parametrize("rota", ["/privacidade", "/termos"])
def test_textos_juridicos_saem_marcados_como_rascunho(http, rota):
    assert "Rascunho." in http.get(rota).text
