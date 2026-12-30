"""O log: diz o que houve, sem token, argumento nem conteúdo."""

from __future__ import annotations

import io
import logging

import pytest
from tests.hospedado.fluxo import autorizar, consentir, registrar, renovar, trocar

from felixo_notion_mcp.api.hospedado import registro_de_log
from felixo_notion_mcp.api.operations import OPERACOES

CONTEUDO = "diagnostico-confidencial-da-ana"


@pytest.fixture
def saida():
    """O que o processo escreveria na saída padrão."""

    registro_de_log.configurar()
    texto = io.StringIO()
    logging.getLogger().handlers[0].setStream(texto)
    return texto.getvalue


def test_fluxo_inteiro_nao_deixa_segredo_no_log(
    http, config, ana, chave_da_ana, chamar, api_do_notion, saida
):
    cliente = registrar(http).json()["client_id"]
    volta = consentir(config, autorizar(http, cliente), ana)
    tokens = trocar(http, cliente, volta["code"]).json()
    novos = renovar(http, cliente, tokens["refresh_token"]).json()
    api_do_notion.recusados.add("ntn_acesso_ana")  # passa também pela renovação no Notion
    chamar(novos["access_token"], "escrever", page_id="p1", markdown=CONTEUDO)
    chamar(chave_da_ana, "buscar", query=CONTEUDO)
    chamar("ntn_de_quem_nao_tem_conta", f"nome-inventado-{CONTEUDO}")

    log = saida()
    assert "ferramenta=escrever via=oauth" in log
    assert f"quem={ana[0].pk}" in log
    assert "ferramenta=desconhecida" in log
    segredos = [
        CONTEUDO,
        volta["code"],
        chave_da_ana,
        *(tokens[k] for k in ("access_token", "refresh_token")),
        *(novos[k] for k in ("access_token", "refresh_token")),
        "ntn_acesso_ana",
        "ntn_renovado1",
        "nrt_",
        "ntn_de_quem",
        "ana@exemplo.com",
    ]
    assert [s for s in segredos if s in log] == []


def test_queda_registra_onde_foi_e_nao_o_que_dizia(chamar, api_do_notion, saida, monkeypatch):
    def quebra(*_args, **_kwargs):
        raise KeyError(f"{CONTEUDO} ntn_1234567890abcdef")

    buscar = next(op for op in OPERACOES if op.nome == "buscar")
    monkeypatch.setattr("felixo_notion_mcp.services.conteudo.buscar", quebra)
    resposta = chamar("ntn_de_quem_nao_tem_conta", buscar.nome)

    log = saida()
    assert resposta["isError"] and CONTEUDO not in str(resposta)
    assert "KeyError em" in log and "quebra" in log
    assert "desfecho=queda" in log
    assert CONTEUDO not in log and "ntn_1234567890abcdef" not in log


@pytest.mark.parametrize(
    "texto",
    [
        "ntn_1234567890abcdef",
        "nrt_1234567890",
        "Authorization: Bearer eyJhbGciOi.abc",
        "Basic Y2xpZW50ZTpzZWdyZWRv",
        "GET /notion/retorno?code=03a1b2c3&state=xyz123 HTTP/1.1",
        "fxr_abcdefghijkl",
    ],
)
def test_filtro_apaga_o_que_uma_biblioteca_escrever(texto, saida):
    logging.getLogger("uvicorn.error").error("falhou: %s", texto)

    log = saida()
    assert "falhou" in log and "[removido]" in log
    for parte in ("1234567890", "eyJ", "Y2xp", "03a1b2c3", "xyz123", "abcdefghijkl"):
        assert parte not in log


def test_grupo_de_excecoes_mostra_a_de_dentro(saida):
    try:
        raise ExceptionGroup(CONTEUDO, [ValueError(CONTEUDO)])
    except ExceptionGroup:
        logging.getLogger("mcp").exception("quebrou")

    log = saida()
    assert "ExceptionGroup em" in log and "ValueError em" in log
    assert CONTEUDO not in log
