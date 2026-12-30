"""O ``/mcp``: em nome de quem cada chamada roda, o que ela alcança e quanto pode usar."""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from unittest.mock import Mock

import pytest
from starlette.testclient import TestClient

from felixo_notion_mcp.api.hospedado import credenciais, ferramentas
from felixo_notion_mcp.api.hospedado.asgi import criar_app
from felixo_notion_mcp.api.hospedado.oauth import Provedor
from felixo_notion_mcp.repositories.hospedado import cifra, contas
from felixo_notion_mcp.repositories.hospedado.models import ChavePessoal, Conexao, Conta

REPASSE = "ntn_de_quem_nao_tem_conta"


def _erro(resultado: dict) -> dict:
    assert resultado["isError"]
    return json.loads(resultado["content"][0]["text"])["erro"]


# -- Quem é quem -------------------------------------------------------------------------


def test_chave_pessoal_usa_o_notion_da_dona(chave_da_ana, chamar, api_do_notion):
    chamar(chave_da_ana, "schema", database_id="db")

    assert api_do_notion.tokens() == {"ntn_acesso_ana"}


def test_chamadas_misturadas_nunca_trocam_de_conta(ana, bia, chamar, api_do_notion):
    chaves = {
        "ntn_acesso_ana": contas.criar_chave(ana[0], ana[1].pk, "a")[1],
        "ntn_acesso_bia": contas.criar_chave(bia[0], bia[1].pk, "b")[1],
        REPASSE: REPASSE,
    }

    def uma(esperado: str) -> bool:
        resultado = chamar(chaves[esperado], "schema", database_id="db")
        return f"visto por {esperado}" in json.dumps(resultado)

    with ThreadPoolExecutor(6) as varias:
        assert all(varias.map(uma, list(chaves) * 15))


@pytest.mark.parametrize("versao", ["2025-06-18", "2025-11-25", "2026-07-28"])
def test_credencial_e_a_da_requisicao_em_toda_versao_do_protocolo(
    http, chave_da_ana, api_do_notion, versao
):
    cabecalhos = {
        "authorization": f"Bearer {chave_da_ana}",
        "accept": "application/json, text/event-stream",
        "mcp-protocol-version": versao,
        "mcp-method": "tools/call",
        "mcp-name": "schema",
    }
    meta = {
        "io.modelcontextprotocol/protocolVersion": versao,
        "io.modelcontextprotocol/clientInfo": {"name": "teste", "version": "1"},
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    params = {"name": "schema", "arguments": {"database_id": "db"}, "_meta": meta}
    corpo = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}

    resposta = http.post("/mcp", headers=cabecalhos, json=corpo)

    assert resposta.status_code == 200, resposta.text
    assert "visto por ntn_acesso_ana" in resposta.text
    assert api_do_notion.tokens() == {"ntn_acesso_ana"}


@pytest.mark.parametrize(
    "credencial",
    ["", "fxn_inventada", "fxa_inventada", "qualquer", "ntn_", "ntn_curta", "ntn_" + "a" * 300],
)
def test_credencial_que_nao_existe_e_401(mcp, credencial):
    assert mcp(credencial, "tools/list").status_code == 401


def test_chave_revogada_para_na_hora(ana, chave_da_ana, mcp):
    assert mcp(chave_da_ana, "tools/list").status_code == 200
    contas.revogar_chave(ana[0], ChavePessoal.objects.get().pk)

    assert mcp(chave_da_ana, "tools/list").status_code == 401


def test_sair_da_lista_de_convidados_corta_o_acesso(config, chave_da_ana):
    sem_ana = replace(config, convidados=frozenset({"bia@exemplo.com"}))
    provedor = Provedor(sem_ana)

    import anyio

    assert anyio.run(provedor.verify_token, chave_da_ana) is None


# -- Repasse -----------------------------------------------------------------------------


def test_repasse_usa_a_chave_e_nao_grava_nada(chamar, api_do_notion):
    chamar(REPASSE, "schema", database_id="db")

    assert api_do_notion.tokens() == {REPASSE}
    assert not any(m.objects.exists() for m in (Conta, Conexao, ChavePessoal))


def test_repasse_desligado(config, api_do_notion):
    app = criar_app(replace(config, repasse=False))
    with TestClient(app, base_url=config.url) as http:
        resposta = http.post("/mcp", headers={"authorization": f"Bearer {REPASSE}"}, json={})

    assert resposta.status_code == 401
    assert api_do_notion.pedidos == []


# -- Erros que dizem o que fazer -----------------------------------------------------------


def test_token_vencido_se_renova_sozinho(ana, chave_da_ana, chamar, api_do_notion):
    api_do_notion.recusados.add("ntn_acesso_ana")

    assert not chamar(chave_da_ana, "schema", database_id="db").get("isError")
    guardada = Conexao.objects.get()
    assert cifra.decifrar(guardada.pk, guardada.credencial)["access_token"] == "ntn_renovado1"


