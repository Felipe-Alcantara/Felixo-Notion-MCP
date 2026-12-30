"""Contas, conexões e a credencial do Notion: quem entra, quem alcança o quê e como se renova."""

from __future__ import annotations

import threading

import pytest
from django.db import connection, connections

from felixo_notion_mcp import NotionConnectionError
from felixo_notion_mcp.api.hospedado import credenciais
from felixo_notion_mcp.integrations.notion_oauth import OAuthRecusadoError
from felixo_notion_mcp.repositories.hospedado import cifra, contas
from felixo_notion_mcp.repositories.hospedado.models import ChavePessoal, Conexao, Conta


def _banco_inteiro() -> str:
    """Todo valor de toda tabela, como quem roubasse uma cópia do banco."""

    with connection.cursor() as cursor:
        linhas = []
        for tabela in connection.introspection.table_names():
            cursor.execute(f'SELECT * FROM "{tabela}"')
            linhas.extend(cursor.fetchall())
    return repr(linhas)


# -- Quem entra ------------------------------------------------------------------------


def test_convidada_ganha_conta_e_conexao(ana):
    conta, conexao = ana

    assert (conta.email, conta.nome) == ("ana@exemplo.com", "Ana")
    assert (conexao.tipo, conexao.workspace_nome) == ("oauth", "Workspace de ana")


def test_estranho_nao_cria_conta_e_o_token_recebido_e_revogado(notion, config):
    with pytest.raises(credenciais.NaoConvidadoError):
        credenciais.entrar_com_notion(config, "carlos")

    assert Conta.objects.count() == 0
    assert notion.pedidos[-1] == ("/oauth/revoke", {"token": "ntn_acesso_carlos"})


def test_sem_email_nao_entra(notion, config, monkeypatch):
    dados = notion.pessoa("ana")
    del dados["owner"]["user"]["person"]
    monkeypatch.setattr(notion, "pessoa", lambda _codigo: dados)

    with pytest.raises(credenciais.NaoConvidadoError) as erro:
        credenciais.entrar_com_notion(config, "ana")
    assert erro.value.sem_email


def test_entrar_de_novo_e_a_mesma_conta_e_a_mesma_conexao(ana, config):
    outra_vez = credenciais.entrar_com_notion(config, "ana")

    assert (outra_vez[0].pk, outra_vez[1].pk) == (ana[0].pk, ana[1].pk)


# -- Isolamento ------------------------------------------------------------------------


def test_bia_nao_alcanca_nada_da_ana(ana, bia, config, chave_da_ana):
    conta_bia, _ = bia
    _, conexao_ana = ana
    chave = ChavePessoal.objects.get()

    assert contas.conexao(conta_bia.pk, conexao_ana.pk) is None
    assert contas.criar_chave(conta_bia, conexao_ana.pk, "roubo") is None
    assert not contas.revogar_chave(conta_bia, chave.pk)
    assert not credenciais.desconectar(config, conta_bia, conexao_ana.pk)
    assert list(contas.chaves(conta_bia)) == []
    assert [c.conta_id for c in contas.conexoes(conta_bia)] == [conta_bia.pk]
    with contas.conexao_travada(conta_bia.pk, conexao_ana.pk) as travada:
        assert travada is None
    # E nada da Ana mudou.
    assert contas.conexao_da_chave(chave_da_ana).pk == conexao_ana.pk


@pytest.mark.parametrize("torto", ["1", "' OR 1=1 --", "", "\x00"])
def test_id_malformado_e_como_se_nao_existisse(ana, torto):
    assert contas.conexao(ana[0].pk, torto) is None
    assert not contas.revogar_chave(ana[0], torto)


def test_mesma_chave_interna_em_duas_contas_nao_as_une(ana, bia, monkeypatch):
    bot = {"id": "bot-da-empresa", "bot": {"owner": {"type": "workspace"}, "workspace_name": "E"}}
    monkeypatch.setattr(credenciais.ClienteHospedado, "quem_sou", lambda _self: bot)

    da_ana = credenciais.conectar_com_chave(ana[0], "ntn_da_empresa")
    da_bia = credenciais.conectar_com_chave(bia[0], "ntn_da_empresa")

    assert da_ana.pk != da_bia.pk
    assert (da_ana.conta_id, da_bia.conta_id) == (ana[0].pk, bia[0].pk)


# -- O que fica no banco ---------------------------------------------------------------


def test_banco_nao_tem_token_nem_chave_legivel(ana, chave_da_ana):
    tudo = _banco_inteiro()

    assert "Workspace de ana" in tudo  # a varredura vê mesmo os dados
    for segredo in ("ntn_acesso_ana", "nrt_renovacao_ana", chave_da_ana):
        assert segredo not in tudo


def test_credencial_copiada_para_outra_linha_nao_abre(ana, bia):
    # Quem escreve no banco não troca a conexão de um pela do outro.
    with pytest.raises(cifra.CredencialIlegivelError):
        cifra.decifrar(bia[1].pk, ana[1].credencial)


def test_trocar_a_chave_de_cifragem_ainda_abre_o_antigo(ana, settings_do_django):
    antiga = settings_do_django.CHAVES_DE_CIFRAGEM
    nova = "ZmVkY2JhOTg3NjU0MzIxMGZlZGNiYTk4NzY1NDMyMTA="

    settings_do_django.CHAVES_DE_CIFRAGEM = (nova, *antiga)
    assert cifra.decifrar(ana[1].pk, ana[1].credencial)["access_token"] == "ntn_acesso_ana"

    settings_do_django.CHAVES_DE_CIFRAGEM = (nova,)
    with pytest.raises(cifra.CredencialIlegivelError):
        cifra.decifrar(ana[1].pk, ana[1].credencial)


