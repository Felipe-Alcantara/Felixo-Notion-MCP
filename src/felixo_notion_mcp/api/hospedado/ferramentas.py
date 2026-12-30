"""O servidor MCP hospedado: as operações sem disco, em nome de quem mandou a requisição."""

from __future__ import annotations

import time
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import replace
from typing import Any

from django.db import connections
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings

from felixo_notion_mcp import NotionClient, NotionConfigurationError, TaskList
from felixo_notion_mcp.api.cli.erros import ErroClassificado
from felixo_notion_mcp.api.hospedado.config import Config
from felixo_notion_mcp.api.hospedado.credenciais import (
    ClienteHospedado,
    LimiteDaChamadaError,
    ReconectarError,
    cliente_da_conexao,
)
from felixo_notion_mcp.api.hospedado.limites import Ritmo, Vagas
from felixo_notion_mcp.api.hospedado.registro_de_log import log
from felixo_notion_mcp.api.mcp.servidor import Servidor, recusa
from felixo_notion_mcp.api.operations import OPERACOES, Contexto, Disponibilidade, Operacao
from felixo_notion_mcp.integrations.github import GitHubClient
from felixo_notion_mcp.repositories.hospedado import contas

#: O processo tem 40 threads: o teto deixa folga, e o repasse, que não tem conta, fica com metade.
CHAMADAS_POR_MINUTO = 120
#: Chamada com texto conta uma vez a mais a cada tanto: ler Markdown gasta CPU conforme o tamanho, e
#: a CPU é uma só para todos.
CARACTERES_POR_CHAMADA = 8_000
SIMULTANEAS_POR_PESSOA = 4
SIMULTANEAS = 24
SIMULTANEAS_DO_REPASSE = 12


def operacoes_hospedadas() -> list[Operacao]:
    """As que não tocam disco, rede livre nem credencial da máquina."""

    return [
        operacao.hospedada()
        for operacao in OPERACOES
        if operacao.mcp and operacao.disponibilidade is Disponibilidade.AMBOS
    ]


class SemDatabaseError(NotionConfigurationError):
    """A ferramenta é de tarefas, e a pessoa não disse qual é o database delas."""


def _sem_github() -> GitHubClient:
    raise NotionConfigurationError("Este servidor não acessa o GitHub.")


def _acesso() -> AccessToken:
    """A credencial da requisição. Sem ela não há em nome de quem rodar."""

    acesso = get_access_token()
    if acesso is None:
        raise RuntimeError("chamada sem credencial")
    return acesso


def _contexto(config: Config) -> Contexto:
    """O ``Contexto`` de quem fez esta requisição, e de mais ninguém."""

    acesso = _acesso()
    database = None
    criar_cliente: Callable[[], NotionClient]
    if acesso.claims["via"] == "repasse":
        # A chave vive só nesta chamada: não é gravada nem guardada em memória.
        criar_cliente = lambda: ClienteHospedado(acesso.token)  # noqa: E731
    else:
        try:
            conexao = contas.conexao(acesso.subject, acesso.claims["conexao"])
        finally:
            connections.close_all()
        if conexao is None:  # Desconectada entre a conferência do token e agora.
            raise ReconectarError
        database = conexao.database_tarefas or None
        criar_cliente = lambda: cliente_da_conexao(config, conexao)  # noqa: E731

    def criar_tasklist() -> TaskList:
        if not database:
            raise SemDatabaseError("sem database de tarefas")
        return TaskList(contexto.cliente, database)

    contexto = Contexto(
        criar_cliente=criar_cliente,
        criar_tasklist=criar_tasklist,
        database_id=database,
        criar_github=_sem_github,
        disco=False,
    )
    return contexto


