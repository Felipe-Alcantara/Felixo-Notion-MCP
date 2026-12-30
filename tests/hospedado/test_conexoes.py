"""Quem abre conexão e não pede nada, ou pede devagar, não tira o servidor do ar.

Servidor de verdade, com as opções de produção e prazos curtos.
"""

from __future__ import annotations

import contextlib
import json
import socket
import threading
import time
from dataclasses import replace

import pytest
import uvicorn

from felixo_notion_mcp.api.hospedado import portao, protocolo
from felixo_notion_mcp.api.hospedado.asgi import criar_app

DESCOBERTA = "/.well-known/oauth-authorization-server"


class NoAr:
    def __init__(self, porta: int) -> None:
        self.porta = porta
        self.abertas: list[socket.socket] = []

    def abrir(self, dados: bytes = b"") -> socket.socket:
        conexao = socket.create_connection(("127.0.0.1", self.porta), 5)
        self.abertas.append(conexao)
        if dados:
            conexao.sendall(dados)
        return conexao

    def requisicao(self, linha: str, *cabecalhos: str) -> bytes:
        return "\r\n".join(
            [f"{linha} HTTP/1.1", f"Host: localhost:{self.porta}", *cabecalhos, "", ""]
        ).encode()

    def status(self, linha: str, *cabecalhos: str) -> int:
        return resposta(self.abrir(self.requisicao(linha, "Connection: close", *cabecalhos)))


def resposta(conexao: socket.socket, espera: float = 5) -> int:
    """O status que chegou, ou 0 se a conexão fechou sem resposta."""

    conexao.settimeout(espera)
    try:
        dados = conexao.recv(4096)
    except ConnectionError:
        return 0
    return int(dados.split(b" ")[1]) if dados else 0


@pytest.fixture
def no_ar(config, monkeypatch):
    monkeypatch.setattr(protocolo, "PRAZO_DO_CABECALHO_S", 1)
    monkeypatch.setattr(portao, "PRAZO_DO_CORPO_S", 1)
    with socket.socket() as livre:
        livre.bind(("127.0.0.1", 0))
        porta = livre.getsockname()[1]
    app = criar_app(replace(config, url=f"http://localhost:{porta}"))
    servidor = uvicorn.Server(uvicorn.Config(app, **protocolo.opcoes_do_uvicorn(porta)))
    linha = threading.Thread(target=servidor.run)
    linha.start()
    while not servidor.started:
        time.sleep(0.02)
    aqui = NoAr(porta)
    yield aqui
    for conexao in aqui.abertas:
        with contextlib.suppress(OSError):
            conexao.close()
    servidor.should_exit = True
    linha.join()


def test_uvicorn_nao_recusa_por_conta_de_conexao_parada():
    assert "limit_concurrency" not in protocolo.opcoes_do_uvicorn(8000)


@pytest.mark.parametrize("comeco", [b"", b"GET / HTTP/1.1\r\nHost: x\r\n"])
def test_conexao_que_nao_pede_cai_no_prazo(no_ar, comeco):
    conexao = no_ar.abrir(comeco)

    assert resposta(conexao, espera=4) == 0


def test_mandar_um_byte_de_cada_vez_nao_renova_o_prazo(no_ar):
    conexao = no_ar.abrir()
    inicio = time.monotonic()
    with contextlib.suppress(ConnectionError):
        while time.monotonic() - inicio < 6:
            conexao.sendall(b"G")
            time.sleep(0.1)

    assert time.monotonic() - inicio < 4


def test_depois_da_resposta_o_prazo_vale_de_novo(no_ar):
    conexao = no_ar.abrir(no_ar.requisicao("GET /saude"))
    assert resposta(conexao) == 200

    conexao.sendall(b"GET /saude HTTP/1.1\r\nHost:")
    conexao.settimeout(4)
    with contextlib.suppress(ConnectionError):
        while conexao.recv(4096):
            pass


def test_muitas_conexoes_paradas_e_o_servidor_segue_atendendo(no_ar, monkeypatch):
    monkeypatch.setattr(protocolo, "PRAZO_DO_CABECALHO_S", 60)
    monkeypatch.setattr(protocolo, "MAXIMO_ESPERANDO", 20)
    paradas = [no_ar.abrir() for _ in range(40)]

    assert no_ar.status("GET /saude") == 200
    assert no_ar.status(f"GET {DESCOBERTA}") == 200
    # Caem as mais antigas, não as novas.
    assert resposta(paradas[0]) == 0
    with pytest.raises(TimeoutError):
        resposta(paradas[-1], espera=0.2)


