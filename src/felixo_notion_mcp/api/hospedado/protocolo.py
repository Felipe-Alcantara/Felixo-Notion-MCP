"""A conexão TCP enquanto ela não é uma requisição: quem abre e não pede não segura o servidor.

O ``limit_concurrency`` do uvicorn conta conexão parada e responde 503 a todo mundo, inclusive ao
healthcheck. Aqui a conexão que espera tem prazo e, com muitas esperando, a mais antiga cai para a
nova entrar. O que já é requisição se limita em ``portao.py``, que conhece o IP de quem chamou:
nesta altura só se vê o da borda.
"""

from __future__ import annotations

import asyncio
from typing import Any

from uvicorn.protocols.http.h11_impl import H11Protocol

#: Para o cabeçalho inteiro chegar, na conexão nova ou depois de uma resposta.
PRAZO_DO_CABECALHO_S = 10
#: Para quem lê devagar receber o que já foi escrito.
PRAZO_DA_ENTREGA_S = 60
MAXIMO_ESPERANDO = 500


class Protocolo(H11Protocol):
    """O HTTP/1.1 do uvicorn com prazo para começar cada requisição."""

    #: As conexões sem requisição em andamento, da que espera há mais tempo para a mais nova.
    _esperando: dict[Protocolo, None] = {}
    _prazo: asyncio.TimerHandle | None = None
    _desde = 0.0

    def connection_made(self, transport: asyncio.Transport) -> None:  # type: ignore[override]
        super().connection_made(transport)
        self._esperar()

    def connection_lost(self, exc: Exception | None) -> None:
        self._parar_de_esperar()
        super().connection_lost(exc)

    def data_received(self, data: bytes) -> None:
        # Dado que não completa um cabeçalho não renova o prazo.
        anterior = self.cycle
        super().data_received(data)
        if self.cycle is not anterior:
            self._parar_de_esperar()

    def on_response_complete(self) -> None:
        anterior = self.cycle
        self._esperar()
        super().on_response_complete()
        if self.cycle is not anterior:
            self._parar_de_esperar()

    def _esperar(self) -> None:
        self._parar_de_esperar()
        self._desde = self.loop.time()
        self._prazo = self.loop.call_later(PRAZO_DO_CABECALHO_S, self._venceu)
        self._esperando[self] = None
        if len(self._esperando) > MAXIMO_ESPERANDO:
            next(iter(self._esperando)).transport.abort()

    def _parar_de_esperar(self) -> None:
        self._esperando.pop(self, None)
        if self._prazo is not None:
            self._prazo.cancel()
            self._prazo = None

    def _venceu(self) -> None:
        entregando = self.transport.get_write_buffer_size() > 0
        if entregando and self.loop.time() - self._desde < PRAZO_DA_ENTREGA_S:
            self._prazo = self.loop.call_later(PRAZO_DO_CABECALHO_S, self._venceu)
            return
        self.transport.abort()


def opcoes_do_uvicorn(porta: int) -> dict[str, Any]:
    """Como o servidor sobe, no ar e nos testes."""

    return {
        "host": "0.0.0.0",  # noqa: S104 - quem expõe a porta é o contêiner
        "port": porta,
        "http": Protocolo,
        "ws": "none",
        "log_config": None,
        "access_log": False,
        "server_header": False,
        # O IP de quem chamou vem de ``X-Real-IP``, conferido em ``portao.py``.
        "proxy_headers": False,
        "timeout_graceful_shutdown": 30,
    }