def test_conexao_perdida_manda_reconectar(notion, chave_da_ana, chamar, api_do_notion):
    api_do_notion.recusados.add("ntn_acesso_ana")
    notion.recusar["refresh_token"] = "invalid_grant"

    for _ in range(2):  # a segunda já nem pergunta ao Notion
        erro = _erro(chamar(chave_da_ana, "schema", database_id="db"))
        assert erro["codigo"] == "sem_acesso"
        assert erro["proximo_passo"] == (
            "reconecte o workspace em https://mcp.exemplo.com/conexoes"
        )
    assert len(api_do_notion.pedidos) == 1


def test_sem_database_de_tarefas_o_erro_ensina(ana, chave_da_ana, chamar, api_do_notion):
    for ferramenta in ("opcoes", "exemplo", "database_atual"):
        assert "/conexoes" in _erro(chamar(chave_da_ana, ferramenta))["proximo_passo"]
        do_repasse = _erro(chamar(REPASSE, ferramenta))
        assert "linhas" in do_repasse["proximo_passo"]
        assert "NOTION_DATABASE_ID" not in do_repasse["mensagem"]
    assert api_do_notion.pedidos == []


def test_database_de_tarefas_da_conexao_e_usado(ana, chave_da_ana, chamar, api_do_notion):
    Conexao.objects.update(database_tarefas="db-da-ana")

    chamar(chave_da_ana, "database_atual")

    assert any("/databases/db-da-ana" in url for _, url in api_do_notion.pedidos)


# -- Disco, rede e credencial da máquina ---------------------------------------------------


def test_so_as_operacoes_sem_disco_sao_oferecidas(mcp):
    oferecidas = {t["name"] for t in mcp(REPASSE, "tools/list").json()["result"]["tools"]}

    assert oferecidas == {op.nome for op in ferramentas.operacoes_hospedadas()}
    assert not oferecidas & {"anexar_arquivo", "importar_planilha", "artigo_markdown", "traduzir"}


@pytest.mark.parametrize(
    ("nome", "argumentos"),
    [
        ("anexar_arquivo", {"page_id": "p", "caminho": "/etc/passwd"}),
        ("notion.upload_file", {"page_id": "p", "caminho": "/etc/passwd"}),
        ("artigo_markdown", {"url": "http://169.254.169.254/latest/meta-data/"}),
        ("notion.extract_article", {"url": "http://localhost:5432/"}),
        ("importar_artigo", {"page_id": "p", "pasta_imagens": "/app"}),
        ("mapear", {"saida": "/app/mapa.json"}),
        ("aparencia", {"page_id": "p", "capa": "/etc/segredo.png"}),
    ],
)
def test_ferramenta_ou_argumento_local_e_recusado(chamar, api_do_notion, nome, argumentos):
    assert _erro(chamar(REPASSE, nome, **argumentos))["codigo"] in {"uso_invalido", "validacao"}
    assert api_do_notion.pedidos == []


_ABERTOS: list[str] = []
_VIGIANDO = threading.Event()


def _vigia(evento: str, argumentos) -> None:
    if _VIGIANDO.is_set() and evento in {"open", "subprocess.Popen", "socket.connect"}:
        _ABERTOS.append(f"{evento}: {argumentos[0]}")


def test_nenhuma_ferramenta_hospedada_toca_disco_nem_rede_livre(
    chamar, chave_da_ana, api_do_notion
):
    """Chama todas, com link e caminho em todo texto, e vigia o processo."""

    def valor(parametro) -> object:
        tipo = str(parametro.annotation)
        if "bool" in tipo:
            return True
        if "int" in tipo:
            return 2
        if "dict" in tipo:
            return {"x": "/etc/passwd"}
        if "list" in tipo:
            return ["https://mal.exemplo/a.png"]
        return "https://mal.exemplo/a.png" if parametro.name != "data" else "2026-12-30"

    sys.addaudithook(_vigia)
    chamadas = [
        (op.nome, {n: valor(p) for n, p in op.assinatura.parameters.items()})
        for op in ferramentas.operacoes_hospedadas()
    ]
    for nome, argumentos in chamadas:  # a primeira rodada importa os módulos
        chamar(chave_da_ana, nome, **argumentos)
    _VIGIANDO.set()
    try:
        for nome, argumentos in chamadas:
            chamar(chave_da_ana, nome, **argumentos)
    finally:
        _VIGIANDO.clear()

    # Do banco de teste a suíte cuida; linha de código, o traceback lê.
    fora = [a for a in _ABERTOS if ".sqlite3" not in a and not a.endswith(".py")]
    assert fora == []
    assert api_do_notion.pedidos
    assert all(url.startswith("https://api.notion.com/v1/") for _, url in api_do_notion.pedidos)