def _sem_corpo(no_ar, *cabecalhos: str) -> bytes:
    return no_ar.requisicao(
        "POST /register", "Content-Type: application/json", "Content-Length: 500", *cabecalhos
    )


def test_corpo_que_nunca_chega_ocupa_so_as_vagas_do_proprio_ip(no_ar, monkeypatch):
    monkeypatch.setenv("RAILWAY_ENVIRONMENT_NAME", "production")
    monkeypatch.setattr(portao, "PRAZO_DO_CORPO_S", 3)
    por_ip = portao._VAGAS["register"][0]
    presas = [no_ar.abrir(_sem_corpo(no_ar, "X-Real-IP: 192.0.2.1")) for _ in range(por_ip)]
    time.sleep(0.5)

    # O mesmo IP é recusado na hora; outro IP, as telas e o healthcheck seguem.
    assert resposta(no_ar.abrir(_sem_corpo(no_ar, "X-Real-IP: 192.0.2.1")), espera=1) == 429
    with pytest.raises(TimeoutError):
        resposta(no_ar.abrir(_sem_corpo(no_ar, "X-Real-IP: 192.0.2.2")), espera=0.5)
    assert no_ar.status(f"GET {DESCOBERTA}", "X-Real-IP: 192.0.2.1") == 200
    assert no_ar.status("GET /saude") == 200
    # E no prazo as vagas voltam.
    assert [resposta(presa) for presa in presas] == [408] * por_ip


def test_mcp_sem_credencial_nem_espera_o_corpo(no_ar):
    pedido = no_ar.requisicao("POST /mcp", "Content-Length: 200000")

    assert resposta(no_ar.abrir(pedido), espera=0.8) == 401


def test_saude_responde_com_todas_as_vagas_das_telas_tomadas(no_ar, monkeypatch):
    monkeypatch.setattr(portao, "PRAZO_DO_CORPO_S", 3)
    for _ in range(portao._VAGAS["telas"][0]):
        no_ar.abrir(no_ar.requisicao("POST /entrar", "Content-Length: 500"))
    time.sleep(0.5)

    assert no_ar.status(f"GET {DESCOBERTA}") == 429
    assert no_ar.status("GET /saude") == 200


def test_corpo_em_pedacos_para_no_teto_mesmo_sem_dizer_o_tamanho(no_ar):
    conexao = no_ar.abrir(no_ar.requisicao("POST /token", "Transfer-Encoding: chunked"))
    pedaco = b"2000\r\n" + b"x" * 0x2000 + b"\r\n"
    with contextlib.suppress(ConnectionError):
        for _ in range(9):  # 72 KB, e não termina
            conexao.sendall(pedaco)

    # Com corpo ainda a caminho, há sistema que derruba a conexão antes de a recusa ser lida.
    assert resposta(conexao, espera=0.8) in (413, 0)


CHAVE = "Authorization: Bearer ntn_de_quem_nao_tem_conta"


def test_get_no_mcp_nao_abre_fluxo(no_ar):
    fluxo = ("Accept: text/event-stream", "Mcp-Protocol-Version: 2025-06-18")

    assert no_ar.status("GET /mcp", *fluxo) == 401
    assert no_ar.status("GET /mcp", *fluxo, CHAVE) == 405


def test_assinar_avisos_nao_abre_fluxo(no_ar):
    meta = {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientInfo": {"name": "teste", "version": "1"},
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    params = {"notifications": {"toolsListChanged": True}, "_meta": meta}
    corpo = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": "subscriptions/listen", "params": params}
    ).encode()
    conexao = no_ar.abrir(
        no_ar.requisicao(
            "POST /mcp",
            CHAVE,
            "Content-Type: application/json",
            "Accept: application/json, text/event-stream",
            "Mcp-Protocol-Version: 2026-07-28",
            "Mcp-Method: subscriptions/listen",
            f"Content-Length: {len(corpo)}",
        )
        + corpo
    )

    conexao.settimeout(5)
    recebido = conexao.recv(4096).lower()
    assert b"text/event-stream" not in recebido and b"content-type: application/json" in recebido


def test_resposta_que_ninguem_le_nao_fica_para_sempre():
    class Transporte:
        abortada = False

        def get_write_buffer_size(self):
            return 10

        def abort(self):
            self.abortada = True

    class Relogio:
        agora = 0.0

        def time(self):
            return self.agora

        def call_later(self, _segundos, _funcao):
            return None

    conexao = object.__new__(protocolo.Protocolo)
    conexao.transport, conexao.loop = Transporte(), Relogio()

    conexao._venceu()
    assert not conexao.transport.abortada  # ainda entregando
    conexao.loop.agora = protocolo.PRAZO_DA_ENTREGA_S
    conexao._venceu()
    assert conexao.transport.abortada