def test_chave_de_cifragem_perdida_pede_para_reconectar_e_deixa_apagar(
    ana, config, settings_do_django
):
    settings_do_django.CHAVES_DE_CIFRAGEM = ("ZmVkY2JhOTg3NjU0MzIxMGZlZGNiYTk4NzY1NDMyMTA=",)

    with pytest.raises(credenciais.ReconectarError):
        credenciais.cliente_da_conexao(config, ana[1])
    assert Conexao.objects.get().valida  # desfazer o engano na variável basta
    credenciais.apagar_conta(config, ana[0])
    assert Conta.objects.count() == 0


def test_token_do_oauth_vale_em_qualquer_formato(notion, config, ana):
    # A documentação não promete ntn_ no token de OAuth.
    dados = {**notion.pessoa("ana"), "access_token": "outro-formato"}
    ana[1].credencial = cifra.cifrar(ana[1].pk, credenciais._par(dados))

    assert credenciais.cliente_da_conexao(config, ana[1])._token == "outro-formato"


@pytest.fixture
def settings_do_django():
    from django.test import override_settings

    with override_settings():
        from django.conf import settings

        yield settings


# -- Renovação -------------------------------------------------------------------------


def _renovar(config, conexao, recusado="ntn_acesso_ana"):
    return credenciais._renovar(config, conexao.conta_id, conexao.pk, recusado)


def test_renovar_troca_o_par_e_guarda_cifrado(ana, notion, config):
    assert _renovar(config, ana[1]) == "ntn_renovado1"

    guardada = Conexao.objects.get(pk=ana[1].pk)
    aberta = cifra.decifrar(guardada.pk, guardada.credencial)
    assert aberta == {"access_token": "ntn_renovado1", "refresh_token": "nrt_novo"}


def test_duas_chamadas_ao_mesmo_tempo_renovam_uma_vez(ana, notion, config):
    largada = threading.Barrier(4)
    recebidos = []

    def chamada():
        largada.wait()
        try:
            recebidos.append(_renovar(config, ana[1]))
        finally:
            connections.close_all()

    linhas = [threading.Thread(target=chamada) for _ in range(4)]
    for linha in linhas:
        linha.start()
    for linha in linhas:
        linha.join()

    assert recebidos == ["ntn_renovado1"] * 4
    assert notion.renovacoes == 1


def test_refresh_recusado_marca_a_conexao_e_pede_para_reconectar(ana, notion, config):
    notion.recusar["refresh_token"] = "invalid_grant"

    with pytest.raises(credenciais.ReconectarError):
        _renovar(config, ana[1])

    conexao = Conexao.objects.get(pk=ana[1].pk)
    assert not conexao.valida
    with pytest.raises(credenciais.ReconectarError):
        credenciais.cliente_da_conexao(config, conexao)


def test_erro_nosso_ou_de_rede_nao_invalida_a_conexao(ana, notion, config, monkeypatch):
    notion.recusar["refresh_token"] = "invalid_client"
    with pytest.raises(OAuthRecusadoError):
        _renovar(config, ana[1])

    monkeypatch.setattr(
        "felixo_notion_mcp.integrations.notion_oauth.AppNotion._postar",
        lambda *_a: (_ for _ in ()).throw(NotionConnectionError("fora")),
    )
    with pytest.raises(NotionConnectionError):
        _renovar(config, ana[1])
    assert Conexao.objects.get(pk=ana[1].pk).valida


def test_reconectar_revalida(ana, notion, config):
    Conexao.objects.update(valida=False)

    assert credenciais.entrar_com_notion(config, "ana")[1].valida


# -- Chave de integração e saída -------------------------------------------------------


@pytest.mark.parametrize(
    "ruim", ["", "secret_x", "ntn_çã", "ntn_com espaço no meio", "ntn_" + "a" * 300]
)
def test_chave_fora_do_formato_nem_vai_ao_notion(ana, ruim):
    with pytest.raises(ValueError, match="ntn_"):
        credenciais.conectar_com_chave(ana[0], ruim)


def test_desconectar_apaga_chaves_e_revoga_no_notion(ana, notion, config, chave_da_ana):
    assert credenciais.desconectar(config, ana[0], ana[1].pk)

    assert contas.conexao_da_chave(chave_da_ana) is None
    assert Conexao.objects.count() == 0
    assert notion.pedidos[-1] == ("/oauth/revoke", {"token": "ntn_acesso_ana"})


def test_apagar_a_conta_nao_deixa_nada(ana, bia, config, chave_da_ana):
    credenciais.apagar_conta(config, ana[0])

    assert "ana" not in _banco_inteiro()
    assert Conta.objects.get().pk == bia[0].pk


def test_notion_fora_do_ar_nao_impede_de_apagar(ana, notion, config):
    notion.recusar["/oauth/revoke"] = "invalid_request"

    credenciais.apagar_conta(config, ana[0])
    assert Conta.objects.count() == 0


def test_limite_de_chaves_por_conta(ana, monkeypatch):
    monkeypatch.setattr(contas, "MAXIMO_POR_CONTA", 2)
    contas.criar_chave(ana[0], ana[1].pk, "a")
    contas.criar_chave(ana[0], ana[1].pk, "b")

    with pytest.raises(contas.LimiteDaContaError):
        contas.criar_chave(ana[0], ana[1].pk, "c")