def test_credencial_da_maquina_nao_aparece_em_pedido_nenhum(chamar, api_do_notion):
    chamar(REPASSE, "buscar")

    assert "ntn_da_maquina" not in api_do_notion.tokens()
    assert "NOTION_TOKEN" not in os.environ


# -- Consumo -----------------------------------------------------------------------------


def test_limite_por_minuto_e_por_pessoa(chamar, api_do_notion, monkeypatch, config):
    monkeypatch.setattr(ferramentas, "CHAMADAS_POR_MINUTO", 3)
    with TestClient(criar_app(config), base_url=config.url) as http:

        def pedir(token):
            corpo = {"name": "schema", "arguments": {"database_id": "db"}}
            return http.post(
                "/mcp",
                headers={"authorization": f"Bearer {token}", "accept": "application/json"},
                json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": corpo},
            ).json()["result"]

        assert not any(pedir(REPASSE).get("isError") for _ in range(3))
        assert _erro(pedir(REPASSE))["codigo"] == "limite_de_taxa"
        # O limite de um não é o do outro.
        assert not pedir(REPASSE + "_outra").get("isError")


def test_chamadas_simultaneas_tem_teto_e_devolvem_a_vaga(chamar, api_do_notion, monkeypatch):
    soltar = threading.Event()
    entrou = threading.Semaphore(0)

    def demorada(*args, **kwargs):
        entrou.release()
        soltar.wait(10)
        return api_do_notion(*args, **kwargs)

    monkeypatch.setattr("felixo_notion_mcp.integrations.notion_client.requests.request", demorada)
    with ThreadPoolExecutor(ferramentas.SIMULTANEAS_POR_PESSOA) as varias:
        presas = [
            varias.submit(chamar, REPASSE, "ler_bloco", block_id="b")
            for _ in range(ferramentas.SIMULTANEAS_POR_PESSOA)
        ]
        for _ in presas:
            assert entrou.acquire(timeout=10)
        assert "ao mesmo tempo" in _erro(chamar(REPASSE, "ler_bloco", block_id="b"))["mensagem"]
        soltar.set()
        assert not any(presa.result().get("isError") for presa in presas)
    assert not chamar(REPASSE, "ler_bloco", block_id="b").get("isError")


def test_texto_longo_conta_como_varias_chamadas(chamar, api_do_notion):
    texto = "a" * (ferramentas.CARACTERES_POR_CHAMADA * 30)

    desfechos = [chamar(REPASSE, "escrever", page_id="p", markdown=texto) for _ in range(5)]
    assert ["por minuto" in str(d) for d in desfechos] == [False] * 3 + [True] * 2


def test_pagina_enorme_para_no_limite_de_volume(chamar, api_do_notion, monkeypatch):
    monkeypatch.setattr(credenciais, "MAXIMO_LIDO", 100_000)
    pedidos = []

    def sem_fim(*, url, **_kwargs):
        pedidos.append(url)
        bloco = {"id": f"b{len(pedidos)}", "type": "paragraph", "paragraph": {"rich_text": []}}
        corpo = {"results": [bloco], "has_more": True, "next_cursor": "c", "object": "list"}
        return Mock(status_code=200, json=lambda: corpo, content=b"x" * 30_000, headers={})

    monkeypatch.setattr("felixo_notion_mcp.integrations.notion_client.requests.request", sem_fim)

    assert "volume" in _erro(chamar(REPASSE, "blocos", page_id="p"))["mensagem"]
    assert len(pedidos) == 4


def test_texto_hostil_nao_prende_a_cpu_em_ferramenta_nenhuma(
    chamar, chave_da_ana, api_do_notion, monkeypatch
):
    monkeypatch.setattr(ferramentas, "CARACTERES_POR_CHAMADA", 10**9)
    comecos = "[a](<h1>![<img <a href=[![`*a "

    for op in ferramentas.operacoes_hospedadas():
        textos = [
            nome
            for nome, parametro in op.assinatura.parameters.items()
            if str(parametro.annotation) in ("<class 'str'>", "str | None")
        ]
        if textos:
            hostil = comecos * (100_000 // len(textos) // len(comecos))
            inicio = time.perf_counter()
            chamar(chave_da_ana, op.nome, **dict.fromkeys(textos, hostil))
            assert time.perf_counter() - inicio < 5, op.nome


def test_chamada_para_quando_acaba_o_prazo(chamar, api_do_notion, monkeypatch):
    monkeypatch.setattr(credenciais, "PRAZO_S", -1)

    assert "passou do tempo" in _erro(chamar(REPASSE, "schema", database_id="db"))["mensagem"]
    assert api_do_notion.pedidos == []


def test_corpo_grande_no_mcp_e_413(http):
    resposta = http.post(
        "/mcp", headers={"authorization": f"Bearer {REPASSE}"}, content=b"x" * (256 * 1024 + 1)
    )

    assert resposta.status_code == 413