def _ajustar_erro(config: Config, exc: Exception, erro: ErroClassificado) -> ErroClassificado:
    """O que a CLI diria sobre a máquina, dito para quem usa o servidor por URL."""

    repasse = _acesso().claims["via"] == "repasse"
    if isinstance(exc, LimiteDaChamadaError):
        return replace(erro, mensagem=str(exc))
    # As operações com database opcional recusam por conta própria, citando a variável da máquina.
    if isinstance(exc, SemDatabaseError) or str(exc) == "NOTION_DATABASE_ID não configurado.":
        passo = (
            "use linhas, schema, criar e editar_linha com o ID do database"
            if repasse
            else f"escolha o database de tarefas em {config.url}/conexoes, ou use linhas, schema, "
            "criar e editar_linha com o ID do database"
        )
        return replace(
            erro, mensagem="Não há um database de tarefas escolhido.", proximo_passo=passo
        )
    if erro.http_status == 401:
        passo = (
            "confira a chave ntn_ enviada no cabeçalho Authorization"
            if repasse
            else f"reconecte o workspace em {config.url}/conexoes"
        )
        return replace(erro, proximo_passo=passo)
    return erro


def _tamanho(valor: Any) -> int:
    """Quantos caracteres há nos textos dos argumentos."""

    if isinstance(valor, str):
        return len(valor)
    if isinstance(valor, dict):
        return sum(len(str(chave)) + _tamanho(item) for chave, item in valor.items())
    return sum(map(_tamanho, valor)) if isinstance(valor, list) else 0


class ServidorHospedado(Servidor):
    """``Servidor`` com limite de uso e uma linha de log por chamada."""

    def __init__(self, config: Config, verificador: TokenVerifier) -> None:
        super().__init__(
            operacoes_hospedadas(),
            lambda: _contexto(config),
            ajustar_erro=lambda exc, erro: _ajustar_erro(config, exc, erro),
            token_verifier=verificador,
            # Sem fluxo de avisos (``subscriptions/listen``): as ferramentas não mudam no ar, e
            # cada fluxo seria uma conexão aberta sem fim.
            subscriptions=False,
            auth=AuthSettings(
                issuer_url=config.url,
                resource_server_url=config.url_mcp,
                validate_token_resource=True,
            ),
        )
        self._ritmo = Ritmo(CHAMADAS_POR_MINUTO)
        self._vagas = Vagas(SIMULTANEAS_POR_PESSOA, SIMULTANEAS)
        self._vagas_do_repasse = Vagas(SIMULTANEAS_POR_PESSOA, SIMULTANEAS_DO_REPASSE)

    async def call_tool(self, name: str, arguments: dict[str, Any], context: Any = None) -> Any:
        acesso = _acesso()
        via, quem = acesso.claims["via"], acesso.subject
        inicio = time.monotonic()
        desfecho = "queda"
        do_repasse = (
            self._vagas_do_repasse.ocupar(quem) if via == "repasse" else nullcontext(True)
        )
        try:
            with do_repasse as cabe, self._vagas.ocupar(quem) as ha_vaga:
                peso = 1 + _tamanho(arguments) // CARACTERES_POR_CHAMADA
                if not self._ritmo.permite(quem, peso):
                    desfecho = "limite"
                    return recusa(
                        f"Limite de {CHAMADAS_POR_MINUTO} chamadas por minuto, e texto longo conta "
                        "como várias. Espere um minuto.",
                        codigo="limite_de_taxa",
                        http_status=429,
                    )
                if not (cabe and ha_vaga):
                    desfecho = "sem_vaga"
                    return recusa(
                        "Há chamadas demais ao mesmo tempo. Espere as que estão correndo.",
                        codigo="limite_de_taxa",
                        http_status=429,
                    )
                resposta = await super().call_tool(name, arguments, context)
                desfecho = "erro" if getattr(resposta, "is_error", False) else "ok"
                return resposta
        finally:
            log.info(
                "ferramenta=%s via=%s quem=%s desfecho=%s ms=%d",
                # O nome vem de fora: só o que existe vai para o log.
                name if name in self._por_nome else "desconhecida",
                via,
                quem,
                desfecho,
                (time.monotonic() - inicio) * 1000,
            )
