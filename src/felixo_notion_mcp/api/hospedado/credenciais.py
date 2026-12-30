"""A credencial do Notion de cada conexão: ligar, usar, renovar e desligar.

É o equivalente hospedado do perfil local (``core/workspaces.py``): junta o banco, a cifra e o
OAuth do Notion. Quem chama informa a conta, que vem da sessão ou do token da requisição.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any
from uuid import UUID

from django.db import connections

from felixo_notion_mcp import NotionAPIError, NotionClient, NotionHTTPError
from felixo_notion_mcp.api.hospedado.config import Config
from felixo_notion_mcp.api.hospedado.registro_de_log import log
from felixo_notion_mcp.integrations.notion_oauth import AppNotion, OAuthRecusadoError
from felixo_notion_mcp.repositories.hospedado import cifra, contas
from felixo_notion_mcp.repositories.hospedado.models import Conexao, Conta

#: Tempo que uma chamada tem para falar com o Notion. O Railway fecha a resposta sem dados em 5 min.
PRAZO_S = 270

#: Quanto uma chamada pode trazer do Notion. Uma página pode ter centenas de MB, e tudo que ela lê
#: fica na memória até a resposta.
MAXIMO_LIDO = 16 * 1024 * 1024

#: O formato da chave de integração, conferido onde ela chega de fora.
CHAVE_DO_NOTION = re.compile(r"ntn_[A-Za-z0-9_-]{10,200}")


class NaoConvidadoError(Exception):
    """A pessoa autorizou no Notion, mas não pode ter conta aqui."""

    def __init__(self, *, sem_email: bool) -> None:
        super().__init__("fora da lista de convidados")
        self.sem_email = sem_email


class ReconectarError(NotionHTTPError):
    """O Notion não aceita mais a credencial desta conexão, e só a pessoa resolve."""

    def __init__(self) -> None:
        mensagem = "O Notion não aceita mais a credencial deste workspace."
        super().__init__(401, json.dumps({"code": "unauthorized", "message": mensagem}))


class LimiteDaChamadaError(NotionAPIError):
    """A chamada passou do tempo ou do volume que o servidor dá a cada uma."""

    def __init__(self, do_que: str) -> None:
        super().__init__(
            f"A operação passou do {do_que} que este servidor dá a cada chamada e parou. Confira o "
            "que já foi feito e peça uma parte menor."
        )


class ClienteHospedado(NotionClient):
    """``NotionClient`` que para quando acaba o prazo ou o volume da chamada."""

    def __init__(self, token: str, **opcoes: Any) -> None:
        super().__init__(token, **opcoes)
        self._ate = time.monotonic() + PRAZO_S
        self._lido = 0

    @staticmethod
    def _resolver_token(token: str | None) -> str:
        """Nunca cai no ambiente, e não exige ``ntn_``: o formato do OAuth é o Notion que define."""

        if not token:
            raise ReconectarError
        return token

    def _tentar_json(self, **requisicao: Any) -> dict[str, Any]:
        if time.monotonic() > self._ate:
            raise LimiteDaChamadaError("tempo")
        return super()._tentar_json(**requisicao)

    def _conferir_tamanho(self, resp: Any) -> None:
        self._lido += len(resp.content)
        if self._lido > MAXIMO_LIDO:
            raise LimiteDaChamadaError("volume de dados")


def app_do_notion(config: Config) -> AppNotion:
    return AppNotion(config.notion_client_id, config.notion_client_secret)


def _revogar(app: AppNotion, token: str) -> None:
    """Desfaz a autorização no Notion. Falhar aqui não impede de apagar o que é nosso."""

    try:
        app.revogar(token)
    except NotionAPIError:
        log.warning("revogacao_no_notion_falhou")


def entrar_com_notion(config: Config, codigo: str) -> tuple[Conta, Conexao]:
    """Troca o código do Notion e devolve a conta de quem autorizou, com a conexão guardada.

    Raises:
        NaoConvidadoError: O e-mail não está na lista; o token recebido é revogado e nada é gravado.
        OAuthRecusadoError: O Notion recusou o código.
    """

    app = app_do_notion(config)
    dados = app.trocar_codigo(codigo, config.retorno_notion)
    pessoa = (dados.get("owner") or {}).get("user") or {}
    email = str((pessoa.get("person") or {}).get("email") or "")
    if not pessoa.get("id") or not config.aceita(email):
        _revogar(app, dados["access_token"])
        raise NaoConvidadoError(sem_email=not email)
    conta = contas.entrar(str(pessoa["id"]), email=email, nome=str(pessoa.get("name") or ""))
    conexao = contas.salvar_conexao(
        conta,
        tipo=Conexao.Tipo.OAUTH,
        bot_id=str(dados["bot_id"]),
        workspace_nome=str(dados.get("workspace_name") or ""),
        credencial=_par(dados),
    )
    return conta, conexao


def _par(dados: dict[str, Any]) -> dict[str, Any]:
    return {"access_token": dados["access_token"], "refresh_token": dados.get("refresh_token")}


def conectar_com_chave(conta: Conta, chave: str) -> Conexao:
    """Guarda a chave de uma integração interna, depois de o Notion reconhecê-la.

    Raises:
        ValueError: O Notion não reconhece a chave.
    """

    chave = chave.strip()
    if not CHAVE_DO_NOTION.fullmatch(chave):
        raise ValueError("A chave de integração do Notion começa com ntn_ e não tem espaço.")
    try:
        bot = ClienteHospedado(chave, max_retries=1).quem_sou()
    except NotionHTTPError as erro:
        if erro.status_code != 401:
            raise
        raise ValueError("O Notion não reconheceu esta chave.") from None
    return contas.salvar_conexao(
        conta,
        tipo=Conexao.Tipo.CHAVE,
        bot_id=str(bot["id"]),
        workspace_nome=str((bot.get("bot") or {}).get("workspace_name") or ""),
        credencial={"access_token": chave},
    )


def cliente_da_conexao(config: Config, conexao: Conexao) -> NotionClient:
    """O cliente do Notion desta conexão, que se renova sozinho quando ela é de OAuth.

    Raises:
        ReconectarError: A conexão já foi recusada pelo Notion, ou não abre com a chave de hoje.
    """

    if not conexao.valida:
        raise ReconectarError
    conta_id, conexao_id = conexao.conta_id, conexao.pk
    try:
        token = cifra.decifrar(conexao_id, conexao.credencial)["access_token"]
    except cifra.CredencialIlegivelError:
        # Sem marcar como inválida: se foi engano na variável, desfazê-lo basta.
        log.error("credencial_ilegivel conexao=%s", conexao_id)
        raise ReconectarError from None

    def renovar(recusado: str) -> str:
        # Roda na thread da ferramenta, que o Django não fecha sozinho.
        try:
            return _renovar(config, conta_id, conexao_id, recusado)
        finally:
            connections.close_all()

    return ClienteHospedado(token, renovar_token=renovar)


def _renovar(config: Config, conta_id: UUID, conexao_id: UUID, recusado: str) -> str:
    """O token que substitui o ``recusado``. Duas chamadas ao mesmo tempo renovam uma vez só."""

    with contas.conexao_travada(conta_id, conexao_id) as conexao:
        if conexao is not None:
            guardada = cifra.decifrar(conexao.pk, conexao.credencial)
            if guardada["access_token"] != recusado:
                return guardada["access_token"]
            novos = _pedir_novos(config, guardada.get("refresh_token"))
            if novos:
                conexao.credencial = cifra.cifrar(conexao.pk, _par(novos))
            else:
                conexao.valida = False
            conexao.save(update_fields=["credencial", "valida"])
            if novos:
                return novos["access_token"]
    # Fora do bloco: levantar lá dentro desfaria a marca de inválida.
    raise ReconectarError


def _pedir_novos(config: Config, refresh_token: str | None) -> dict[str, Any] | None:
    """O par novo, ou ``None`` quando não há mais o que renovar.

    Falha de rede ou das credenciais deste servidor sobe: a conexão da pessoa continua boa.
    """

    if not refresh_token:
        return None
    try:
        return app_do_notion(config).renovar(refresh_token)
    except OAuthRecusadoError as erro:
        if erro.codigo != "invalid_grant":
            raise
        return None


def desconectar(config: Config, conta: Conta, conexao_id: str | UUID) -> bool:
    """Apaga a conexão, com as chaves e autorizações dela, e revoga o token no Notion."""

    conexao = contas.conexao(conta.pk, conexao_id)
    if conexao is None:
        return False
    if conexao.tipo == Conexao.Tipo.OAUTH:
        try:
            token = cifra.decifrar(conexao.pk, conexao.credencial)["access_token"]
        except cifra.CredencialIlegivelError:
            log.error("credencial_ilegivel conexao=%s", conexao.pk)
        else:
            _revogar(app_do_notion(config), token)
    conexao.delete()
    return True


def apagar_conta(config: Config, conta: Conta) -> None:
    """Apaga a pessoa e tudo que é dela."""

    for conexao in contas.conexoes(conta):
        desconectar(config, conta, conexao.pk)
    conta.delete()
